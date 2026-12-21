# -*- coding: utf-8 -*-
"""EFEM 파티클 오염 계산 (GPU): 형상 -> LBM 기류 -> 입자 추적.
사용: python sim.py --U 0.3 --phi 0.3 --xr 0 --dz 0 --d 0.5   (xr·dz 단위 m)
      python sim.py --selftest
"""
import argparse, json, math, os, re, time
import numpy as np
import torch
import torch.nn.functional as F

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 저장소 맨 위 (코드는 src/)
DX = 0.02                                   # 격자 크기 [m]
# 최종 EFEM.stp 좌표 [m]: x = 왼쪽 전장 타워(-0.52) ~ 오른쪽 정비문(1.58), y = 앞면(로드포트, 0) ~ 뒷면(0.80)
X0, X1 = -0.52, 1.58
Y0, Y1 = -0.06, 0.80
Z0, Z1 = 0.10, 1.80                         # 바닥판 윗면(0.112) ~ 천장 보 윗면(1.80)
LPM_X = (0.263, 0.789, 1.315)               # 로드포트 3대 중심 (FOUP 껍데기 중심)
PORT = dict(hw=0.18, z=(0.905, 1.235), y_max=0.045)        # FOUP 개구부, LPM 뒤 덮개 앞면 y=0.043
FFU = [((-0.427, 0.458), (0.075, 0.709)), ((0.599, 1.485), (0.075, 0.709))]   # ULPA 필터 886x634 두 장
Y_MID = 0.40                                # 중앙 빔(y 0.3~0.5) 기준 앞/뒤 바닥판 구분
NOTCH = dict(hw=0.211, y=(0.042, 0.061))    # 바닥판 앞쪽 따냄 422x19 (로드포트마다)
ROBOT_X0 = 0.913                            # 로봇 베이스 중심 x (주행축 KK130 위)
SKIP = re.compile(r"CABLE|WIRE|HOSE|TUBE|LEAD|HARNESS|CHAIN|ENCODER|케이블|배선|호스|튜브|_PC_shell|99-REF|REF-300|차압계|얼라이너 청정 칸 천장 판", re.I)
KEEP = re.compile(r"판금|판 t|바닥판|덕트|홈통|칸막이|rectangular tube|catch pan", re.I)   # 이름에 케이블·배선 글자가 있어도 판·구조물은 남김 (12-21 선반 판금 빠짐 오류)
ROBOT = re.compile(r"^\d\d-[MP]\d{3}_|^TR-ATM")

# 먼지 나오는 곳: 이름 -> 부품 이름 패턴 (LPM 계열은 build_grid 에서 직접 판으로 만듦)
SOURCES = {
    "ATM_Z축슬릿": r"^01-M005_TOP-PLATE",
    # 어깨 관절: 몸통 윗판과 1팔 사이 틈이 0 mm라 2 cm 격자에서 나올 자리가 없어 제외(작업기록 오류 4)
    "ATM_팔꿈치": r"^08-M001_ELBOW-HOUSING",
    "ATM_손목": r"^10-M001_LOWER-HAND-BASE",
    "ATM_주행축": r"^KK130",
    "LPM_포트가장자리": None,
    # shortcut: LPM 도어 구동부는 뒤 덮개 상자 안이라 덮개 EFEM 쪽 면 아래쪽에 판 발생원으로 둠, 실제 틈 위치 받으면 교체
    "LPM_도어구동부": None,
}

AIR_MU, AIR_NU, KB, T = 1.81e-5, 1.5e-5, 1.380649e-23, 293.0
RHO_P, LAMBDA, G = 1000.0, 0.066e-6, 9.81

def dev(name=None):
    return torch.device(name or ("cuda" if torch.cuda.is_available() else "cpu"))

# ---------------- 형상 ----------------
_PARTS = None
def parts():
    global _PARTS
    if _PARTS is None:
        _PARTS = json.load(open(os.path.join(HERE, "data", "efem_parts.json"), encoding="utf-8"))
    return _PARTS

def load_boxes(xr=0.0, dz=0.0):
    """장애물 상자 [(name, lo, hi)] [m], 로봇 웨이퍼 (중심, 반지름, 윗면 z), 발생원 상자.
    xr: 로봇 주행축 이동량, dz: 로봇 승강(어깨 위 부품)."""
    boxes, src, wafer = [], {}, None
    for q in parts():
        lo = np.array(q["mn"], float) / 1000; hi = lo + np.array(q["size"], float) / 1000
        n = q["n"]
        if ROBOT.search(n) or n.startswith("99-REF001"):
            lo[0] += xr; hi[0] += xr
            if lo[2] >= 0.72 and not n.startswith("01-"):
                lo[2] += dz; hi[2] += dz
        if n.startswith("99-REF001"):
            if wafer is None or hi[2] > wafer[2]:
                wafer = ((lo + hi) / 2, 0.15, hi[2])
            continue
        for nm, pat in SOURCES.items():
            if pat and re.search(pat, n):
                src.setdefault(nm, []).append((lo, hi))
        bv = float(np.prod(np.maximum(hi - lo, 1e-4))) * 1e6        # 바깥 상자 부피 [cm3]
        if (SKIP.search(n) and not KEEP.search(n)) or (bv > 1000 and q["vol_cm3"] < 0.002 * bv):   # 묶음 배열·선 종류는 상자가 거짓으로 커서 제외
            continue
        sz = hi - lo; k = int(np.argmin(sz)); a, b = np.delete(sz, k) * 1000
        fill = q["vol_cm3"] * 1e3 / (a * b * max(sz[k] * 1000, 0.1))
        if sz[k] < 0.005 and min(a, b) > 150 and fill < 0.5:   # 가운데 뚫린 얇은 테두리 판: 상자로 막지 말고 테 4개로
            # shortcut: 재료 면적으로 테 폭을 균일하게 역산, 구멍이 여러 개인 판이면 실제와 다름
            w = ((a + b) - np.sqrt((a + b) ** 2 - 4 * fill * a * b)) / 4 / 1000
            i, j = [d for d in range(3) if d != k]
            for d, side in ((i, lo), (i, hi), (j, lo), (j, hi)):
                l2, h2 = lo.copy(), hi.copy()
                if side is lo: h2[d] = lo[d] + w
                else: l2[d] = hi[d] - w
                boxes.append((n, l2, h2))
            continue
        boxes.append((n, lo, hi))
    return boxes, wafer, src

def plate_K(s):
    """타공판 압력손실 계수(판 앞 풍속 기준). Idelchik 얇은 타공판 식. shortcut: 구멍 Re 가 큰 경우의 식이라 Re<1000 이면 손실이 더 큼."""
    return ((0.707 * (1 - s) ** 0.5 + 1 - s) / s) ** 2

def plate_windows():
    """바닥판에서 실제로 뚫을 수 있는 구역 [m] (받침 각관·빔·앵글 자리 제외, floor_plates.json)."""
    J = json.load(open(os.path.join(HERE, "data", "floor_plates.json"), encoding="utf-8"))
    return [tuple(v / 1000 for v in w) for p in J["plates"] for w in p["windows"]]

def build_grid(xr, dz, phi, device, seed=7, sigma=None):
    """sigma=(앞 바닥판, 뒤 바닥판 구멍 비율) 을 주면 바닥판 모드: 뚫을 수 있는 구역만 열고 구멍 비율만큼 저항을 준다(phi 는 안 씀)."""
    nx, ny, nz = (round((X1 - X0) / DX), round((Y1 - Y0) / DX), round((Z1 - Z0) / DX))
    xc = X0 + (np.arange(nx) + 0.5) * DX
    yc = Y0 + (np.arange(ny) + 0.5) * DX
    zc = Z0 + (np.arange(nz) + 0.5) * DX
    solid = np.zeros((nx, ny, nz), bool)
    boxes, wafer, src = load_boxes(xr, dz)
    for _, lo, hi in boxes:                            # 셀과 겹치면 막힘(얇은 판도 1칸으로 남게)
        i0, i1 = np.searchsorted(xc + DX / 2, lo[0]), np.searchsorted(xc - DX / 2, hi[0])
        j0, j1 = np.searchsorted(yc + DX / 2, lo[1]), np.searchsorted(yc - DX / 2, hi[1])
        k0, k1 = np.searchsorted(zc + DX / 2, lo[2]), np.searchsorted(zc - DX / 2, hi[2])
        solid[i0:i1, j0:j1, k0:k1] = True
    solid[:, yc < 0, :] = True                         # 앞면 판(로드포트 설치면)
    pz = (zc > PORT["z"][0]) & (zc < PORT["z"][1]); py = yc < PORT["y_max"]
    for cx in LPM_X:                                   # 포트 열린 상태(도어 내려감)
        solid[np.ix_(np.abs(xc - cx) < PORT["hw"], py, pz)] = False
    solid[0], solid[-1] = True, True
    solid[:, 0], solid[:, -1] = True, True
    ffu = np.zeros((nx, ny), bool)
    for (xa, xb), (ya, yb) in FFU:
        ffu[np.ix_((xc > xa) & (xc < xb), (yc > ya) & (yc < yb))] = True
    solid[:, :, -1] = ~ffu                             # 천장: 필터 자리만 열림
    rng = np.random.default_rng(seed)
    open_floor = (rng.random((nx, ny)) < phi) & (xc[:, None] > 0.0)   # 바닥 타공 구역 비율, EFEM 본체만(전장 타워 바닥은 막힘). 현재 설계 = 0
    if sigma is not None:
        open_floor[:] = False
        for x0, y0, x1, y1 in plate_windows():
            open_floor[np.ix_((xc > x0) & (xc < x1), (yc > y0) & (yc < y1))] = True
    for cx in (LPM_X if sigma is None else ()):        # 예전 방식의 따냄 홈. 실제 형상은 깊이 3 mm 뿐이라 바닥판 모드에서는 뺌
        open_floor[np.ix_(np.abs(xc - cx) < NOTCH["hw"], (yc > NOTCH["y"][0]) & (yc < NOTCH["y"][1] + DX))] = True
    open_floor &= ~solid[:, :, 1]                      # 바로 위가 막힌 칸은 출구 아님
    open_floor[0], open_floor[-1], open_floor[:, 0], open_floor[:, -1] = False, False, False, False
    solid[:, :, 0] = ~open_floor
    K = np.zeros((nx, ny)); area = {}
    if sigma is not None:                              # 격자로 옮기며 달라진 면적은 구멍 비율로 보정
        front = yc[None, :] < Y_MID; W = plate_windows()
        a_of = lambda fr: sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in W if (y0 < Y_MID) == fr)
        for m, a in ((open_floor & front, a_of(True) * sigma[0]), (open_floor & ~front, a_of(False) * sigma[1])):
            if m.any():
                K[m] = plate_K(min(a / (m.sum() * DX * DX), 0.95))
        area = dict(window_front_m2=a_of(True), window_rear_m2=a_of(False), open_m2=a_of(True) * sigma[0] + a_of(False) * sigma[1])
    y0, y1 = 0.055, 0.057                              # 벽 칸(0.04~0.06) 앞, EFEM 쪽 첫 빈칸으로 나오게
    src["LPM_포트가장자리"] = [b for cx in LPM_X for b in (
        (np.array([cx - 0.20, y0, 0.885]), np.array([cx + 0.20, y1, 0.905])),
        (np.array([cx - 0.20, y0, 1.235]), np.array([cx + 0.20, y1, 1.255])),
        (np.array([cx - 0.20, y0, 0.905]), np.array([cx - 0.18, y1, 1.235])),
        (np.array([cx + 0.18, y0, 0.905]), np.array([cx + 0.20, y1, 1.235])))]
    src["LPM_도어구동부"] = [(np.array([cx - 0.18, y0, 0.40]), np.array([cx + 0.18, y1, 0.85])) for cx in LPM_X]
    return dict(solid=torch.tensor(solid, device=device), open_floor=torch.tensor(open_floor, device=device),
                ffu=torch.tensor(ffu, device=device), shape=(nx, ny, nz), wafer=wafer, src=src, n_box=len(boxes),
                outlet_ratio=float(open_floor.sum() / ffu.sum()),
                K=torch.tensor(K, dtype=torch.float32, device=device) if sigma is not None else None, area=area)

# ---------------- LBM (D3Q19, BGK + Smagorinsky) ----------------
C = np.array([[0,0,0],[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1],
              [1,1,0],[-1,-1,0],[1,-1,0],[-1,1,0],[1,0,1],[-1,0,-1],[1,0,-1],[-1,0,1],
              [0,1,1],[0,-1,-1],[0,1,-1],[0,-1,1]])
W = np.array([1/3] + [1/18]*6 + [1/36]*12)
OPP = [0,2,1,4,3,6,5,8,7,10,9,12,11,14,13,16,15,18,17]

def feq(rho, u, c, w):
    cu = 3.0 * torch.einsum("ia,a...->i...", c, u)
    uu = 1.5 * (u * u).sum(0)
    return w.view(-1, *[1] * rho.dim()) * rho * (1 + cu + 0.5 * cu * cu - uu)

def run_flow(g, u_in=0.04, tau0=0.515, cs=0.17, warm=4500, avg=1500, log=print):
    """격자 단위 정상(시간평균) 기류. 반환: u_lat (3,nx,ny,nz), nut_lat, 통계."""
    d = g["solid"].device
    c = torch.tensor(C, dtype=torch.float32, device=d); w = torch.tensor(W, dtype=torch.float32, device=d)
    nx, ny, nz = g["shape"]
    solid, fl = g["solid"], g["open_floor"]
    fluid = ~solid
    u0 = torch.zeros(3, nx, ny, nz, device=d); u0[2] = -u_in
    f = feq(torch.ones(nx, ny, nz, device=d), u0, c, w)
    u_top = torch.zeros(3, nx, ny, device=d); u_top[2] = -u_in
    shifts = [tuple(int(v) for v in ci) for ci in C]
    cc = torch.stack([c[:, a] * c[:, b] for a, b in ((0,0),(1,1),(2,2),(0,1),(0,2),(1,2))])  # (6,19)
    u_sum = torch.zeros(3, nx, ny, nz, device=d); nut_sum = torch.zeros(nx, ny, nz, device=d)
    t0 = time.time(); res = float("nan"); u_prev = None
    K = g.get("K"); Q_in = u_in * float(g["ffu"].sum())
    if K is not None:                                           # 타공판: 칸마다 (앞 압력 - 뒤 압력) = K/2 rho w^2, 뒤 압력은 전체 유량이 맞게 정함
        Kf = 1.5 * K[fl]; dP = (Q_in / float((1 / Kf.sqrt()).sum())) ** 2; r_s = torch.ones(int(fl.sum()), device=d); w_sum = torch.zeros_like(r_s)
    for step in range(warm + avg):
        rho = f.sum(0)
        u = torch.einsum("ia,i...->a...", c, f) / rho
        fe = feq(rho, u, c, w)
        P = torch.einsum("ki,i...->k...", cc, f - fe)
        Q = torch.sqrt(P[0]**2 + P[1]**2 + P[2]**2 + 2 * (P[3]**2 + P[4]**2 + P[5]**2))
        tau = 0.5 * (tau0 + torch.sqrt(tau0**2 + 18.0 * cs**2 * Q / rho))
        f = torch.where(fluid, f - (f - fe) / tau, f)
        f = torch.stack([torch.roll(f[i], shifts[i], (0, 1, 2)) for i in range(19)])
        f = torch.where(solid, f[OPP], f)                       # 벽: 되튀김
        f[:, :, :, -1] = torch.where(g["ffu"], feq(rho[:, :, -2], u_top, c, w), f[:, :, :, -1])  # 천장 필터 자리: 하강 기류
        u1 = u[:, :, :, 1]                                      # 바닥 열린 칸: 압력 출구
        if K is None:
            fo = feq(torch.ones(nx, ny, device=d), u1, c, w)
        else:
            r_s = r_s + 0.02 * (rho[:, :, 1][fl] - r_s)         # 음파 잡음은 걸러 냄
            w_f = torch.sqrt((dP + r_s - r_s.mean()).clamp(min=0) / Kf)
            dP = dP * (Q_in / w_f.sum()) ** 2
            w_f = w_f * Q_in / w_f.sum()
            uo = torch.zeros(3, nx, ny, device=d); uo[2][fl] = -w_f
            fo = feq(torch.ones(nx, ny, device=d), uo, c, w)     # 압력 기준 1 을 같이 줘야 음파가 갇혀 발산하지 않음
            if step >= warm: w_sum += -u1[2][fl]
        f[:, :, :, 0] = torch.where(fl, fo, f[:, :, :, 0])
        if step >= warm:
            u_sum += u; nut_sum += (tau - tau0) / 3.0
        if step % 500 == 0:
            if u_prev is not None:
                res = float((u - u_prev).abs().max() / u_in)
            u_prev = u.clone()
            if not torch.isfinite(rho).all():
                raise FloatingPointError(f"LBM 발산 (step {step})")
    if d.type == "cuda":
        torch.cuda.synchronize()
    u_m = u_sum / avg; nut_m = nut_sum / avg
    u_m[:, solid] = 0
    flux_in = u_in * float(g["ffu"].sum())                      # 필터 자리 칸만 바람이 들어감
    flux_out = float(-u_m[2, :, :, 2].sum())                  # 바닥 바로 위 단면 통과량
    st = dict(steps=warm + avg, sec=round(time.time() - t0, 2), resid=round(res, 4),
              mass_err_pct=round(100 * (flux_out - flux_in) / flux_in, 2))
    if K is not None:
        wm = w_sum / avg
        st["floor_cv"] = round(float(wm.std() / wm.mean()), 3)                        # 바닥판 통과 풍속의 고르기
        st["plate_dp_Pa_per_U2"] = round(float(dP) / 3 * 1.2 / u_in ** 2, 3)          # 바닥판 압력손실 = 이 값 x U^2
    log(f"  기류: {st}")
    return u_m, nut_m, st

# ---------------- 입자 ----------------
def particle_props(d):
    kn = 2 * LAMBDA / d
    cc = 1 + kn * (1.257 + 0.4 * math.exp(-1.1 / kn))
    tau_p = RHO_P * d * d * cc / (18 * AIR_MU)
    return dict(cc=cc, tau_p=tau_p, vs=tau_p * G, DB=KB * T * cc / (3 * math.pi * AIR_MU * d))

def emit(src, n_each, solid, rng_t, device):
    """발생원마다 상자 겉면 바로 바깥의 빈칸에서만 n_each 개씩 뽑음(벽 속 후보는 버리고 다시 뽑음)."""
    pts, ids, names = [], [], list(src)
    for k, nm in enumerate(names):
        lo_b = torch.tensor(np.array([b[0] for b in src[nm]]), dtype=torch.float32)
        hi_b = torch.tensor(np.array([b[1] for b in src[nm]]), dtype=torch.float32)
        vol = (hi_b - lo_b).clamp(min=1e-3).prod(1)
        got = []
        for _ in range(200):
            pick = torch.multinomial(vol, n_each, replacement=True, generator=rng_t)
            lo, hi = lo_b[pick], hi_b[pick]
            p = lo + (hi - lo) * torch.rand(n_each, 3, generator=rng_t)
            face = torch.randint(0, 6, (n_each,), generator=rng_t)
            ax = (face // 2)[:, None]; side = face % 2
            p.scatter_(1, ax, torch.where(side == 1, hi.gather(1, ax)[:, 0] + 0.6 * DX, lo.gather(1, ax)[:, 0] - 0.6 * DX)[:, None])
            got.append(p[~in_solid(p.to(device), solid).cpu()])
            if sum(map(len, got)) >= n_each:
                break
        q = torch.cat(got)[:n_each]
        if len(q) < n_each:
            raise RuntimeError(f"발생원 {nm}: 빈 자리가 없음 ({len(q)}/{n_each})")
        pts.append(q); ids.append(torch.full((n_each,), k))
    return torch.cat(pts).to(device), torch.cat(ids).to(device), names, [n_each] * len(names)

def idx(p, shape):
    i = ((p[:, 0] - X0) / DX).floor().long().clamp(0, shape[0] - 1)
    j = ((p[:, 1] - Y0) / DX).floor().long().clamp(0, shape[1] - 1)
    k = ((p[:, 2] - Z0) / DX).floor().long().clamp(0, shape[2] - 1)
    return i, j, k

def in_solid(p, solid):
    i, j, k = idx(p, solid.shape)
    outside = (p[:, 0] < X0) | (p[:, 0] > X1) | (p[:, 1] < Y0) | (p[:, 1] > Y1) | (p[:, 2] < Z0) | (p[:, 2] > Z1)
    return solid[i, j, k] | outside

def sample(field, p):
    """field (C,nx,ny,nz) 를 셀 중심 기준 3선형 보간."""
    nx, ny, nz = field.shape[1:]
    gx = (p[:, 0] - X0) / DX - 0.5; gy = (p[:, 1] - Y0) / DX - 0.5; gz = (p[:, 2] - Z0) / DX - 0.5
    grid = torch.stack([2 * gz / (nz - 1) - 1, 2 * gy / (ny - 1) - 1, 2 * gx / (nx - 1) - 1], -1).view(1, -1, 1, 1, 3)
    out = F.grid_sample(field.unsqueeze(0), grid, align_corners=True, padding_mode="border")
    return out.view(field.shape[0], -1).T

def track(g, u_phys, nut_phys, d_p, n_each=40000, t_max=40.0, dt=0.005, seed=0, sc_t=0.7):
    device = u_phys.device
    solid, fl = g["solid"], g["open_floor"]
    pr = particle_props(d_p)
    rng_t = torch.Generator().manual_seed(seed)
    p, sid, names, n_src = emit(g["src"], n_each, solid, rng_t, device)
    n0 = p.shape[0]
    state = torch.zeros(n0, dtype=torch.int8, device=device)   # 0 떠다님 1 웨이퍼 2 FOUP 3 배기 4 벽
    t_end = torch.full((n0,), t_max, device=device)
    (wc, wr, wz) = g["wafer"]
    wc = torch.tensor(wc, dtype=torch.float32, device=device)
    field = torch.cat([u_phys, nut_phys.unsqueeze(0)])
    gen = torch.Generator(device=device).manual_seed(seed)
    # 웨이퍼 부착 = (웨이퍼 바로 위 한 칸에 머문 시간) x 부착 속도 / 칸 두께
    # 부착 속도 = 침강 + 확산(평판 층류 Sh=0.664 Re^0.5 Sc^(1/3), 길이 0.3 m)
    # shortcut: 정전기·열영동 제외, 웨이퍼 정전기 대전 고려 시 이 식 교체
    L = 2 * wr
    U_ref = float(u_phys[2][~solid].abs().mean()) + 1e-9
    v_d = pr["vs"] + 0.664 * (U_ref * L / AIR_NU) ** 0.5 * (AIR_NU / pr["DB"]) ** (1 / 3) * pr["DB"] / L
    z_lay = math.ceil((wz - Z0) / DX) * DX + Z0                # 웨이퍼 아래 막힌 칸의 윗면
    expo = torch.zeros(len(names), device=device)               # 발생원별 웨이퍼 위 체류 [개·s]
    zone = torch.zeros(len(names), device=device)               # 웨이퍼 윗면 위 구역(반지름 0.25, 높이 0.10 m) 체류 [개·s]
    t = 0.0; t0 = time.time()
    while t < t_max:
        a = state == 0
        if not a.any():
            break
        q0 = p[a]
        s = sample(field, q0)
        D = pr["DB"] + s[:, 3].clamp(min=0) / sc_t
        vel = s[:, :3].clone(); vel[:, 2] -= pr["vs"]
        q = q0 + vel * dt + torch.sqrt(2 * D * dt).unsqueeze(1) * torch.randn(q0.shape, device=device, generator=gen)
        hit = in_solid(q, solid)
        q[hit] = q0[hit]                                         # 벽에 닿으면 제자리(튕김), 붙은 것으로 세지 않음
        st = torch.zeros(q.shape[0], dtype=torch.int8, device=device)
        r = torch.hypot(q[:, 0] - wc[0], q[:, 1] - wc[1])
        lay = (r < wr) & (q[:, 2] >= z_lay) & (q[:, 2] < z_lay + DX)
        ai = a.nonzero().squeeze(1)
        expo += torch.bincount(sid[ai][lay], minlength=len(names)).float() * dt
        near = (r < 0.25) & (q[:, 2] >= wz) & (q[:, 2] < wz + 0.10)
        zone += torch.bincount(sid[ai][near], minlength=len(names)).float() * dt
        st[q[:, 1] < -0.02] = 2                                  # FOUP 안으로 들어감
        i, j, k = idx(q, solid.shape)
        st[(q[:, 2] < Z0 + DX) & fl[i, j] & (st == 0)] = 3       # 바닥 배기
        keep = st == 0
        p[ai] = q
        state[ai] = st
        t_end[ai[~keep]] = t
        t += dt
    if device.type == "cuda":
        torch.cuda.synchronize()
    cnt = torch.bincount(state.long(), minlength=5).tolist()
    dep = expo * v_d / DX                                        # 예상 웨이퍼 부착 개수(발생원별)
    frac = lambda x: x / n0
    return dict(n=n0, n_src=dict(zip(names, n_src)), wafer_ppm=1e6 * float(dep.sum()) / n0, foup_ppm=1e6 * frac(cnt[2]),
                exhaust_pct=100 * frac(cnt[3]), airborne_pct=100 * frac(cnt[0]),
                wafer_by_src={nm: round(1e6 * float(dep[k]) / n0, 3) for k, nm in enumerate(names)},
                zone_ppm_s=1e6 * float(zone.sum()) / n0,                # 웨이퍼 위 위험도 [ppm·s]
                zone_by_src={nm: round(1e6 * float(zone[k]) / n0, 2) for k, nm in enumerate(names)},
                foup_by_src={nm: int(((state == 2) & (sid == k)).sum()) for k, nm in enumerate(names)},
                foup_by_port_ppm=[round(1e6 * int(((state == 2) & ((p[:, 0] - cx).abs() < 0.26)).sum()) / n0, 1) for cx in LPM_X],
                v_dep_mm_s=v_d * 1e3, mean_res_s=float(t_end[state != 0].mean()) if (state != 0).any() else t_max,
                sec=round(time.time() - t0, 2), vs_mm_s=pr["vs"] * 1e3)

# ---------------- 한 경우 ----------------
def run_case(U=0.3, phi=None, xr=0.0, dz=0.0, d_um=0.5, n_each=20000, device=None, log=print, keep=False, sigma=None, **kw):
    if (phi is None) == (sigma is None):
        raise ValueError("phi(예전 방식) 와 sigma(바닥판 방식) 중 하나만 주세요")
    device = dev(device)
    t0 = time.time()
    g = build_grid(xr, dz, phi or 0.0, device, sigma=sigma)
    u_in = 0.04
    u_lat, nut_lat, fst = run_flow(g, u_in=u_in, log=log, **kw)
    dt_lbm = u_in * DX / U
    u_phys = u_lat * (DX / dt_lbm)
    nut_phys = nut_lat * DX * DX / dt_lbm
    pst = track(g, u_phys, nut_phys, d_um * 1e-6, n_each=n_each)
    out = dict(inputs=dict(U=U, **(dict(phi=phi) if sigma is None else dict(sf=sigma[0], sr=sigma[1])), xr=xr, dz=dz, d_um=d_um), flow=fst, particles=pst,
               device=str(device), total_sec=round(time.time() - t0, 2), cells=int(np.prod(g["shape"])))
    log(f"  입자: 웨이퍼 {pst['wafer_ppm']:.1f} ppm, FOUP {pst['foup_ppm']:.1f} ppm, 배기 {pst['exhaust_pct']:.1f}%, {pst['sec']} s")
    if keep:
        out["_g"], out["_u"], out["_nut"] = g, u_phys, nut_phys
    return out

# ---------------- 자체 검사 ----------------
def selftest(device=None):
    device = dev(device)
    # 1) 침강 속도: 고요한 공기에서 5 µm 입자의 평균 하강 속도 = 스토크스 해
    pr = particle_props(5e-6)
    vs_ref = RHO_P * (5e-6) ** 2 * G * pr["cc"] / (18 * AIR_MU)
    assert abs(pr["vs"] - vs_ref) / vs_ref < 1e-9
    assert 0.7e-3 < pr["vs"] < 0.8e-3, pr["vs"]               # 문헌값 약 0.76 mm/s (1000 kg/m3, 5 µm)
    # 2) 보간: 일정한 장은 그대로
    f = torch.ones(3, 10, 10, 10, device=device) * torch.tensor([1., 2., 3.], device=device).view(3, 1, 1, 1)
    p = torch.tensor([[X0 + 0.05, Y0 + 0.07, 0.11]], device=device)
    assert torch.allclose(sample(f, p), torch.tensor([[1., 2., 3.]], device=device))
    # 3) 형상: 웨이퍼, 발생원 모두 잡힘
    g = build_grid(0.0, 0.0, 0.3, device)
    assert g["wafer"] is not None and len(g["src"]) == len(SOURCES), g["src"].keys()
    # 4) 발생원마다 빈칸에서 같은 개수, 벽 속 0개 (1차 데이터에서 LPM 먼지가 빠졌던 오류 방지)
    q, sid, nms, _ = emit(g["src"], 500, g["solid"], torch.Generator().manual_seed(0), device)
    assert torch.bincount(sid).tolist() == [500] * len(SOURCES) and not in_solid(q, g["solid"]).any()
    print("자체 검사 통과", dict(vs_mm_s=round(pr["vs"] * 1e3, 3), cells=int(np.prod(g["shape"])), boxes=g["n_box"],
                             solid_pct=round(100 * float(g["solid"].float().mean()), 1), wafer=[round(float(v), 3) for v in g["wafer"][0]]))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--U", type=float, default=0.3); ap.add_argument("--phi", type=float, default=0.6); ap.add_argument("--sigma", type=float, nargs=2, default=None, metavar=("앞", "뒤"))
    ap.add_argument("--xr", type=float, default=0.0); ap.add_argument("--dz", type=float, default=0.0)
    ap.add_argument("--d", type=float, default=0.5); ap.add_argument("--n", type=int, default=20000)
    ap.add_argument("--device", default=None); ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest(a.device)
    else:
        r = run_case(a.U, None if a.sigma else a.phi, a.xr, a.dz, a.d, a.n, a.device, sigma=a.sigma)
        os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
        fn = os.path.join(HERE, "results", "single_case.json")
        json.dump(r, open(fn, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("저장:", fn)
