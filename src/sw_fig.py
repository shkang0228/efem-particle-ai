# -*- coding: utf-8 -*-
"""GPU vs SOLIDWORKS Flow 비교 그림 → docs/sw_compare.png   python src/sw_fig.py rec_L6"""
import os, sys
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from sw_compare import R, stat
plt.rcParams.update({"font.family": "Malgun Gothic", "axes.unicode_minus": False, "font.size": 12})
INK, SUB = "#1f2933", "#5f6b76"; tag = sys.argv[1]; s = stat(tag); n = {"rec": "추천안", "base": "기준안"}[tag.split("_")[0]]
d = np.load(os.path.join(R, "nfx_check", f"gpu_{n}.npz")); A, B = d["u"], np.load(os.path.join(R, "sw_check", f"sw_{tag}.npz"))["u"]; so = d["solid"]
i = 40; ext = (-60, 800, 100, 1800)                               # x = 0.29 m, 로봇·구멍 창을 지나는 세로 단면
cm = LinearSegmentedColormap.from_list("s", ["#eef4fb", "#6fa3d8", "#12365f"]); cm.set_bad("#c9ced4")
fig, ax = plt.subplots(1, 3, figsize=(16, 8), width_ratios=(1, 1, 1.5)); fig.subplots_adjust(left=.05, right=.97, top=.8, bottom=.1, wspace=.45)
Y, Z = np.meshgrid(-60 + (np.arange(43) + .5) * 20, 100 + (np.arange(85) + .5) * 20, indexing="ij")
for a, u, t in ((ax[0], A, "GPU 계산 (우리 코드)"), (ax[1], B, "SOLIDWORKS Flow")):
    v = np.sqrt((u[:, i] ** 2).sum(0)); v = np.where(so[i], np.nan, v)
    h = a.imshow(v.T, origin="lower", extent=ext, cmap=cm, vmin=0, vmax=2 * s["U"], aspect="equal"); k = (slice(1, None, 3), slice(2, None, 4)); m = ~so[i][k]
    a.quiver(Y[k][m], Z[k][m], u[1, i][k][m], u[2, i][k][m], color="#e8730c", scale=9, width=.006); a.set_title(t, loc="left", fontsize=13, color=INK); a.set_xlabel("앞 ← y [mm] → 뒤")
ax[0].set_ylabel("높이 z [mm]"); fig.colorbar(h, ax=list(ax[:2]), fraction=.03, pad=.02, label="속력 [m/s]")
m = ~so; m[:, :, [0, -1]] = False; x, y = -A[2][m], -B[2][m]; a = ax[2]
a.hexbin(x, y, gridsize=70, bins="log", cmap=cm, mincnt=1, extent=(-.4, 1.4, -.4, 1.4)); a.plot([-.4, 1.4], [-.4, 1.4], color="#e8730c", lw=2); a.text(1.36, -.33, "주황 선 = 두 값이 완전히 같음", color=INK, ha="right")
a.set_xlim(-.4, 1.4); a.set_ylim(-.4, 1.4); a.set_aspect("equal"); a.set_xlabel("GPU 하강 속도 [m/s]"); a.set_ylabel("SOLIDWORKS 하강 속도 [m/s]"); a.set_title(f"같은 자리 {s['칸']:,}칸 비교 (진할수록 칸이 많음)", loc="left", fontsize=13, color=INK); a.spines[["top", "right"]].set_visible(False)
fig.text(.05, .93, f"다른 프로그램으로 풀어도 큰 흐름은 거의 같다 ({n})", fontsize=19, weight="bold", color=INK)
fig.text(.05, .885, f"평균 속력 차이 {s['평균차_퍼센트']:+.1f}% · 하강 속도 상관 {s['상관_세로속도']:.2f} · 흐름 방향 차이 {s['방향차_중앙값_도']:.0f}° (중앙값) · 칸별 속도 차이 RMS = FFU 풍속의 {s['벡터RMS차_퍼센트U']:.0f}%", fontsize=12.5, color=SUB)
p = os.path.join(R, "docs", "sw_compare.png"); fig.savefig(p, dpi=120); print(p)
