# -*- coding: utf-8 -*-
"""치수가 다른 EFEM 3종에서 AI 추천 전후를 GPU로 재계산.  python src/any_efem_check.py 0 2  → results/any_efem_check0.json"""
import json, os, pickle, sys
import any_efem as A, gen_efem as G
EF = {"2포트 소형": dict(n_lp=2, D=.75, H=1.6, tower=0, margin=.08, cov=.75, yr=.5), "3포트 깊은형": dict(n_lp=3, D=.95, H=1.8, tower=1, margin=.12, cov=.7, yr=.5), "4포트 대형": dict(n_lp=4, D=.9, H=1.9, tower=1, margin=.1, cov=.67, yr=.5)}
k, n = int(sys.argv[1]), int(sys.argv[2]); M = pickle.load(open(A.PKL, "rb")); J = []
for nm, g in EF.items():
    c = {**g, "U": .36, "sf": .224, "sr": .222, "xr": 0., "logd": A.OURS["logd"]}; q = A.recommend(M, c, 20.); J += [(nm, "추천 전", c), (nm, "추천 후", {**c, "sf": q[0], "sr": q[1]})]
out = []
for nm, w, c in J[k::n]:
    r, _ = G.run(c); p = A.predict(M, [c]); out.append(dict(EFEM=nm, 안=w, sf=c["sf"], sr=c["sr"], AI_배출=float(p["sec"][0]), GPU_배출=float(r["particles"]["mean_res_s"]), GPU_안빠짐=float(100 - r["particles"]["exhaust_pct"]), 수지=r["flow"]["mass_err_pct"], 잔차=r["flow"]["resid"])); print(out[-1], flush=True)
json.dump(out, open(os.path.join(A.RES, f"any_efem_check{k}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
