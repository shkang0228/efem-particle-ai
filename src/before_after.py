# -*- coding: utf-8 -*-
"""개선 전(기준안) vs 개선 후(AI 추천안): 같은 6조건에서 40초 뒤 안 빠진 먼지 개수 -> docs/before_after.png
근거: results/ai_report.json '재확인' (GPU 재계산, 1건당 먼지 120,000개)"""
import json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Malgun Gothic"; plt.rcParams["axes.unicode_minus"] = False
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); N = 120000   # HERE = 저장소 맨 위 (코드는 src/)
R = json.load(open(os.path.join(HERE, "results", "ai_report.json"), encoding="utf-8"))["재확인"]
b = [round(x["시뮬"]["안빠진먼지"] * N / 100) for x in R["기준안"]]
a = [round(x["시뮬"]["안빠진먼지"] * N / 100) for x in R["추천안"]]
assert all(p["xr"] == q["xr"] for p, q in zip(R["기준안"], R["추천안"]))   # 같은 조건끼리 비교
lab = [f"조건 {i + 1}\n{x['d_um']:.2g} µm" for i, x in enumerate(R["기준안"])]
fig, ax = plt.subplots(figsize=(10, 5.2), dpi=160)
x = np.arange(6); w = 0.38
ax.bar(x - w / 2 - 0.01, b, w, color="#8A94A6", label="개선 전 (0.30 m/s, 앞·뒤 20 mm)")
ax.bar(x + w / 2 + 0.01, a, w, color="#13897A", label="개선 후 AI 추천 (0.42 m/s, 앞 15.5 / 뒤 28.5 mm)")
for i in range(6):
    ax.text(x[i] - w / 2, b[i] + 250, f"{b[i]:,}", ha="center", fontsize=9, color="#4A5568")
    ax.text(x[i] + w / 2, a[i] + 250, f"{a[i]:,}", ha="center", fontsize=9, color="#13897A", fontweight="bold")
ax.set_xticks(x, lab); ax.set_ylabel("40초 뒤 안 빠진 먼지 [개] / 120,000개")
ax.set_ylim(0, max(b) * 1.18); ax.grid(axis="y", alpha=0.25)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.legend(frameon=False, loc="upper right")
ax.set_title(f"내 EFEM 개선 전후: 평균 {np.mean(b):,.0f} → {np.mean(a):,.0f}개 (-{1 - np.mean(a) / np.mean(b):.0%}),  최악 {max(b):,} → {max(a):,}개 (-{1 - max(a) / max(b):.0%})",
             fontsize=13, fontweight="bold", loc="left", color="#1F2A44")
fig.text(0.01, 0.01, "같은 6조건(로봇 위치·높이·먼지 크기)을 GPU로 다시 계산 · 웨이퍼 부착·FOUP 유입은 전후 모두 0개 · 부위별 같은 개수를 뿌린 상대값",
         fontsize=8.5, color="#8A94A6")
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(os.path.join(HERE, "docs", "before_after.png"))
print(b, a)
