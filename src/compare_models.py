# -*- coding: utf-8 -*-
"""배출시간 예측 모델 5개를 같은 847건, 같은 5겹 분할로 채점 → results/model_compare.json   python src/compare_models.py
python src/compare_models.py --curve   선택한 모델의 학습 데이터 수별 R² → results/model_curve.json"""
import json, os, sys, time, warnings
import numpy as np
from joblib import Parallel, delayed
import ai_generic as g
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.gaussian_process import GaussianProcessRegressor as GP
from sklearn.gaussian_process.kernels import ConstantKernel as C, Matern, WhiteKernel
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold
warnings.filterwarnings("ignore")
X, Y, n = g.load(); X = (X - g.LO) / (g.HI - g.LO); y = Y[:, 2]; g.ai.XN = g.KEYS

def net(a, b, t): return g.ai.predict(g.ai.fit(a, b[:, None]), t)[:, 0]
def gp(a, b, t):
    warnings.filterwarnings("ignore"); return GP(C(1) * Matern(np.ones(a.shape[1]), (1e-2, 1e3), nu=2.5) + WhiteKernel(.1), normalize_y=True).fit(a, b).predict(t)
sk = lambda f: lambda a, b, t: f().fit(a, b).predict(t)
M = {"선형 회귀": sk(LinearRegression), "랜덤 포레스트": sk(lambda: RandomForestRegressor(300, random_state=0, n_jobs=4)),
     "그래디언트 부스팅": sk(lambda: HistGradientBoostingRegressor(random_state=0)), "신경망 5개 평균": net,
     "가우시안 프로세스": gp}   # 겹마다 커널도 새로 맞춤
if "--curve" in sys.argv:
    q = {}
    for m in (100, 200, 400):
        P = np.zeros(len(y))
        for a, b in KFold(5, shuffle=True, random_state=0).split(X): s = np.random.default_rng(0).permutation(a)[:m]; P[b] = M["가우시안 프로세스"](X[s], y[s], X[b])
        q[m] = round(float(g.ai.r2(y, P)), 3); print(m, q[m], flush=True)
    json.dump(q, open(os.path.join(g.ai.RES, "model_curve.json"), "w")); sys.exit()
out = {}; print(f"가상 EFEM {n}건 중 {len(y)}건, 5겹 교차검증 (배출시간)", flush=True)
for k, f in M.items():
    t0 = time.time(); P = np.zeros(len(y)); F = list(KFold(5, shuffle=True, random_state=0).split(X))
    if k == "가우시안 프로세스": Q = Parallel(n_jobs=5, inner_max_num_threads=2, backend="loky")(delayed(gp)(X[a], y[a], X[b]) for a, b in F)      # 느려서 5겹을 동시에
    else: Q = [f(X[a], y[a], X[b]) for a, b in F]
    for (a, b), q in zip(F, Q): P[b] = q
    R = [float(g.ai.r2(y[b], P[b])) for a, b in F]
    out[k] = dict(R2=round(float(g.ai.r2(y, P)), 3), MAE_s=round(float(np.abs(y - P).mean()), 3), 겹별_R2=[round(r, 3) for r in R], 시간_s=round(time.time() - t0, 1)); print(f"{k}: R2 {out[k]['R2']:.3f}  평균 오차 {out[k]['MAE_s']:.2f}초  (겹별 {out[k]['겹별_R2']})", flush=True)
json.dump(dict(건수=len(y), 전체=n, 결과=out), open(os.path.join(g.ai.RES, "model_compare.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
