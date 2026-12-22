# -*- coding: utf-8 -*-
"""FFU 팬(San Ace C225 = 9TS48P0G001/H001) 제조사 P-Q 곡선과 우리 운전점 대조 -> docs/fan_check.png, results/fan_check.json
곡선: SANYO DENKI DC 카탈로그 p.460~461 (48V, PWM 100%, 인렛노즐 109-1134 장착, 팬 1대, 대표값)
필터 압손: ULPA U15 150 Pa @0.45 m/s (Freudenberg 610x1220x80, 보수값), 속도에 비례. 막힘 = 초기 2배(교체 기준)
shortcut: 케이싱·플리넘·프리필터 손실 제외, 실제 필터 성적서 값이 나오면 FILTER 교체"""
import json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Malgun Gothic"; plt.rcParams["axes.unicode_minus"] = False
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 저장소 맨 위 (코드는 src/)
G001 = [(0, 861), (5, 796), (10, 762), (15, 664), (20, 493), (25, 236), (28, 19)]
H001 = [(0, 590), (5, 547), (10, 468), (15, 350), (20, 153), (22, 50)]
A = 0.5617                                    # ULPA 886x634 mm, FFU 1대
FILTER = (150.0, 0.45)                        # Pa @ m/s
PLATE = {0.30: 13.1, 0.42: 11.5}              # 바닥판 손실 [Pa] (기준안 20/20, 추천안 13.5/30 리브 포함, 모델 값)

def need(v, clog=1.0):
    return clog * FILTER[0] * v / FILTER[1] + PLATE[v]

def fan(curve, q):
    x, y = zip(*curve); return float(np.interp(q, x, y))

pts = [("기준 0.30 m/s", 0.30, 1.0), ("추천 0.42 m/s", 0.42, 1.0), ("추천 + 필터 막힘 2배", 0.42, 2.0)]
rows = []
for nm, v, c in pts:
    q = v * A * 60; p = need(v, c)
    rows.append(dict(조건=nm, 풍량_m3min=round(q, 2), 필요정압_Pa=round(p, 1),
                     G001_Pa=round(fan(G001, q)), G001_여유=round(fan(G001, q) / p, 1),
                     H001_Pa=round(fan(H001, q)), H001_여유=round(fan(H001, q) / p, 1)))
assert all(r["G001_여유"] > 2 for r in rows)      # 추천안이 G001 로 가능해야 함

fig, ax = plt.subplots(figsize=(10, 5.6), dpi=160)
for curve, nm, col in ((G001, "9TS48P0G001 (최대 861 Pa)", "#13897A"), (H001, "9TS48P0H001 (최대 590 Pa)", "#8A94A6")):
    x, y = zip(*curve); ax.plot(x, y, color=col, lw=2.2)
ax.text(0.4, 885, "9TS48P0G001 (최대 861 Pa)", color="#13897A", fontsize=11, fontweight="bold")
ax.text(0.4, 615, "9TS48P0H001 (최대 590 Pa)", color="#8A94A6", fontsize=11, fontweight="bold")
for (nm, v, c), r, col in zip(pts, rows, ("#1F2A44", "#F47230", "#C0392B")):
    ax.plot(r["풍량_m3min"], r["필요정압_Pa"], "o", ms=10, color=col, mec="white", mew=2, zorder=5)
    ax.annotate(f"{nm} · {r['풍량_m3min']:.1f} m³/min · {r['필요정압_Pa']:.0f} Pa → 여유 {r['G001_여유']}배",
                (r["풍량_m3min"], r["필요정압_Pa"]), xytext=(0, -18) if v == 0.30 else (-12, 0), textcoords="offset points",
                fontsize=10.5, color=col, va="center", ha="center" if v == 0.30 else "right")
ax.set_xlabel("팬 1대 풍량 [m³/min]"); ax.set_ylabel("정압 [Pa]")
ax.set_xlim(0, 30); ax.set_ylim(0, 950); ax.grid(alpha=0.25)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.set_title("FFU 팬 제조사 성능곡선(P-Q) vs AI 추천 운전점", fontsize=14, fontweight="bold", loc="left", color="#1F2A44")
fig.text(0.01, 0.01, "곡선: SANYO DENKI San Ace C225 카탈로그 p.460~461 (48V, 100%, 대표값) · 필요 정압 = ULPA 150 Pa@0.45 m/s(속도 비례) + 바닥판 손실(GPU 모델)",
         fontsize=8.5, color="#8A94A6")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(os.path.join(HERE, "docs", "fan_check.png"))
json.dump(dict(rows=rows, source="SANYO DENKI DC fan catalog p.460-461, products.sanyodenki.com 9TS48P0G001", filter=FILTER),
          open(os.path.join(HERE, "results", "fan_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for r in rows: print(r)
