# -*- coding: utf-8 -*-
"""1,000건 AI가 고른 우리 EFEM 바닥판을 실제 부품 배치로 GPU 재확인 → results/ours_1000.json.  python src/ours_1000.py
풍속은 기존 추천안과 같은 0.42 m/s (팬 조건을 그대로 두고 바닥판만 비교), 운전 조건 6개도 ai_report.json 재확인과 동일. 앞판 강도 때문에 리브 FB 6x40 을 넣고 그 자리 구멍을 뺀 최종 제작안."""
import json, os, pickle, sys
import numpy as np
import ai, any_efem as g, floor_plate as fp, sim
sys.stdout.reconfigure(encoding="utf-8")
M = pickle.load(open(g.PKL, "rb")); U = .42; c = {**g.OURS, "U": U}
a, b = g.recommend(M, c, 20.); pit = np.arange(13, 30.5, .5); near = lambda s: float(pit[np.argmin([abs(fp.ratio(10, p) - s) for p in pit])])
pa, pb = near(a), near(b); r = fp.design(d=10, p=pa, rear=(10, pb), rib=(6, 40)); print("AI", a, b, "→ 간격", pa, pb, "실제 비율", r["sf"], r["sr"], "구멍", r["n"], flush=True)
old = json.load(open(os.path.join(ai.RES, "ai_report.json"), encoding="utf-8"))["재확인"]; out = []
for q in old["추천안"]:
    s = sim.run_case(U=U, sigma=(r["sf"], r["sr"]), xr=q["xr"], dz=q["dz"], d_um=q["d_um"], log=lambda m: None); p = s["particles"]
    e = g.predict(M, [{**c, "sf": r["sf"], "sr": r["sr"], "xr": min(.4, max(-.4, (.913 + q["xr"] - .789) / .539)), "logd": np.log10(q["d_um"])}], ours=True)["sec"][0]
    out.append(dict(AI_배출시간=float(e), xr=q["xr"], dz=q["dz"], d_um=q["d_um"], 공기량오차_pct=s["flow"]["mass_err_pct"], 안빠진먼지=100 - p["exhaust_pct"], 배출시간=p["mean_res_s"], 위험도=p["zone_ppm_s"], 웨이퍼부착_ppm=p["wafer_ppm"], FOUP_ppm=p["foup_ppm"]))
    print(out[-1], "| 200건 안:", q["시뮬"], flush=True)
json.dump(dict(U=U, 앞=pa, 뒤=pb, sf=r["sf"], sr=r["sr"], 구멍수=r["n"], 압력손실_Pa=float(ai.plate_dp(U, r["sf"], r["sr"])), 동력_W=float(ai.power(U, r["sf"], r["sr"])), 조건=out), open(os.path.join(ai.RES, "ours_1000.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
m = lambda k: (max(x[k] for x in out), np.mean([x[k] for x in out])); print("최악/평균 안빠진먼지", m("안빠진먼지"), "배출시간", m("배출시간"), "위험도", m("위험도"))
