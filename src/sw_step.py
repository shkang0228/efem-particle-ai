# -*- coding: utf-8 -*-
"""SOLIDWORKS Flow Simulation 대조용: 바깥 상자에서 공기 부피(nfx_geom)를 뺀 닫힌 고체 STEP + 창별 출구 유량. 출력 sw_check/"""
import json, math, os, sys
import nfx_geom as G, sim
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.STEPControl import STEPControl_Reader, STEPControl_Writer, STEPControl_AsIs
from OCP.gp import gp_Pnt

O = os.path.join(sim.HERE, "sw_check"); os.makedirs(O, exist_ok=True)
r = STEPControl_Reader(); r.ReadFile(os.path.join(G.OUT, "efem_air.stp")); r.TransferRoots(); air = r.OneShape()
box = BRepPrimAPI_MakeBox(gp_Pnt(-540, -40, 80), gp_Pnt(1600, 820, 1820)).Shape()
w = STEPControl_Writer(); w.Transfer(BRepAlgoAPI_Cut(box, air).Shape(), STEPControl_AsIs); w.Write(os.path.join(O, "EFEM_solid.stp"))

out = {}
for name, c in G.PLANS.items():
    g, K = G.grid(c["sigma"]); op = g["open_floor"].numpy(); Q = float(g["ffu"].sum()) * 4e-4 * c["U"]; W = []
    import numpy as np
    lab = np.zeros(op.shape, int); n = 0                      # 이어진 창 묶기
    for i, j in np.argwhere(op):
        if lab[i, j]: continue
        n += 1; st = [(i, j)]
        while st:
            a, b = st.pop()
            if 0 <= a < op.shape[0] and 0 <= b < op.shape[1] and op[a, b] and not lab[a, b]: lab[a, b] = n; st += [(a+1, b), (a-1, b), (a, b+1), (a, b-1)]
    for k in range(1, n + 1):
        ij = np.argwhere(lab == k); fr = ij[:, 1].mean() < 23
        W.append(dict(앞=bool(fr), 면적=len(ij) * 4e-4, K=K[0] if fr else K[1], 상자_mm=[int(-520 + 20*ij[:, 0].min()), int(-60 + 20*ij[:, 1].min()), int(-500 + 20*ij[:, 0].max()), int(-40 + 20*ij[:, 1].max())]))
    s = sum(v["면적"] / math.sqrt(v["K"]) for v in W)
    for v in W: v["Q_m3s"] = Q * v["면적"] / math.sqrt(v["K"]) / s
    out[name] = dict(U=c["U"], Q=Q, 창=W); assert abs(sum(v["Q_m3s"] for v in W) - Q) < 1e-9
    print(name, "Q %.4f 앞 비율 %.1f%%" % (Q, 100 * sum(v["Q_m3s"] for v in W if v["앞"]) / Q), "판 ΔP %.2f Pa" % (.6 * K[0] * (next(v["Q_m3s"]/v["면적"] for v in W if v["앞"])) ** 2)); [print("  ", v) for v in W]
json.dump(out, open(os.path.join(O, "조건.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
