# -*- coding: utf-8 -*-
"""두 번째 PPT 그림: 가상 EFEM 모음, 예측 대 계산 → docs/any_mosaic.png, docs/any_scatter.png"""
import os, pickle
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from sklearn.gaussian_process import GaussianProcessRegressor as GP
from sklearn.model_selection import KFold
import any_efem as A
plt.rcParams.update({"font.family": "Malgun Gothic", "axes.unicode_minus": False, "font.size": 13}); D = os.path.join(A.RES, "..", "docs"); cm = LinearSegmentedColormap.from_list("s", ["#e3f3f1", "#5bb5aa", "#0b5f56"])
q, _ = A.g.load_rows(); y = np.array([r["particles"]["mean_res_s"] for r in q])
fig, ax = plt.subplots(6, 10, figsize=(16, 8.2)); fig.subplots_adjust(.01, .13, .99, .99, .06, .06)
for a, i in zip(ax.flat, np.linspace(0, len(q) - 1, 60).astype(int)):
    c = q[i]["inputs"]; W = c["n_lp"] * .526 + 2 * c["margin"]; tw = .5 * c["tower"]; a.add_patch(Rectangle((-tw, 0), W + tw, c["D"], fc=cm((y[i] - 2) / 8), ec="#14305a", lw=1.2))
    if tw: a.plot([0, 0], [0, c["D"]], color="#14305a", lw=1)
    for k in range(c["n_lp"]): a.add_patch(Rectangle((c["margin"] + .526 * k + .06, -.3), .41, .27, fc="#dfe5ef", ec="#5f6b76", lw=.8))
    xc = W / 2 + c["xr"] * (W / 2 - .25); a.add_patch(Rectangle((xc - .14, c["yr"] * c["D"] - .14), .28, .28, fc="#14305a")); a.set_xlim(-.6, 2.7); a.set_ylim(-.35, 1.05); a.set_aspect("equal"); a.axis("off")
cb = fig.colorbar(plt.cm.ScalarMappable(plt.Normalize(2, 10), cm), cax=fig.add_axes((.3, .085, .4, .018)), orientation="horizontal"); cb.set_label("평균 배출시간 [초]"); fig.savefig(os.path.join(D, "any_mosaic.png"), dpi=110)
X = (np.array([[r["inputs"][k] for k in A.KEYS] for r in q]) - A.LO) / (A.HI - A.LO); M = pickle.load(open(A.PKL, "rb")); P = np.zeros(len(y))
for a, b in KFold(5, shuffle=True, random_state=0).split(X): P[b] = GP(M["sec"].kernel_, optimizer=None, normalize_y=True).fit(X[a], y[a]).predict(X[b])
fig, a = plt.subplots(figsize=(7, 6.6)); a.scatter(y, P, s=16, color="#0e8a7d", alpha=.45, lw=0); a.plot([1, 13.5], [1, 13.5], color="#14305a", lw=1.8); a.text(13.2, 1.5, "선 위 = 완전히 맞힘", ha="right", color="#14305a"); a.set_xlim(1, 13.5); a.set_ylim(1, 13.5)
a.set_xlabel("GPU 계산 배출시간 [초]"); a.set_ylabel("AI 예측 [초]"); a.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig(os.path.join(D, "any_scatter.png"), dpi=130); print("R2", 1 - ((y - P) ** 2).sum() / ((y - y.mean()) ** 2).sum(), len(y))
