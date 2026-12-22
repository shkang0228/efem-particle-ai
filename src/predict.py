# -*- coding: utf-8 -*-
"""학습된 AI(results/model.pt)로 바로 예측하는 화면. 슬라이더를 움직이면 먼지 예측과 바닥판 구멍 수가 바뀐다.
python predict.py            화면
python predict.py --check    자체 검사"""
import json, math, os, sys
import numpy as np
import torch
import ai, floor_plate

ck = torch.load(os.path.join(ai.RES, "model.pt"), weights_only=False, map_location=ai.dev)
ms = []
for st in ck["states"]:
    m = ai.Net(len(ck["mu"])).to(ai.dev); m.load_state_dict(st); ms.append(m)
MODEL = dict(ms=ms, mu=ck["mu"], sd=ck["sd"])
REP = json.load(open(os.path.join(ai.RES, "ai_report.json"), encoding="utf-8"))
PLATE = {float(p): floor_plate.design(d=ai.HOLE_D, p=p) for p in ai.PITCH}

def predict(U, pf, pr, xr, dz, d_um):
    a, b = PLATE[pf], PLATE[pr]
    x = np.array([[U, a["sf"], b["sr"], xr, dz, math.log10(d_um)]])
    y = ai.gy(ai.predict(MODEL, (x - ck["LO"]) / (ck["HI"] - ck["LO"])))[0]
    n = sum(q["n"] for q in a["plates"] if q["name"][-1] == "a") + sum(q["n"] for q in b["plates"] if q["name"][-1] == "b")
    return dict(left=y[1], sec=y[2], dp=float(ai.plate_dp(U, a["sf"], b["sr"])), W=float(ai.power(U, a["sf"], b["sr"])), holes=n)

def check():
    r, w = REP["추천안"], REP["최악_운전조건"]
    y = predict(r["U"], r["앞판_간격_mm"], r["뒤판_간격_mm"], w["xr"], w["dz"], w["d_um"])
    assert abs(y["left"] - r["최악_안빠진먼지_pct"]) < 0.05 and y["holes"] == REP["추천_바닥판"]["리브없을때_구멍수"], (y, r)
    print("자체 검사 통과", {k: round(float(v), 2) for k, v in y.items()})

def gui():
    import tkinter as tk
    root = tk.Tk(); root.title("EFEM 먼지 예측 AI"); root.configure(bg="white", padx=24, pady=18)
    F = ("Malgun Gothic", 11)
    r = REP["추천안"]
    rows = [("FFU 풍속 [m/s]", 0.20, 0.45, 0.01, r["U"]), ("앞 바닥판 구멍 간격 [mm]", 13, 30, 0.5, r["앞판_간격_mm"]),
            ("뒤 바닥판 구멍 간격 [mm]", 13, 30, 0.5, r["뒤판_간격_mm"]), ("로봇 좌우 위치 [m]", -0.55, 0.40, 0.05, 0.0),
            ("로봇 높이 [m]", 0.0, 0.25, 0.05, 0.1), ("먼지 크기 [µm]", 0.1, 5.0, 0.1, 0.5)]
    out = tk.StringVar(); S = []
    def show(_=None):
        y = predict(*(s.get() for s in S))
        out.set(f"안 빠진 먼지   {y['left']:.1f} %\n평균 배출시간   {y['sec']:.1f} 초\n바닥판 압력손실   {y['dp']:.1f} Pa\n"
                f"팬 동력(추정)   {y['W']:.0f} W\n구멍 수   Ø{ai.HOLE_D} × {y['holes']}개")
    for i, (t, lo, hi, step, v) in enumerate(rows):
        tk.Label(root, text=t, font=F, bg="white", anchor="w", width=24).grid(row=i, column=0, sticky="sw", pady=4)
        s = tk.Scale(root, from_=lo, to=hi, resolution=step, orient="horizontal", length=360, bg="white", highlightthickness=0, font=F)
        s.set(v); s.grid(row=i, column=1); S.append(s)
    for s in S:
        s.config(command=show)
    tk.Label(root, textvariable=out, font=("Malgun Gothic", 16, "bold"), bg="#eef4f7", justify="left", padx=20, pady=14).grid(row=6, column=0, columnspan=2, sticky="ew", pady=(14, 6))
    cv = REP["교차검증_5겹"]
    tk.Label(root, font=("Malgun Gothic", 9), bg="white", fg="#555", justify="left",
             text=f"교차검증 R²: 안 빠진 먼지 {cv[ai.YN[1]]['R2_AI']}, 배출시간 {cv[ai.YN[2]]['R2_AI']}. 처음 값은 AI 추천안입니다.\n"
                  "조건끼리 비교하는 용도이며 실제 오염량이 아닙니다.").grid(row=7, column=0, columnspan=2, sticky="w")
    show()
    return root

if __name__ == "__main__":
    check() if "--check" in sys.argv else gui().mainloop()
