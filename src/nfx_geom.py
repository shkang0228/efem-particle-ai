# -*- coding: utf-8 -*-
"""NFX 대조용: 우리 EFEM에서 바람을 크게 막는 부품만 남긴 단순 형상. GPU 격자와 NFX용 STEP을 같은 상자 목록에서 만든다.
python src/nfx_geom.py        nfx_check/efem_air.stp (공기 부피) + 조건표
python src/nfx_geom.py --gpu  같은 형상을 GPU LBM으로 계산해 nfx_check/gpu_<안>.npz 저장"""
import json, os, sys
import numpy as np
import sim

OUT = os.path.join(sim.HERE, "nfx_check")
NX, NY, NZ = 105, 43, 85
# 칸 번호 [x0,x1) [y0,y1) [z0,z1), 2 cm 칸. sim.load_boxes 에서 내부를 많이 막는 순서로 고르고 전장 타워 아래 칸은 통째로 막음
BOX = {
    "전장칸(막힘)": (0, 26, 0, 43, 0, 36), "LPM1 덮개": (27, 52, 0, 6, 0, 61), "LPM2 덮개": (53, 78, 0, 6, 0, 61), "LPM3 덮개": (79, 104, 0, 6, 0, 61),
    "앞 기둥1": (50, 55, 0, 6, 0, 85), "앞 기둥2": (76, 81, 0, 6, 0, 85), "뒤 기둥1": (37, 40, 40, 43, 0, 85), "뒤 기둥2": (63, 68, 40, 43, 0, 85), "뒤 기둥3": (90, 94, 40, 43, 0, 85),
    "로봇 주행축·빔": (28, 104, 18, 28, 0, 4), "로봇 몸통": (65, 78, 16, 30, 4, 33), "로봇 1팔": (68, 89, 15, 25, 33, 37), "로봇 2팔": (69, 88, 11, 20, 37, 40),
}
PLANS = {"추천안": dict(U=0.42, sigma=(0.358, 0.111)), "기준안": dict(U=0.30, sigma=(0.224, 0.222))}

def grid(sigma):
    """sim.build_grid 결과에서 형상만 단순 상자로 바꿈. 출구 저항은 같은 식(타공 면적 / 열린 칸 면적)으로 다시 계산."""
    import torch
    g = sim.build_grid(0, 0, 0, "cpu", sigma=sigma)
    s = np.zeros((NX, NY, NZ), bool)
    s[0] = s[-1] = True; s[:, :3] = True; s[:, -1] = True
    for x0, x1, y0, y1, z0, z1 in BOX.values(): s[x0:x1, y0:y1, z0:z1] = True
    ffu = g["ffu"].numpy() & ~s[:, :, -2]
    xc, yc = sim.X0 + (np.arange(NX) + .5) * .02, sim.Y0 + (np.arange(NY) + .5) * .02
    op = np.zeros((NX, NY), bool); W = sim.plate_windows()
    for x0, y0, x1, y1 in W: op[np.ix_((xc > x0) & (xc < x1), (yc > y0) & (yc < y1))] = True
    op &= ~s[:, :, 1]
    front = np.broadcast_to(yc[None] < sim.Y_MID, op.shape); K = np.zeros((NX, NY)); Kv = []
    for m, fr, sg in ((op & front, True, sigma[0]), (op & ~front, False, sigma[1])):
        a = sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in W if (y0 < sim.Y_MID) == fr) * sg
        Kv.append(float(sim.plate_K(a / (m.sum() * 4e-4)))); K[m] = Kv[-1]
    s[:, :, 0] = ~op; s[:, :, -1] = ~ffu
    g.update(solid=torch.tensor(s), ffu=torch.tensor(ffu), open_floor=torch.tensor(op), K=torch.tensor(K, dtype=torch.float32))
    return g, Kv

def rects(m):
    """True 칸들을 직사각형 [i0,i1,j0,j1) 목록으로"""
    m = m.copy(); out = []
    while m.any():
        i, j = np.argwhere(m)[0]; j1 = j
        while j1 < m.shape[1] and m[i, j1]: j1 += 1
        i1 = i
        while i1 < m.shape[0] and m[i1, j:j1].all(): i1 += 1
        m[i:i1, j:j1] = False; out.append((int(i), int(i1), int(j), int(j1)))
    return out

def step(path, g):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
    from OCP.gp import gp_Pnt
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE
    P = lambda i, j, k: gp_Pnt(-520 + 20 * i, -60 + 20 * j, 100 + 20 * k)
    mk = lambda a: BRepPrimAPI_MakeBox(P(a[0], a[2], a[4]), P(a[1], a[3], a[5])).Shape()
    air = mk((1, NX - 1, 3, NY - 1, 1, NZ - 1))
    for r in rects(g["open_floor"].numpy()): air = BRepAlgoAPI_Fuse(air, mk((*r, 0, 1))).Shape()
    for r in rects(g["ffu"].numpy()): air = BRepAlgoAPI_Fuse(air, mk((*r, NZ - 1, NZ))).Shape()
    for b in BOX.values(): air = BRepAlgoAPI_Cut(air, mk(b)).Shape()
    u = ShapeUpgrade_UnifySameDomain(air, True, True, True); u.Build(); air = u.Shape()
    p = GProp_GProps(); BRepGProp.VolumeProperties_s(air, p)
    def cnt(t):
        e = TopExp_Explorer(air, t); n = 0
        while e.More(): n += 1; e.Next()
        return n
    w = STEPControl_Writer(); w.Transfer(air, STEPControl_AsIs); w.Write(path)
    return p.Mass() / 1e9, cnt(TopAbs_SOLID), cnt(TopAbs_FACE)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); info = {}
    for name, c in PLANS.items():
        g, K = grid(c["sigma"]); s = g["solid"].numpy(); nf = int(g["ffu"].sum()); op = g["open_floor"].numpy()
        info[name] = dict(U=c["U"], K_앞=round(K[0], 3), K_뒤=round(K[1], 3), 입구_m2=nf * 4e-4, 출구_앞_m2=float(op[:, :23].sum() * 4e-4), 출구_뒤_m2=float(op[:, 23:].sum() * 4e-4), 유량_m3s=round(nf * 4e-4 * c["U"], 4))
        if "--gpu" in sys.argv:
            d = sim.dev(); gd = {k: (v.to(d) if hasattr(v, "to") else v) for k, v in g.items()}
            u, _, st = sim.run_flow(gd); np.savez_compressed(os.path.join(OUT, f"gpu_{name}.npz"), u=(u.cpu().numpy() * c["U"] / 0.04).astype("f4"), solid=s, op=op); info[name]["GPU"] = st
    air = (~s).sum() * 8e-6
    if "--gpu" not in sys.argv:
        v, ns, fc = step(os.path.join(OUT, "efem_air.stp"), g); print("STEP 부피 %.5f 격자 %.5f m3, 솔리드 %d 면 %d" % (v, air, ns, fc)); assert abs(v - air) < 1e-4 and ns == 1
    print(json.dumps(info, ensure_ascii=False, indent=1)); json.dump(info, open(os.path.join(OUT, "조건.json" if "--gpu" not in sys.argv else "gpu.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
