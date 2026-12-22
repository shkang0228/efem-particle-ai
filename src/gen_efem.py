# -*- coding: utf-8 -*-
"""범용 EFEM 데이터: 치수가 다른 가상 EFEM을 자동으로 만들어 GPU로 계산 -> results/generic.jsonl
python gen_efem.py --n 1000 [--lo 0 --hi 500]     (끊겨도 이어서)
python gen_efem.py --one                          (1건 시간 재기)
가상 EFEM = 로드포트 2~4대, 왼쪽 얼라이너 타워(있음/없음), 천장 FFU, 가운데 ATM 로봇(주행축·몸통·팔·손), 앞·뒤 타공 바닥판.
sim.py 의 형상 상수와 부품 목록을 바꿔 끼워 같은 계산(LBM + 입자 추적)을 쓴다. 격자는 4 cm."""
import argparse, json, math, os, time, traceback, datetime
import numpy as np
import sim

PITCH_LP = 0.526                                     # 로드포트 간격 (SEMI E15 505 mm + 여유, 실제 EFEM 값)
RANGES = dict(n_lp=(2, 4.999), D=(0.60, 1.00), H=(1.50, 2.00), tower=(0, 1), margin=(0.03, 0.25), cov=(0.55, 0.95),
              yr=(0.35, 0.65), U=(0.20, 0.45), sf=(0.10, 0.51), sr=(0.10, 0.51), xr=(-0.4, 0.4), logd=(math.log10(0.1), math.log10(5.0)))

def lhs(n, seed=0):
    r = np.random.default_rng(seed)
    cols = {k: (r.permutation(n) + r.random(n)) / n for k in RANGES}
    out = []
    for i in range(n):
        c = {k: lo + cols[k][i] * (hi - lo) for k, (lo, hi) in RANGES.items()}
        c["n_lp"] = int(c["n_lp"]); c["tower"] = int(c["tower"] > 0.5)
        out.append(c)
    return out

def box(n, lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float)
    s = (hi - lo) * 1000
    return dict(n=n, mn=list(lo * 1000), size=list(s), vol_cm3=float(np.prod(np.maximum(s, 0.1))) / 1000)

def setup(c):
    """sim 모듈의 형상을 가상 EFEM c 로 바꿔 끼움. 반환: 웨이퍼 높이 등 요약."""
    n, D, H, m = c["n_lp"], c["D"], c["H"], c["margin"]
    Wb = n * PITCH_LP + 2 * m                          # EFEM 본체 폭
    tw = 0.50 if c["tower"] else 0.0
    sim.DX = 0.04
    sim.X0, sim.X1, sim.Y0, sim.Y1, sim.Z0, sim.Z1 = -tw - 0.02, Wb, -0.06, D, 0.10, 0.10 + H
    sim.LPM_X = tuple(m + PITCH_LP / 2 + i * PITCH_LP for i in range(n))
    sim.Y_MID = D / 2
    W = sim.X1 - sim.X0; nf = max(1, math.ceil(W / 1.05)); seg = W / nf; s = math.sqrt(c["cov"])
    sim.FFU = [((sim.X0 + k * seg + seg * (1 - s) / 2, sim.X0 + (k + 1) * seg - seg * (1 - s) / 2), (D * (1 - s) / 2, D - D * (1 - s) / 2)) for k in range(nf)]
    fy1 = min(0.30, 0.38 * D)
    win = [(m, 0.06, Wb - m, fy1), (m, D - 0.27, Wb - m, D - 0.06)]       # 앞판 창, 뒤판 창 (가운데는 받침 빔)
    sim.plate_windows = lambda: win
    xr_c = Wb / 2 + c["xr"] * (Wb / 2 - 0.25); yr = c["yr"] * D
    z_w = 0.93                                         # 웨이퍼 높이 (로드포트 FOUP 높이)
    P = [box("KK130 주행축", (m, yr - 0.08, 0.10), (Wb - m, yr + 0.08, 0.18)),
         box("02-M002 몸통", (xr_c - 0.14, yr - 0.14, 0.18), (xr_c + 0.14, yr + 0.14, 0.76)),
         box("01-M005_TOP-PLATE", (xr_c - 0.12, yr - 0.12, 0.76), (xr_c + 0.12, yr + 0.12, 0.78)),
         box("07-M002 1팔", (xr_c - 0.06, yr - 0.30, 0.78), (xr_c + 0.06, yr + 0.06, 0.84)),
         box("08-M001_ELBOW-HOUSING", (xr_c - 0.06, yr - 0.36, 0.78), (xr_c + 0.06, yr - 0.28, 0.86)),
         box("09-M001 2팔", (xr_c - 0.05, yr - 0.36, 0.86), (xr_c + 0.30, yr - 0.27, 0.90)),
         box("10-M001_LOWER-HAND-BASE", (xr_c + 0.24, yr - 0.38, 0.88), (xr_c + 0.36, yr - 0.25, 0.92)),
         box("99-REF001 웨이퍼", (xr_c + 0.30 - 0.15, yr - 0.315 - 0.15, z_w - 0.001), (xr_c + 0.30 + 0.15, yr - 0.315 + 0.15, z_w))]
    if tw:                                             # 왼쪽 타워: 아래 전장칸 막힘, 위 얼라이너 칸은 본체 쪽으로 열림
        P += [box("전장칸", (sim.X0, 0, 0.10), (-0.01, D, 0.81)),
              box("얼라이너", (-tw + 0.10, D / 2 - 0.15, 0.81), (-0.12, D / 2 + 0.15, 1.05))]
    sim._PARTS = P
    return dict(Wb=Wb, tw=tw, n_ffu=nf, xr_c=xr_c, yr=yr)

def run(c, n_each=5000, **kw):
    info = setup(c)
    r = sim.run_case(c["U"], None, 0.0, 0.0, 10 ** c["logd"], n_each=n_each, sigma=(c["sf"], c["sr"]), log=lambda m: None, **kw)
    return r, info

def main(n, lo, hi, seed):
    out = os.path.join(sim.HERE, "results", f"generic_{lo}.jsonl")   # 병렬 실행마다 따로 써서 줄 섞임 방지
    done = {json.loads(l)["case"] for l in open(out, encoding="utf-8")} if os.path.exists(out) else set()
    for i, c in enumerate(lhs(n, seed)):
        if i in done or i < lo or (hi is not None and i >= hi):
            continue
        t0 = time.time()
        try:
            r, info = run(c)
            row = dict(case=i, inputs=c, geom=info, flow=r["flow"], particles=r["particles"], sec=round(time.time() - t0, 1))
            open(out, "a", encoding="utf-8").write(json.dumps(row, ensure_ascii=False) + "\n")
            p = r["particles"]
            print(f"[{datetime.datetime.now():%H:%M:%S}] {i:4d} LP{c['n_lp']} D{c['D']:.2f} H{c['H']:.2f} 타워{c['tower']} U{c['U']:.2f} -> 배기 {p['exhaust_pct']:.1f}% 수지 {r['flow']['mass_err_pct']}% {row['sec']}s", flush=True)
        except Exception as e:
            print(f"{i} 실패 {e!r}\n{traceback.format_exc()}", flush=True)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=1000); ap.add_argument("--lo", type=int, default=0)
    ap.add_argument("--hi", type=int); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--one", action="store_true")
    a = ap.parse_args()
    if a.one:
        for c in lhs(4, 1)[:2]:
            t = time.time(); r, info = run(c); print(c["n_lp"], info, r["flow"]["mass_err_pct"], r["particles"]["exhaust_pct"], round(time.time() - t, 1), "s", r["cells"], "칸")
    else:
        main(a.n, a.lo, a.hi, a.seed)
