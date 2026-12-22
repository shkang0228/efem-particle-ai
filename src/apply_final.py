# -*- coding: utf-8 -*-
"""1,000건 AI의 최종 바닥판(리브 포함, results/ours_1000.json)을 ai_report.json 추천안으로 반영 → 스튜디오·그림·영상이 모두 이 안을 씀.
200건 AI가 고른 옛 추천안은 ai_report.json 의 '이전_추천안_200건' 에 보관.  python src/apply_final.py"""
import json, os, shutil, sys
import numpy as np
import ai, floor_plate as fp, predict
sys.stdout.reconfigure(encoding="utf-8"); J = os.path.join(ai.RES, "ai_report.json"); R = json.load(open(J, encoding="utf-8")); F = json.load(open(os.path.join(ai.RES, "ours_1000.json"), encoding="utf-8"))
if "이전_추천안_200건" not in R: R["이전_추천안_200건"] = dict(추천안=R["추천안"], 재확인=R["재확인"]["추천안"], 추천_바닥판=R["추천_바닥판"])
r = fp.design(d=10, p=F["앞"], rear=(10, F["뒤"]), rib=(6, 40)); bare = fp.design(d=10, p=F["앞"], rear=(10, F["뒤"])); w = R["최악_운전조건"]
assert r["n"] == F["구멍수"] and len(F["조건"]) == 6
old = R["이전_추천안_200건"]["재확인"]; ver = []
for c, q in zip(F["조건"], old):
    assert (c["xr"], c["dz"], c["d_um"]) == (q["xr"], q["dz"], q["d_um"])
    y = predict.predict(F["U"], F["앞"], F["뒤"], c["xr"], c["dz"], c["d_um"])
    ver.append(dict(xr=c["xr"], dz=c["dz"], d_um=c["d_um"], 공기량오차_pct=c["공기량오차_pct"], 시뮬={k: round(c[k], 2) for k in ("위험도", "안빠진먼지", "배출시간", "웨이퍼부착_ppm", "FOUP_ppm")},
                    AI=dict(안빠진먼지=round(y["left"], 2), 배출시간=round(c["AI_배출시간"], 2))))
R["재확인"]["추천안"] = ver
R["재확인_요약"]["추천안"] = {f"시뮬_{k}": round(float(np.mean([v["시뮬"][k] for v in ver])), 2) for k in ("위험도", "안빠진먼지", "배출시간")}
R["추천안"] = dict(U=F["U"], 구멍지름_mm=10, 앞판_간격_mm=F["앞"], 뒤판_간격_mm=F["뒤"], 앞판_구멍비율=round(F["sf"], 3), 뒤판_구멍비율=round(F["sr"], 3), 바닥판_압력손실_Pa=round(F["압력손실_Pa"], 1), 동력_W=round(F["동력_W"], 1), 리브_mm=[6, 40],
                  최악_안빠진먼지_pct=round(predict.predict(F["U"], F["앞"], F["뒤"], w["xr"], w["dz"], w["d_um"])["left"], 2))
R["추천_바닥판"] = dict(구멍수={q["name"]: q["n"] for q in r["plates"]}, 전체_구멍수=r["n"], 리브없을때_구멍수=bare["n"], 열린면적_m2=round(r["open_m2"], 4), STEP_명령=f"python src/floor_plate.py --d 10 --p {F['앞']:g} --rear 10 {F['뒤']:g} --rib 6 40")
json.dump(R, open(J, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
b = os.path.join(fp.OUT, "ai_recommended"); fp.write_csv(r, b + ".csv"); fp.write_png(r, b + ".png"); fp.write_step(r, b + ".stp"); fp.check(r, b + ".stp"); shutil.copy(b + ".png", os.path.join(fp.HERE, "docs", "ai_recommended.png"))
print(R["추천안"], R["추천_바닥판"], R["재확인_요약"], sep="\n")
