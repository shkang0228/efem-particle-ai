# -*- coding: utf-8 -*-
"""가상 EFEM 1,000대 전개도(위에서 본 모습, 빨리 빠지는 순) → docs/mosaic_1000.png   python src/mosaic_1000.py"""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); plt.rcParams.update({"font.family": "Malgun Gothic", "font.size": 20})
cm = LinearSegmentedColormap.from_list("s", ["#e3f3f1", "#5bb5aa", "#0b5f56"]); N, PX, PY = 32, 3.35, 1.55
q = [json.loads(l) for l in open(os.path.join(R, "results", "dataset_1000.jsonl"), encoding="utf-8")]
ok = lambda r: abs(r["flow"]["mass_err_pct"]) <= 5 and r["flow"]["resid"] <= .05          # ai_generic.load_rows 와 같은 기준
q.sort(key=lambda r: (not ok(r), r["particles"]["mean_res_s"])); n = sum(map(ok, q)); assert (len(q), n) == (1000, 847)
body, port, bot, fc, ec = [], [], [], [], []
for i, r in enumerate(q):
    c = r["inputs"]; W = c["n_lp"] * .526 + 2 * c["margin"]; tw = .5 * c["tower"]; x = i % N * PX + (PX - W + tw) / 2; y = -(i // N) * PY
    body.append(Rectangle((x - tw, y), W + tw, c["D"])); fc.append(cm((r["particles"]["mean_res_s"] - 2) / 8) if ok(r) else "#e6e8eb"); ec.append("#14305a" if ok(r) else "#a9b4c0")
    port += [Rectangle((x + c["margin"] + .526 * k + .06, y - .3), .41, .25) for k in range(c["n_lp"])]
    bot.append(Rectangle((x + W / 2 + c["xr"] * (W / 2 - .25) - .12, y + c["yr"] * c["D"] - .12), .24, .24))
fig, a = plt.subplots(figsize=(22, 11)); fig.subplots_adjust(.002, .085, .998, .998)
a.add_collection(PatchCollection(body, facecolor=fc, edgecolor=ec, lw=.9)); a.add_collection(PatchCollection(port, facecolor="#b9c4d2", lw=0)); a.add_collection(PatchCollection(bot, facecolor="#14305a", lw=0))
a.set_xlim(0, N * PX); a.set_ylim(-(len(q) - 1) // N * PY - .1, 1.1); a.set_aspect("equal"); a.axis("off")
cb = fig.colorbar(plt.cm.ScalarMappable(plt.Normalize(2, 10), cm), cax=fig.add_axes((.22, .052, .3, .02)), orientation="horizontal"); cb.ax.tick_params(labelsize=19)
fig.text(.21, .062, "평균 배출시간 [초]", ha="right", va="center"); fig.text(.57, .062, "■", color="#cfd4da", va="center", fontsize=26); fig.text(.59, .062, "검사에서 뺀 153대", va="center")
fig.savefig(os.path.join(R, "docs", "mosaic_1000.png"), dpi=130)
