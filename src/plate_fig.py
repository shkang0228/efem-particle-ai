# -*- coding: utf-8 -*-
"""바닥판 구조 검증 그림 → docs/plate_nfx.png"""
import json, os, re
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from plate_fem import D
plt.rcParams.update({"font.family": "Malgun Gothic", "axes.unicode_minus": False, "font.size": 12})
INK, SUB, B1, B2 = "#1f2933", "#5f6b76", "#1f5fa8", "#9dbfe3"
C = json.load(open(os.path.join(D, "NFX_파이썬_비교.json"), encoding="utf-8"))
log = lambda c: open(os.path.join(D, f"PLT_{c}_{c}.log"), encoding="utf-8", errors="ignore").read()
w = lambda c: abs(float(re.search(r"TRANSLATION\s*:\s*(\S+?)\(", log(c))[1]))
fig, (a, b) = plt.subplots(1, 2, figsize=(16, 6.6), width_ratios=(1.25, 1)); fig.subplots_adjust(left=.05, right=.97, top=.78, bottom=.13, wspace=.42)
z = np.load(os.path.join(D, "fem_k_hole.npz")); cm = LinearSegmentedColormap.from_list("s", ["#eef4fb", "#6fa3d8", "#12365f"])
h = a.tripcolor(z["G"][:, 0], z["G"][:, 1], z["T"], facecolors=z["vm"], cmap=cm, vmin=0, vmax=205); a.set_aspect("equal"); a.set_xlabel("x [mm]"); a.set_ylabel("y [mm]"); a.spines[["top", "right"]].set_visible(False)
cb = fig.colorbar(h, ax=a, orientation="horizontal", pad=.17, fraction=.05); cb.set_label("응력 [MPa]  (오른쪽 끝 205 = SUS304 항복, 재질은 가정)")
a.set_title("앞 바닥판 가운데를 디뎠을 때 응력 (구멍 537개, 리브 없음, 파이썬 해석)", loc="left", fontsize=13, color=INK, pad=12)
L = [("a_solid", "앞판, 구멍 없음"), ("k_hole", "앞판, AI 추천 구멍"), ("k_bhole", "뒤판, AI 추천 구멍"), ("k_riboff", "앞판 + 보강 리브\n(리브 옆을 디딤)")]
for k, (c, n) in enumerate(L):
    y = len(L) - k; b.barh(y + .17, w(c), .3, color=B1, label="midas NFX" if k == 0 else None); b.text(w(c) + .05, y + .17, f"{w(c):.2f}", va="center", color=INK)
    if c in C: v = C[c]["처짐_파이썬"]; b.barh(y - .17, v, .3, color=B2, label="파이썬 (독립 해석기)" if k == 0 else None); b.text(v + .05, y - .17, f"{v:.2f}", va="center", color=SUB)
b.set_yticks([4, 3, 2, 1], [n for _, n in L]); b.set_xlim(0, 4.2); b.set_xlabel("최대 처짐 [mm]"); b.spines[["top", "right"]].set_visible(False); b.tick_params(length=0); b.legend(frameon=False, loc="lower right")
b.set_title("최대 처짐 비교", loc="left", fontsize=13, color=INK, pad=12)
fig.text(.05, .93, "AI 추천 바닥판, 밟아도 되나? NFX로 확인", fontsize=19, weight="bold", color=INK)
fig.text(.05, .875, "조건(가정): 3 mm SUS304, 한 발 1,000 N (250×100 mm), 판 둘레가 틀에 얹힘", fontsize=12, color=SUB)
p = os.path.join(D, "..", "..", "docs", "plate_nfx.png"); fig.savefig(p, dpi=130); print(os.path.abspath(p))
