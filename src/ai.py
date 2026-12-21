# -*- coding: utf-8 -*-
"""GPU 대리모델(AI) 학습 -> 성능(R², MAE) -> 최적 설계 추천 -> (선택) 시뮬레이션으로 재확인.
python ai.py              학습·추천
python ai.py --verify     추천안을 sim 으로 다시 계산해 AI 예측과 비교 (GPU 필요)"""
import argparse, json, math, os, time
import numpy as np
import torch
import floor_plate, sim
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 저장소 맨 위 (코드는 src/)
RES = os.path.join(HERE, "results")
import logging; logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
from matplotlib import font_manager as _fm
for _f in ("C:/Windows/Fonts/malgun.ttf", "/usr/share/fonts/truetype/nanum/NanumGothic.ttf", "/usr/share/fonts/truetype/nanum/NanumSquare_acR.ttf"):
    if os.path.exists(_f):
        _fm.fontManager.addfont(_f); plt.rcParams["font.family"] = _fm.FontProperties(fname=_f).get_name(); break
plt.rcParams["axes.unicode_minus"] = False
dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")

XN = ["U", "sf", "sr", "xr", "dz", "logd"]                    # 풍속, 앞·뒤 바닥판 구멍 비율, 로봇 위치·높이, 먼지 크기
LO = np.array([0.20, 0.10, 0.10, -0.55, 0.00, math.log10(0.1)]); HI = np.array([0.45, 0.51, 0.51, 0.40, 0.25, math.log10(5.0)])
# FOUP 유입·웨이퍼 부착은 거의 모든 건이 0이라 학습에서 빼고 개수만 보고한다
YN = ["웨이퍼 위 위험도 [ppm·s]", "안 빠진 먼지 [%]", "평균 배출시간 [s]"]

def load():
    rows = [json.loads(l) for l in open(os.path.join(RES, "dataset.jsonl"), encoding="utf-8") if l.strip()]
    rows = [r for r in rows if abs(r["flow"]["mass_err_pct"]) <= 5]      # 공기량이 안 맞는 건은 학습에서 제외
    X = np.array([[*(r["inputs"][k] for k in XN[:5]), math.log10(r["inputs"]["d_um"])] for r in rows])
    p = [r["particles"] for r in rows]
    Y = np.array([[x["zone_ppm_s"], 100 - x["exhaust_pct"], x["mean_res_s"]] for x in p])
    return X, Y, rows

# 위험도는 0 근처부터 크게 퍼져서 log1p 로 학습
def fy(Y): return np.column_stack([np.log1p(Y[:, 0]), Y[:, 1], Y[:, 2]])
def gy(Z): return np.column_stack([np.expm1(Z[:, 0]).clip(0), Z[:, 1].clip(0, 100), Z[:, 2]])

class Net(torch.nn.Module):
    """직선 모델 + 신경망 보정. 데이터가 적으면 직선 모델에 가까워진다."""
    def __init__(s, n_out):
        super().__init__()
        s.lin = torch.nn.Linear(len(XN), n_out)
        s.f = torch.nn.Sequential(torch.nn.Linear(len(XN), 64), torch.nn.SiLU(), torch.nn.Linear(64, 64), torch.nn.SiLU(), torch.nn.Linear(64, n_out))
        torch.nn.init.zeros_(s.f[-1].weight); torch.nn.init.zeros_(s.f[-1].bias)
    def forward(s, x): return s.lin(x) + s.f(x)

def fit(Xn, Z, epochs=2000, n_model=5, patience=200):
    """학습 자료의 20 %를 떼어 두고 그 오차가 가장 작을 때 멈춘다(과적합 방지). 5개를 만들어 평균."""
    mu, sd = Z.mean(0), Z.std(0) + 1e-9
    x = torch.tensor(Xn, dtype=torch.float32, device=dev); z = torch.tensor((Z - mu) / sd, dtype=torch.float32, device=dev)
    ms = []
    for k in range(n_model):
        torch.manual_seed(k)
        idx = np.random.default_rng(100 + k).permutation(len(Xn)); nv = max(2, len(Xn) // 5)
        va, tr = torch.as_tensor(idx[:nv], device=dev), torch.as_tensor(idx[nv:], device=dev)
        m = Net(Z.shape[1]).to(dev)
        w, *_ = np.linalg.lstsq(np.column_stack([Xn[idx[nv:]], np.ones(len(tr))]), ((Z - mu) / sd)[idx[nv:]], rcond=None)
        with torch.no_grad():                                    # 직선 모델 해에서 시작
            m.lin.weight.copy_(torch.as_tensor(w[:-1].T)); m.lin.bias.copy_(torch.as_tensor(w[-1]))
        opt = torch.optim.AdamW(m.parameters(), 1e-3, weight_decay=1e-2)
        best, state, wait = float("inf"), None, 0
        for _ in range(epochs):
            with torch.no_grad(): v = float(((m(x[va]) - z[va]) ** 2).mean())
            if v < best - 1e-5: best, state, wait = v, {n: p.clone() for n, p in m.state_dict().items()}, 0
            else: wait += 1
            if wait > patience: break
            opt.zero_grad(); ((m(x[tr]) - z[tr]) ** 2).mean().backward(); opt.step()
        m.load_state_dict(state); ms.append(m)
    return dict(ms=ms, mu=mu, sd=sd)

def predict(m, Xn):
    x = torch.as_tensor(Xn, dtype=torch.float32, device=dev)
    with torch.no_grad():
        z = torch.stack([k(x) for k in m["ms"]]).mean(0).cpu().numpy()
    return z * m["sd"] + m["mu"]

def r2(y, p): return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()

def cv(Xn, Z, Y, k=5):
    idx = np.random.default_rng(0).permutation(len(Xn)); fold = np.array_split(idx, k)
    P = np.zeros_like(Y); PL = np.zeros_like(Y)
    for f in fold:
        tr = np.setdiff1d(idx, f)
        m = fit(Xn[tr], Z[tr]); P[f] = gy(predict(m, Xn[f]))
        A = np.column_stack([Xn[tr], np.ones(len(tr))])               # 비교용 선형 회귀
        w = np.linalg.lstsq(A, Z[tr], rcond=None)[0]
        PL[f] = gy(np.column_stack([Xn[f], np.ones(len(f))]) @ w)
    out = {}
    for j, n in enumerate(YN):
        out[n] = dict(R2_AI=round(float(r2(Z[:, j], fy(P)[:, j])), 3), R2_선형=round(float(r2(Z[:, j], fy(PL)[:, j])), 3),
                      MAE_AI=round(float(np.abs(Y[:, j] - P[:, j]).mean()), 3), 범위=[round(float(Y[:, j].min()), 2), round(float(Y[:, j].max()), 2)])
    return out, P

# 팬 동력 [W] = (필터 + 바닥 타공판 압력손실) x 풍량 / 효율. 앞·뒤 바닥판은 나란히 있어 압력손실이 같다.
A_FFU, ETA = 2 * 0.886 * 0.634, 0.5
A_WIN = [sum((w[2] - w[0]) * (w[3] - w[1]) for p in floor_plate.PLATES if p["name"][-1] == k for w in p["windows"]) / 1e6 for k in "ab"]
def plate_dp(U, sf, sr):
    return 0.6 * (U * A_FFU / (A_WIN[0] / np.sqrt(sim.plate_K(sf)) + A_WIN[1] / np.sqrt(sim.plate_K(sr)))) ** 2
def power(U, sf, sr):
    return (140.0 * U / 0.25 + plate_dp(U, sf, sr)) * U * A_FFU / ETA    # ULPA 140 Pa @0.25 m/s, 풍속에 비례(가정)

HOLE_D, PITCH = 10, np.arange(13, 30.5, 0.5)                    # 실제로 만들 수 있는 바닥판만 후보: 구멍 하나로 통일, 간격만 변경
def candidates():
    """풍속 x 앞판 간격 x 뒤판 간격. 구멍 비율은 실제 배치에서 센 값."""
    F = [floor_plate.design(d=HOLE_D, p=p) for p in PITCH]
    sf, sr = np.array([r["sf"] for r in F]), np.array([r["sr"] for r in F])
    u, a, b = (g.ravel() for g in np.meshgrid(np.arange(0.20, 0.4501, 0.01), range(len(PITCH)), range(len(PITCH)), indexing="ij"))
    return np.column_stack([u, sf[a], sr[b]]), np.column_stack([PITCH[a], PITCH[b]])

R2_MIN = 0.3                                                   # 교차검증 R² 가 이보다 낮은 항목은 추천 기준에서 뺌 (200건 결과를 보기 전에 정함)
def optimize(m, use):
    """설계(풍속, 앞·뒤 바닥판)마다 운전 조건(로봇 위치·높이·입자 크기) 전체에서 가장 나쁜 값을 위험으로 봄."""
    D, pit = candidates(); n = len(D)
    ops = np.array(np.meshgrid(np.linspace(-0.55, 0.40, 6), np.linspace(0, 0.25, 3), np.linspace(math.log10(0.1), math.log10(5), 3))).reshape(3, -1).T
    X = np.column_stack([np.repeat(D, len(ops), 0), np.tile(ops, (n, 1))])
    t0 = time.time()
    Yp = gy(predict(m, (X - LO) / (HI - LO)))
    t_eval = time.time() - t0
    Yp = Yp.reshape(n, len(ops), -1)
    worst_zone, worst_left = Yp[:, :, 0].max(1), Yp[:, :, 1].max(1)
    P = power(*D.T)
    risk = use[0] * worst_zone / (worst_zone.max() + 1e-9) + use[1] * worst_left / (worst_left.max() + 1e-9)
    ok = risk <= np.quantile(risk, 0.10)                       # 위험 하위 10 % 안에서
    best = np.flatnonzero(ok)[np.argmin(P[ok])]                # 동력이 가장 작은 안
    worst_op = ops[np.argmax(use[0] * Yp[best, :, 0] / (Yp[:, :, 0].max() + 1e-9) + use[1] * Yp[best, :, 1] / (Yp[:, :, 1].max() + 1e-9))]
    base = np.argmin(np.abs(D[:, 0] - 0.30) * 100 + np.abs(pit - 20).sum(1))      # 비교 기준: 0.3 m/s, 앞뒤 모두 간격 20
    return dict(D=D, pit=pit, P=P, risk=risk, wz=worst_zone, wl=worst_left, best=best, worst_op=worst_op, n_eval=len(X), t_eval=t_eval, base=base)

def main(verify):
    X, Y, rows = load()
    Xn = (X - LO) / (HI - LO); Z = fy(Y)
    t0 = time.time(); cvr, P = cv(Xn, Z, Y); t_cv = time.time() - t0
    m = fit(Xn, Z)
    torch.save(dict(states=[k.state_dict() for k in m["ms"]], mu=m["mu"], sd=m["sd"], LO=LO, HI=HI), os.path.join(RES, "model.pt"))
    use = [float(cvr[n]["R2_AI"] >= R2_MIN) for n in YN[:2]]
    if not any(use):
        raise SystemExit(f"추천 불가: 위험도·안 빠진 먼지 모두 교차검증 R² < {R2_MIN}  {cvr}")
    o = optimize(m, use)
    b, s = o["best"], o["base"]
    sim_sec = float(np.mean([r["total_sec"] for r in rows]))
    rep = dict(데이터=len(rows), 웨이퍼부착_0아닌건=sum(r["particles"]["wafer_ppm"] > 0 for r in rows),
               FOUP유입_0아닌건=sum(r["particles"]["foup_ppm"] > 0 for r in rows), 위험도_0아닌건=int((Y[:, 0] > 0).sum()), 장치=str(dev), 교차검증_5겹=cvr, 추천에_쓴_항목=[n for n, u in zip(YN, use) if u], 학습시간_s=round(t_cv, 1),
               시뮬레이션_1건_s=round(sim_sec, 1), AI_1건_ms=round(1000 * o["t_eval"] / o["n_eval"], 5),
               AI_평가수=o["n_eval"], AI_평가시간_s=round(o["t_eval"], 3),
               시간단축_pct=round(100 * (1 - (o["t_eval"] / o["n_eval"]) / sim_sec), 4),
               **{nm: dict(U=round(float(o["D"][k, 0]), 2), 구멍지름_mm=HOLE_D, 앞판_간격_mm=float(o["pit"][k, 0]), 뒤판_간격_mm=float(o["pit"][k, 1]),
                           앞판_구멍비율=round(float(o["D"][k, 1]), 3), 뒤판_구멍비율=round(float(o["D"][k, 2]), 3),
                           바닥판_압력손실_Pa=round(float(plate_dp(*o["D"][k])), 1), 동력_W=round(float(o["P"][k]), 1),
                           최악_웨이퍼위험=round(float(o["wz"][k]), 2), 최악_안빠진먼지_pct=round(float(o["wl"][k]), 2)) for nm, k in (("추천안", b), ("기준안", s))},
               최악_운전조건=dict(xr=round(float(o["worst_op"][0]), 3), dz=round(float(o["worst_op"][1]), 3), d_um=round(10 ** float(o["worst_op"][2]), 3)))
    # 그림: 예측 vs 실제, 위험-동력
    fig, axs = plt.subplots(1, 4, figsize=(18, 4.3))
    for j in range(3):
        a = axs[j]; a.scatter(Y[:, j], P[:, j], s=10)
        lim = [min(Y[:, j].min(), P[:, j].min()), max(Y[:, j].max(), P[:, j].max())]
        a.plot(lim, lim, "r--", lw=1); a.set_title(f"{YN[j]}\nR²={cvr[YN[j]]['R2_AI']}", fontsize=9)
        a.set_xlabel("시뮬레이션"); a.set_ylabel("AI 예측")
        if j == 0: a.set_xscale("symlog"); a.set_yscale("symlog")
    a = axs[3]; sc = a.scatter(o["P"], o["risk"], c=o["D"][:, 1] - o["D"][:, 2], s=3, cmap="coolwarm")
    a.scatter(o["P"][b], o["risk"][b], c="r", s=80, marker="*", label="추천안"); a.scatter(o["P"][s], o["risk"][s], c="k", s=50, marker="x", label="기준안")
    a.set_xlabel("팬 동력 [W]"); a.set_ylabel("최악 오염 위험(정규화)"); a.legend(); fig.colorbar(sc, ax=a, label="앞판 - 뒤판 구멍 비율")
    fig.tight_layout(); os.makedirs(os.path.join(RES, "figs"), exist_ok=True)
    fig.savefig(os.path.join(RES, "figs", "ai_result.png"), dpi=130); plt.close(fig)
    if verify:                                                   # 추천안·기준안을 같은 운전 조건 6개(최악 조건 + 고르게 뽑은 5개)에서 시뮬레이션으로 재확인
        rng = np.random.default_rng(7); q = np.column_stack([(rng.permutation(5) + rng.random(5)) / 5 for _ in range(3)])
        ops = np.vstack([o["worst_op"], LO[3:] + q * (HI[3:] - LO[3:])])
        ver = {}
        e = np.argmin(np.abs(o["D"][:, 0] - o["D"][b, 0]) * 100 + np.abs(o["pit"] - 20).sum(1))    # 추천 풍속 + 균일한 판: 바닥판만의 효과를 가려냄
        for nm, k in (("추천안", b), ("기준안", s), ("추천풍속_균일판", e)):
            ver[nm] = []
            for wo in ops:
                x = dict(U=float(o["D"][k, 0]), sigma=(float(o["D"][k, 1]), float(o["D"][k, 2])), xr=float(wo[0]), dz=float(wo[1]), d_um=float(10 ** wo[2]))
                r = sim.run_case(**x, log=lambda m: None); r, fl = r["particles"], r["flow"]
                pr = gy(predict(m, ((np.array([*o["D"][k], *wo]) - LO) / (HI - LO))[None]))[0]
                ver[nm].append(dict(xr=round(x["xr"], 3), dz=round(x["dz"], 3), d_um=round(x["d_um"], 3), 공기량오차_pct=fl["mass_err_pct"],
                    시뮬=dict(위험도=round(r["zone_ppm_s"], 2), 안빠진먼지=round(100 - r["exhaust_pct"], 2), 배출시간=round(r["mean_res_s"], 2), 웨이퍼부착_ppm=r["wafer_ppm"], FOUP_ppm=r["foup_ppm"]),
                    AI=dict(위험도=round(float(pr[0]), 2), 안빠진먼지=round(float(pr[1]), 2), 배출시간=round(float(pr[2]), 2))))
        rep["재확인"] = ver
        rep["재확인_요약"] = {nm: {f"{w}_{k}": round(float(np.mean([c[w][k] for c in v])), 2) for k in ("위험도", "안빠진먼지", "배출시간") for w in ("시뮬", "AI")} for nm, v in ver.items()}
    r = floor_plate.design(d=HOLE_D, p=o["pit"][b, 0], rear=(HOLE_D, o["pit"][b, 1]))        # 추천 바닥판 치수표·그림 (STEP 은 floor_plate.py)
    os.makedirs(floor_plate.OUT, exist_ok=True)
    floor_plate.write_csv(r, os.path.join(floor_plate.OUT, "ai_recommended.csv")); floor_plate.write_png(r, os.path.join(floor_plate.OUT, "ai_recommended.png"))
    rep["추천_바닥판"] = dict(구멍수={q["name"]: q["n"] for q in r["plates"]}, 전체_구멍수=r["n"], 열린면적_m2=round(r["open_m2"], 4),
                          STEP_명령=f"python floor_plate.py --d {HOLE_D} --p {r['p']:g} --rear {HOLE_D} {r['rear'][1]:g}")
    json.dump(rep, open(os.path.join(RES, "ai_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--verify", action="store_true")
    main(ap.parse_args().verify)
