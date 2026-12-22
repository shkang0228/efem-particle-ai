# -*- coding: utf-8 -*-
"""AI 추천 바닥판 → midas NFX 구조해석 입력(.mec).  python src/plate_nfx.py  → nfx_check/plate/PLT_<경우>.mec + 기준값.json
구멍을 실제 모양으로 뚫은 3 mm 셸. 가정: 재질 SUS304(E 193 GPa, 항복 205 MPa), 한 발 하중 1000 N을 250x100 mm에 고르게, 판 둘레가 틀에 얹힘(edge) 또는 볼트 자리만 고정(bolt)."""
import json, os, sys
import numpy as np
from matplotlib.path import Path
from scipy.spatial import Delaunay
import floor_plate as fp
sys.stdout.reconfigure(encoding="utf-8")
OUT = os.path.join(fp.HERE, "nfx_check", "plate"); E, NU, T, F = 193000., .29, 3., 1000.
#      경우: 판, 구멍, 리브, 받침, 발 위치 y 이동(경간 비율)
CASES = dict(a_hole=("B2a", 1, 0, "edge", 0), a_solid=("B2a", 0, 0, "edge", 0), a_rib=("B2a", 1, 1, "edge", 0), a_riboff=("B2a", 1, 1, "edge", .25),
             b_hole=("B3b", 1, 0, "edge", 0), a_bolt=("B2a", 1, 0, "bolt", 0),
             # 1,000건 AI 안 (앞 13.5 / 뒤 30 mm)
             k_hole=("B2a", 1, 0, "edge", 0), k_rib=("B2a", 1, 1, "edge", 0), k_riboff=("B2a", 1, 1, "edge", .25), k_bhole=("B3b", 1, 0, "edge", 0), k_bfine=("B3b", 1, 0, "edge", 0))
PIT = lambda c: (13.5, 30.) if c[0] == "k" else (15.5, 28.5)      # 앞, 뒤 구멍 간격

def mesh(o, holes, d, line=None, h=4., g1=1.6):
    """o 외곽선, holes 구멍 중심, line=(x0,x1,y) 리브 선. 구멍 둘레 16점 + 바깥 고리 16점 + 바탕 육각 점."""
    e = [a + (b - a) * np.linspace(0, 1, max(int(np.ceil(np.linalg.norm(b - a) / h)), 1), endpoint=False)[:, None] for a, b in zip(o, np.roll(o, -1, 0))]
    edge = np.vstack(e); th = np.arange(16) * np.pi / 8; P = [edge]; r = d / 2
    if line: L = np.linspace(line[0], line[1], int((line[1] - line[0]) / h) + 1); P.append(np.c_[L, np.full(len(L), line[2])])
    if len(holes):
        P += [(holes[:, None] + R * np.c_[np.cos(th + s), np.sin(th + s)]).reshape(-1, 2) for R, s in ((r, 0), (r + g1, np.pi / 16))]
    fixed = np.vstack(P); lo, hi = o.min(0), o.max(0); g = np.array([(x + (k % 2) * h / 2, y) for k, y in enumerate(np.arange(lo[1], hi[1], h * .866)) for x in np.arange(lo[0], hi[0], h)])
    from scipy.spatial import cKDTree
    path = Path(o); g = g[path.contains_points(g)]; g = g[cKDTree(fixed).query(g)[0] > .6 * h]
    if len(holes): g = g[cKDTree(holes).query(g)[0] > r + g1]
    p = np.vstack([fixed, g]); t = Delaunay(p).simplices; c = p[t].mean(1); ok = path.contains_points(c)
    if len(holes): ok &= cKDTree(holes).query(c)[0] > r * .99
    a, b, q = (p[t[:, k]] for k in range(3)); ar = .5 * ((b - a)[:, 0] * (q - a)[:, 1] - (b - a)[:, 1] * (q - a)[:, 0]); ok &= np.abs(ar) > 1e-3
    t = t[ok]; use = np.unique(t); m = -np.ones(len(p), int); m[use] = np.arange(len(use)); area = np.abs(ar[ok]).sum()
    return p[use], m[t], area

fr = lambda v: (lambda s: s if ("." in s or "e" in s) else s + ".")(f"{float(v):.8g}")
card = lambda n, *f: ", ".join([n.ljust(7)] + [str(x) for x in f])

def write(case):
    pl, hole, rib, sup, yo = CASES[case]; q = next(x for x in fp.PLATES if x["name"] == pl)
    r = next(x for x in fp.design(d=10, p=PIT(case)[0], rear=(10, PIT(case)[1]), rib=(6, 40) if rib else None)["plates"] if x["name"] == pl)
    o = np.array(q["outline"]); H = np.vstack([w["centers"] for w in r["wins"]]) if hole else np.empty((0, 2)); rb = r["rib"]
    p, t, area = mesh(o, H, 10., (rb["x0"], rb["x1"], rb["y"]) if rb else None, h=2. if case.endswith("fine") else 4., g1=1.2 if case[0] == "k" else 1.6)
    a0 = .5 * abs(np.dot(o[:, 0], np.roll(o[:, 1], -1)) - np.dot(o[:, 1], np.roll(o[:, 0], -1)))
    want = a0 - len(H) * 16 / 2 * 25 * np.sin(np.pi / 8); assert abs(area / want - 1) < .003, (case, area, want)   # 구멍(16각형) 뺀 넓이와 맞아야 메시가 온전
    N = [(x, y, 0.) for x, y in p]; L = [card("MAT1", 1, fr(E), "", fr(NU)), card("PSHELL", 1, 1, fr(T), 1, "", 1)]; el = []
    for k, v in enumerate(t): el.append(card("CTRIA3", k + 1, 1, *(v + 1)))
    if rb:                                                       # 리브 = 판에 용접된 세로 셸 (이음 편심 1.5 mm 무시)
        L.append(card("PSHELL", 2, 1, fr(rb["t"]), 1, "", 1)); top = np.where(np.abs(p[:, 1] - rb["y"]) < 1e-6)[0]
        top = top[(p[top, 0] > rb["x0"] - 1e-6) & (p[top, 0] < rb["x1"] + 1e-6)]; top = top[np.argsort(p[top, 0])]; row = list(top)
        for z in np.arange(8, rb["h"] + .1, 8):
            new = list(range(len(N), len(N) + len(top))); N += [(p[i, 0], rb["y"], -z) for i in top]
            for i in range(len(top) - 1): el.append(card("CQUAD4", len(el) + 1, 2, row[i] + 1, row[i + 1] + 1, new[i + 1] + 1, new[i] + 1))
            row = new
    L += [card("GRID", i + 1, "", *map(fr, n)) for i, n in enumerate(N)] + el
    B = np.array(q["bolts"]); near = np.where(np.linalg.norm(p[:, None] - B, axis=2).min(1) < 6.5)[0]
    if sup == "edge":
        dist = np.min([np.linalg.norm(p - (a + np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None] * (b - a)), axis=1) for a, b in zip(o, np.roll(o, -1, 0))], axis=0)
        ring = np.setdiff1d(np.where(dist < 1e-6)[0], near); spc = [(123, near), (3, ring)]
    else: spc = [(123456, near)]
    for dof, S in spc: L += [card("SPC1", 1, dof, i + 1) for i in S]
    w = np.array(q["windows"][0]); c = np.array([(w[0] + w[2]) / 2, (o[:, 1].min() + o[:, 1].max()) / 2 + yo * np.ptp(o[:, 1])])
    m = (np.abs(p - c) <= (125, 50)).all(1); tri = np.zeros(len(p)); a, b, d = (p[t[:, k]] for k in range(3)); s = np.abs((b - a)[:, 0] * (d - a)[:, 1] - (b - a)[:, 1] * (d - a)[:, 0]) / 6
    for k in range(3): np.add.at(tri, t[:, k], s)
    f = np.where(m, tri, 0); f *= F / f.sum(); L += [card("FORCE", 1, i + 1, "", "1.", "0.", "0.", fr(-f[i])) for i in np.where(f > 0)[0]]
    hd = ["$$ midas NFX(Designer) Data File - EFEM floor plate", "SOL 101", "TITLE = FLOOR PLATE", "", "SUBCASE 1", "  LABEL = STEP 1000N", "  LOAD = 1", "  SPC = 1", "  DISPLACEMENT(PRINT, PLOT) = ALL",
          "  SPCFORCES(PRINT, PLOT) = ALL", "  STRESS(PLOT, CORNER) = ALL", "", "BEGIN BULK", "PARAM, UNITS, MM-N-J-SEC", "PARAM, WTMASS, 0.001", "PARAM, AUTOSPC, ON", "PARAM, INENCODING, UTF-8", "PARAM, OUTENCODING, UTF-8"]
    open(os.path.join(OUT, f"PLT_{case}.mec"), "w", encoding="utf-8").write("\n".join(hd + L + ["ENDDATA"]) + "\n")
    return dict(판=pl, 구멍=len(H), 리브=bool(rib), 받침=sup, 절점=len(N), 요소=len(el), 하중_N=float(f.sum()), 발중심=c.tolist(), 고정절점=int(sum(len(S) for _, S in spc)))

def navier(a, b, u=250., v=100., n=79):
    """막힌 직사각형 단순지지판, 가운데 u x v 등분포 F의 최대 처짐 [mm] (Timoshenko)"""
    D = E * T ** 3 / 12 / (1 - NU ** 2); k = np.arange(1, n + 1, 2); M, K = np.meshgrid(k, k); s = lambda m, L, c: np.sin(m * np.pi / 2) * np.sin(m * np.pi * c / 2 / L)
    q = 16 * F / (np.pi ** 2 * M * K * u * v) * s(M, a, u) * s(K, b, v); return float((q / (np.pi ** 4 * D * (M ** 2 / a ** 2 + K ** 2 / b ** 2) ** 2) * np.sin(M * np.pi / 2) * np.sin(K * np.pi / 2)).sum())

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); R = {c: write(c) for c in CASES if not (len(sys.argv) > 1 and c[0] != sys.argv[1])}
    for a, b, tag in ((488, 251, "작게"), (524, 253, "크게")): R["이론_막힌판_" + tag] = navier(a, b)
    assert abs(navier(1e3, 1e3, 1e3, 1e3) / (.00406 * F / 1e6 * 1e12 / (E * 27 / 12 / (1 - NU ** 2))) - 1) < .002    # 교과서 값: 정사각 등분포 0.00406 qa^4/D
    j = os.path.join(OUT, "기준값.json"); R = {**(json.load(open(j, encoding="utf-8")) if os.path.exists(j) else {}), **R}
    json.dump(R, open(os.path.join(OUT, "기준값.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, v in R.items(): print(k, v)
