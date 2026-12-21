# -*- coding: utf-8 -*-
"""AI 학습 데이터 200건 모자이크 -> docs/dataset_mosaic.png
칸 하나 = GPU 계산 1건: 그 건의 실제 입력(FFU 풍속·앞/뒤 바닥판 구멍 비율·로봇 위치·높이·먼지 크기)을 EFEM 옆모습 그림으로, 바탕색 = 그 건의 결과(안 빠진 먼지 %)
shortcut: 건별 3D 바람장은 저장하지 않아 입력·결과 요약 그림임. 건별 실제 단면이 필요하면 dataset.py 에서 단면 저장 후 교체"""
import json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrow
plt.rcParams["font.family"] = "Malgun Gothic"; plt.rcParams["axes.unicode_minus"] = False
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 저장소 맨 위 (코드는 src/)
rows = sorted((json.loads(l) for l in open(os.path.join(HERE, "results", "dataset.jsonl"), encoding="utf-8")), key=lambda r: r["case"])
rep = json.load(open(os.path.join(HERE, "results", "ai_report.json"), encoding="utf-8"))["교차검증_5겹"]
assert len(rows) == 200
left = np.array([r["particles"]["airborne_pct"] for r in rows])
cmap, norm = plt.cm.YlOrRd, plt.Normalize(4, 16)

fig = plt.figure(figsize=(19, 10.4), dpi=150)
gs = fig.add_gridspec(10, 24, left=0.01, right=0.99, top=0.89, bottom=0.03, wspace=0.08, hspace=0.12)
for i, r in enumerate(rows):
    x = r["inputs"]; ax = fig.add_subplot(gs[i // 20, i % 20])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1.18); ax.set_xticks([]); ax.set_yticks([])
    ax.set_facecolor(cmap(norm(left[i])))
    for s in ax.spines.values(): s.set_color("#c9cfd8"); s.set_linewidth(0.5)
    ax.add_patch(Rectangle((0.04, 0.08), 0.92, 0.88, fill=False, ec="#4a5568", lw=0.6))        # EFEM 옆모습 (왼쪽 = 로드포트 쪽)
    for k in range(3):                                                                        # FFU 바람: 길이 = 풍속
        ax.add_patch(FancyArrow(0.2 + 0.3 * k, 0.95, 0, -0.55 * x["U"] / 0.45, width=0.025, head_width=0.08, head_length=0.06, color="#2f6fed", lw=0))
    for (a, b), sg in (((0.06, 0.5), x["sf"]), ((0.5, 0.94), x["sr"])):                     # 바닥판: 구멍 비율만큼 틈
        n = max(2, int(4 + 26 * sg)); xs = np.linspace(a, b, n)
        ax.plot([a, b], [0.08, 0.08], color="#13897A", lw=2.2, solid_capstyle="butt")
        ax.vlines(xs, 0.065, 0.095, color="white", lw=0.6)
    rx = 0.15 + 0.7 * (x["xr"] + 0.55) / 0.95                                                 # 로봇: 위치·높이
    ax.add_patch(Rectangle((rx - 0.07, 0.1), 0.14, 0.32 + x["dz"], fc="#4a5568", ec="none"))
    ax.scatter([rx + 0.12], [0.45 + x["dz"]], s=4 + 10 * x["d_um"], c="#b0006b", lw=0, zorder=5)  # 먼지 크기
    tc = "white" if norm(left[i]) > 0.6 else "#1d2433"                                       # 진한 칸은 흰 글자
    ax.text(0.03, 1.15, f"#{r['case'] + 1}", fontsize=5.5, va="top", color=tc)
    ax.text(0.97, 1.15, f"{left[i]:.1f}%", fontsize=5.5, va="top", ha="right", color=tc, fontweight="bold")

ax = fig.add_subplot(gs[:, 20:]); ax.axis("off")                                              # 오른쪽 설명
ax.text(0.06, 0.99, "칸 하나 = GPU 계산 1건", fontsize=13, fontweight="bold", va="top", color="#1F2A44")
items = [("#2f6fed", "파란 화살표 = FFU 풍속"), ("#13897A", "초록 줄 = 바닥판 (흰 틈 = 구멍)"),
         ("#4a5568", "회색 상자 = 로봇 위치·높이"), ("#b0006b", "자홍 점 = 먼지 크기"), ("#e8590c", "바탕색 = 안 빠진 먼지 %")]
for k, (c, t) in enumerate(items):
    ax.add_patch(Rectangle((0.06, 0.885 - k * 0.062), 0.06, 0.03, color=c, transform=ax.transAxes))
    ax.text(0.16, 0.9 - k * 0.062, t, fontsize=9.5, va="center", wrap=True, color="#1d2433")
cax = fig.add_axes([0.845, 0.47, 0.13, 0.018])
cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax, orientation="horizontal"); cb.set_label("안 빠진 먼지 [%]", fontsize=9); cb.ax.tick_params(labelsize=8)
cv = {k: v for k, v in rep.items()}
txt = ("↓ 200건 전부 AI 학습\n\n"
       "입력 6개: 풍속 · 앞/뒤 구멍 비율\n · 로봇 위치·높이 · 먼지 크기\n"
       "출력: 안 빠진 먼지 · 배출시간\n\n"
       "5겹 교차검증 R²\n" +
       "\n".join(f"  {k.split(' [')[0].replace('웨이퍼 위 ', '')}: R² {v['R2_AI']}" + (" (제외)" if v['R2_AI'] < 0.2 else "") for k, v in cv.items()) +
       f"\n\n계산 {len(rows)}건 · 1건 먼지 120,000개\n= 2,400만 개 추적\n(A100 + RTX 3060)")
ax.text(0.06, 0.4, txt, fontsize=10, va="top", color="#1d2433", linespacing=1.5)
fig.suptitle("AI 학습 데이터 200건: 건마다 다른 조건을 GPU로 계산해 한 칸씩", fontsize=17, fontweight="bold", x=0.01, ha="left", y=0.975, color="#1F2A44")
fig.text(0.01, 0.925, f"안 빠진 먼지 {left.min():.1f}~{left.max():.1f}% · 조건은 라틴 하이퍼큐브로 고르게 뽑음 · 칸 그림은 그 건의 실제 입력값으로 그린 요약도(3D 계산 화면 아님)",
         fontsize=10, color="#718096")
fig.savefig(os.path.join(HERE, "docs", "dataset_mosaic.png"))
print("saved", left.min(), left.max())
