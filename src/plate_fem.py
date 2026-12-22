# -*- coding: utf-8 -*-
"""NFX와 같은 .mec 파일을 푸는 독립 파이썬 판 해석기 (DKT 삼각형 판 요소, Batoz 1980). 리브 없는 판만.
python src/plate_fem.py  → NFX 로그의 최대값과 비교 + 응력 분포 저장(nfx_check/plate/fem_<경우>.npz)"""
import json, os, re, sys, time
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import spsolve
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "nfx_check", "plate"))

def read(path):
    G, T, S, P = [], [], [], []
    for l in open(path, encoding="utf-8"):
        f = [x.strip() for x in l.split(",")]
        if f[0] == "GRID": G.append([float(f[3]), float(f[4])])
        elif f[0] == "CTRIA3": T.append([int(x) - 1 for x in f[3:6]])
        elif f[0] == "SPC1": S.append((f[2], int(f[3]) - 1))
        elif f[0] == "FORCE": P.append((int(f[2]) - 1, float(f[7])))
        elif f[0] == "MAT1": E, nu = float(f[2]), float(f[4])
        elif f[0] == "PSHELL": t = float(f[3])
        elif f[0] == "CQUAD4": raise ValueError("리브 있는 판은 못 풂")
    return np.array(G), np.array(T), S, P, E, nu, t

def Bmat(x, y, xi, et):                                          # 요소마다 3x9, 자유도 (w, θx=w,y, θy=-w,x)
    x23, x31, x12 = x[:, 1] - x[:, 2], x[:, 2] - x[:, 0], x[:, 0] - x[:, 1]; y23, y31, y12 = y[:, 1] - y[:, 2], y[:, 2] - y[:, 0], y[:, 0] - y[:, 1]
    A2 = x31 * y12 - x12 * y31; P, q, r, t = {}, {}, {}, {}
    for k, a, b in ((4, x23, y23), (5, x31, y31), (6, x12, y12)):
        L = a * a + b * b; P[k] = -6 * a / L; t[k] = -6 * b / L; q[k] = 3 * a * b / L; r[k] = 3 * b * b / L
    o = np.zeros_like(A2); u, v = 1 - 2 * xi, 1 - 2 * et
    Hxx = [P[6] * u + (P[5] - P[6]) * et, q[6] * u - (q[5] + q[6]) * et, o - 4 + 6 * (xi + et) + r[6] * u - et * (r[5] + r[6]),
           -P[6] * u + et * (P[4] + P[6]), q[6] * u - et * (q[6] - q[4]), o - 2 + 6 * xi + r[6] * u + et * (r[4] - r[6]), -et * (P[5] + P[4]), et * (q[4] - q[5]), -et * (r[5] - r[4])]
    Hyx = [t[6] * u + et * (t[5] - t[6]), 1 + r[6] * u - et * (r[5] + r[6]), -q[6] * u + et * (q[5] + q[6]),
           -t[6] * u + et * (t[4] + t[6]), -1 + r[6] * u + et * (r[4] - r[6]), -q[6] * u - et * (q[4] - q[6]), -et * (t[4] + t[5]), et * (r[4] - r[5]), -et * (q[4] - q[5])]
    Hxe = [-P[5] * v - xi * (P[6] - P[5]), q[5] * v - xi * (q[5] + q[6]), o - 4 + 6 * (xi + et) + r[5] * v - xi * (r[5] + r[6]),
           xi * (P[4] + P[6]), xi * (q[4] - q[6]), -xi * (r[6] - r[4]), P[5] * v - xi * (P[4] + P[5]), q[5] * v + xi * (q[4] - q[5]), o - 2 + 6 * et + r[5] * v + xi * (r[4] - r[5])]
    Hye = [-t[5] * v - xi * (t[6] - t[5]), 1 + r[5] * v - xi * (r[5] + r[6]), -q[5] * v + xi * (q[5] + q[6]),
           xi * (t[4] + t[6]), xi * (r[4] - r[6]), -xi * (q[4] - q[6]), t[5] * v - xi * (t[4] + t[5]), -1 + r[5] * v + xi * (r[4] - r[5]), -q[5] * v - xi * (q[4] - q[5])]
    Hxx, Hyx, Hxe, Hye = (np.stack([h + o for h in H], 1) for H in (Hxx, Hyx, Hxe, Hye)); c = lambda a: a[:, None]
    return np.stack([c(y31) * Hxx + c(y12) * Hxe, -c(x31) * Hyx - c(x12) * Hye, -c(x31) * Hxx - c(x12) * Hxe + c(y31) * Hyx + c(y12) * Hye], 1) / A2[:, None, None], A2

def solve(path):
    G, T, S, P, E, nu, t = read(path); s = (G[T[:, 1]] - G[T[:, 0]]); q = G[T[:, 2]] - G[T[:, 0]]; T = np.where((s[:, 0] * q[:, 1] - s[:, 1] * q[:, 0] < 0)[:, None], T[:, ::-1], T)
    x, y = G[T, 0], G[T, 1]; C = E * t ** 3 / 12 / (1 - nu ** 2) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]]); K = 0
    for a, b in ((.5, 0), (.5, .5), (0, .5)): B, A2 = Bmat(x, y, a, b); K = K + np.einsum("eki,kl,elj,e->eij", B, C, B, A2 / 6)
    n = 3 * len(G); dof = (3 * T[:, :, None] + np.arange(3)).reshape(len(T), 9); K = sp.csc_matrix((K.ravel(), (np.repeat(dof, 9, 1).ravel(), np.tile(dof, 9).ravel())), (n, n))
    f = np.zeros(n); [f.__setitem__(3 * i, f[3 * i] + v) for i, v in P]
    fix = {3 * i for d, i in S if "3" in d} | {3 * i + k for d, i in S for k in (1, 2) if str(k + 3) in d}
    free = np.setdiff1d(np.arange(n), sorted(fix)); u = np.zeros(n); u[free] = spsolve(K[free][:, free], f[free])
    m = np.einsum("kl,elj,ej->ek", C, Bmat(x, y, 1 / 3, 1 / 3)[0], u[dof]) * 6 / t ** 2
    vm = np.sqrt(m[:, 0] ** 2 - m[:, 0] * m[:, 1] + m[:, 1] ** 2 + 3 * m[:, 2] ** 2)
    return G, T, u.reshape(-1, 3), vm, abs((K @ u - f)[[i for i in fix if i % 3 == 0]].sum())

if __name__ == "__main__":
    ref = json.load(open(os.path.join(D, "기준값.json"), encoding="utf-8")); out = {}
    for c in ("a_solid", "a_hole", "b_hole", "a_bolt", "k_hole", "k_bhole", "k_bfine"):
        t0 = time.time(); G, T, u, vm, R = solve(os.path.join(D, f"PLT_{c}.mec")); log = open(os.path.join(D, f"PLT_{c}_{c}.log"), encoding="utf-8", errors="ignore").read()
        w = float(re.search(r"TRANSLATION\s*:\s*(\S+?)\(", log)[1]); rot = float(re.search(r"ROTATION\s*:\s*(\S+?)\(", log)[1]); s, e = re.search(r"(\S+)\(2D:(\d+)\)", log).groups()
        assert abs(R - 1000) < 1, R                              # 받침 반력 합 = 발 하중
        fc = np.array(ref[c]["발중심"]); ctr = G[T].mean(1); mid = (np.abs(ctr - fc) <= (145, 70)).all(1)     # 발 밑과 둘레 20 mm = 구멍 구역, 받침 모서리 특이점 제외
        out[c] = dict(처짐_NFX=abs(w), 처짐_파이썬=float(-u[:, 0].min()), 차이_퍼센트=float((-u[:, 0].min() / abs(w) - 1) * 100), 회전_NFX=abs(rot), 회전_파이썬=float(np.abs(u[:, 1:]).max()),
                      최대응력_NFX=float(s), 그요소_파이썬=float(vm[int(e) - 1]), 최대응력_파이썬=float(vm.max()), 발밑_최대응력_파이썬=float(vm[mid].max()), 발밑_99퍼센트=float(np.percentile(vm[mid], 99)))
        np.savez_compressed(os.path.join(D, f"fem_{c}.npz"), G=G, T=T, w=u[:, 0], vm=vm); print(c, {k: round(v, 4) for k, v in out[c].items()}, f"{time.time() - t0:.1f}s")
    json.dump(out, open(os.path.join(D, "NFX_파이썬_비교.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
