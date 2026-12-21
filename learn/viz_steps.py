# 실습 1~4단계가 "진행되는 모습"을 장면별 그림으로 저장 -> docs/practice/viz1~4.png
import json, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("C:/Windows/Fonts/malgun.ttf"); plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False; plt.rcParams["mathtext.fontset"] = "dejavusans"
sys.path.insert(0, "learn")
OUT = "docs/practice/"
NAVY, TEAL, ORANGE, GRAY = "#1F2A44", "#13897A", "#F07030", "#8A94A6"

# ---------- 1단계: 칸이 칠해지는 과정 (EFEM 가운데를 앞에서 자른 단면) ----------
parts = json.load(open("data/efem_parts.json", encoding="utf-8"))
dx, origin, (nx, ny, nz) = 20, np.array([-520, -60, 100]), (105, 43, 85)
def paint(ps, skip):
    s = np.zeros((nx, ny, nz), bool)
    for p in ps:
        if skip and p["vol_cm3"] < 0.002 * np.prod(p["size"]) / 1000:
            continue
        lo = np.clip((np.array(p["mn"]) - origin) // dx, 0, [nx, ny, nz]).astype(int)
        hi = np.clip((np.array(p["mn"]) + np.array(p["size"]) - origin) // dx + 1, 0, [nx, ny, nz]).astype(int)
        s[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]] = True
    return s
frames = [("① 빈 공간 38만 칸", np.zeros((nx, ny, nz), bool)), ("② 부품 1,000개 칠함", paint(parts[:1000], True)),
          ("③ 7,520개 전부 (거르기 전)", paint(parts, False)), ("④ 속 빈 부품 거른 뒤", paint(parts, True))]
fig, ax = plt.subplots(1, 4, figsize=(16, 4.6))
for a, (t, s) in zip(ax, frames):
    a.imshow(s.mean(1).T, origin="lower", cmap="Blues", vmin=0, vmax=1, extent=[-520, 1580, 100, 1800], aspect="equal")
    a.set_title(f"{t}\n막힌 칸 {s.mean() * 100:.1f} %", fontsize=13, color=NAVY if "③" not in t else ORANGE)
    a.set_xlabel("x [mm]"); a.set_yticks([]) if a is not ax[0] else a.set_ylabel("높이 z [mm]")
fig.suptitle("1단계 진행: 부품을 2 cm 칸에 칠하기 (앞에서 본 모습, 진할수록 깊이 방향으로 많이 막힘)", fontsize=14)
fig.tight_layout(); fig.savefig(OUT + "viz1.png", dpi=110); plt.close(fig)

# ---------- 2단계: 먼지 한 알의 낙하·흔들림 ----------
rho, mu, g, kB, T = 1000.0, 1.81e-5, 9.81, 1.380649e-23, 293.0
fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
sizes = [0.1, 0.5, 1, 5]
hours = [1.0 / (rho * (d * 1e-6) ** 2 * g / (18 * mu)) / 3600 for d in sizes]
ax[0].barh([f"{d} µm" for d in sizes], hours, color=[GRAY, ORANGE, GRAY, GRAY])
ax[0].set_xscale("log"); ax[0].set_xticks([1e-3, 1e-2, 0.1, 1, 10, 100, 1000], ["0.001", "0.01", "0.1", "1", "10", "100", "1000"]); ax[0].minorticks_off(); ax[0].set_xlabel("1 m 떨어지는 데 걸리는 시간 [시간] (로그)")
ax[0].axvline(1 / 0.3 / 3600, color=TEAL, ls="--"); ax[0].text(1 / 0.3 / 3600 * 1.5, 3.75, "← FFU 바람 0.3 m/s 이면 1 m에 3.3초", color=TEAL, va="center"); ax[0].set_ylim(-0.6, 4.2)
for i, h in enumerate(hours): ax[0].text(h * 1.1, i, f"{h:.1f} h", va="center")
ax[0].set_title("① 크기별 떨어지는 시간 (스토크스)", fontsize=13)
d = 0.5e-6; vs = rho * d ** 2 * g / (18 * mu); D = kB * T / (3 * np.pi * mu * d)
rng = np.random.default_rng(0); z = np.zeros(1000); dt = 0.01; hist = [z.copy()]
for step in range(1000):
    z = z - vs * dt + np.sqrt(2 * D * dt) * rng.standard_normal(1000); hist.append(z.copy())
H = np.array(hist) * 1000; tt = np.arange(1001) * dt
ax[1].plot(tt, H[:, :25], lw=0.7, alpha=0.7)
ax[1].plot(tt, H.mean(1), color="k", lw=2.5, label="1,000개 평균")
ax[1].plot(tt, -vs * tt * 1000, color=ORANGE, lw=2, ls="--", label="공식 -vs·t")
ax[1].set_xlabel("시간 [s]"); ax[1].set_ylabel("높이 변화 [mm]"); ax[1].legend(loc="lower left")
ax[1].set_title("② 0.5 µm 먼지 25개의 실제 흔들림 경로", fontsize=13)
ax[2].hist(H[-1], 40, color="#9DB4D8"); ax[2].axvline(H[-1].mean(), color="k", lw=2.5, label=f"평균 {H[-1].mean():.3f} mm")
ax[2].axvline(-vs * 10 * 1000, color=ORANGE, lw=2, ls="--", label=f"공식 {-vs * 10000:.3f} mm")
ax[2].set_xlabel("10초 뒤 높이 변화 [mm]"); ax[2].set_ylabel("먼지 수"); ax[2].legend()
ax[2].set_title("③ 10초 뒤 1,000개 분포 → 평균 = 공식", fontsize=13)
fig.suptitle("2단계 진행: 먼지는 혼자서는 거의 안 떨어진다 → 바람으로 빼야 한다", fontsize=14)
fig.tight_layout(); fig.savefig(OUT + "viz2.png", dpi=110); plt.close(fig)

# ---------- 3단계: 시간별 먼지 위치 (my_03.run 과 같은 계산을 장면마다 기록) ----------
def run_hist(U, snaps):
    rng = np.random.default_rng(0); n, dt = 2000, 0.01
    x = rng.uniform(0.2, 1.4, n); z = rng.uniform(0.3, 1.2, n); alive = np.ones(n, dtype=bool)
    shots, curve = {0: (x.copy(), z.copy(), alive.copy())}, [100.0]
    for step in range(1, 4001):
        w = -U * (1 - 1.4 * np.exp(-((x - 0.8) / 0.15) ** 2))
        x = x + 0.05 * rng.standard_normal(n) * np.sqrt(dt)
        z = z + w * dt + 0.05 * rng.standard_normal(n) * np.sqrt(dt)
        out = (z <= 0) & (np.abs(x - 0.8) > 0.2)
        alive = alive & ~out
        z = np.where(z <= 0, -z, np.minimum(z, 1.6)); x = np.clip(x, 0, 1.6)
        if step in snaps: shots[step] = (x.copy(), z.copy(), alive.copy())
        curve.append(alive.mean() * 100)
    return shots, np.array(curve)
snaps = [200, 500, 1000, 4000]
shots, c03 = run_hist(0.3, snaps)
assert abs(c03[-1] - 5.2) < 0.06, c03[-1]                     # my_03.py 결과와 같은지 확인
fig = plt.figure(figsize=(16, 7.4)); gs = fig.add_gridspec(2, 5, height_ratios=[1, 0.85])
for i, st in enumerate([0] + snaps):
    a = fig.add_subplot(gs[0, i]); x, z, al = shots[st]
    a.axvspan(0.65, 0.95, color="#FBE3D4")
    a.plot([0, 0.6], [0, 0], color=TEAL, lw=4); a.plot([1.0, 1.6], [0, 0], color=TEAL, lw=4); a.plot([0.6, 1.0], [0, 0], color=NAVY, lw=6)
    a.scatter(x[al], z[al], s=2, color=NAVY)
    a.set_xlim(0, 1.6); a.set_ylim(-0.05, 1.65); a.set_aspect("equal")
    a.set_title(f"{st * 0.01:.0f}초: 남은 먼지 {al.mean() * 100:.1f} %", fontsize=12)
    a.set_xticks([0, 0.8, 1.6]); a.set_yticks([] if i else [0, 0.8, 1.6])
a = fig.add_subplot(gs[1, 1:4]); tt = np.arange(4001) * 0.01
for U, col in [(0.2, GRAY), (0.3, NAVY), (0.42, TEAL)]:
    c = c03 if U == 0.3 else run_hist(U, [])[1]
    a.plot(tt, c, color=col, lw=2.2, label=f"FFU {U} m/s → 40초 뒤 {c[-1]:.1f} %")
a.set_yscale("log"); a.set_ylim(2, 110); a.set_xlabel("시간 [s]"); a.set_ylabel("안 빠진 먼지 [%] (로그)"); a.legend(); a.grid(alpha=0.3)
a.set_title("바람을 2배로 세게 해도 갇힌 먼지는 조금밖에 안 줄어듦", fontsize=12)
fig.suptitle("3단계 진행: 먼지 2,000개가 바람을 타고 빠지는 장면 (FFU 0.3 m/s)\n주황 띠 = 로봇 뒤 소용돌이   초록 = 바닥 구멍(빠짐)   남색 = 막힌 가운데 빔(튕김)   점 = 아직 남은 먼지", fontsize=13)
fig.tight_layout(); fig.savefig(OUT + "viz3.png", dpi=110); plt.close(fig)

# ---------- 4단계: 결과가 한 건씩 쌓이고, 끊겨도 이어서 ----------
rows = [json.loads(l) for l in open("learn/my_dataset.jsonl", encoding="utf-8")]
fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
for a, (t, done_n) in zip(ax[:2], [("① 첫 실행: 10건 계산 → 한 줄씩 저장", 0), ("② 기록 4줄 지우고 다시 실행 → '이미 끝난 건: 6 개'", 6)]):
    for r in rows:
        i = r["case"]; skip = i < done_n
        a.barh(i, 1, left=0, color="#DDE3EC" if skip else (TEAL if done_n else NAVY))
        a.text(0.03, i, f"case {i}  U={r['U']}  →  " + ("건너뜀 (이미 있음)" if skip else f"{r['left_pct']} %"), va="center",
               color=NAVY if skip else "white", fontsize=10)
    a.set_ylim(9.6, -0.6); a.set_xticks([]); a.set_yticks([]); a.set_title(t, fontsize=13)
U = np.array([r["U"] for r in rows]); L = np.array([r["left_pct"] for r in rows])
ax[2].scatter(U, L, s=60, color=NAVY, zorder=3)
for r in rows: ax[2].annotate(str(r["case"]), (r["U"], r["left_pct"]), xytext=(5, 4), textcoords="offset points", fontsize=9)
w = np.polyfit(U, L, 1); uu = np.linspace(0.2, 0.45, 50); ax[2].plot(uu, np.polyval(w, uu), color=ORANGE, ls="--", label="쌓인 결과로 그은 직선 (5단계 AI의 시작)")
ax[2].set_xlabel("FFU 풍속 U [m/s]"); ax[2].set_ylabel("40초 뒤 안 빠진 먼지 [%]"); ax[2].legend(); ax[2].grid(alpha=0.3)
ax[2].set_title("③ 쌓인 10건 = AI 학습 데이터", fontsize=13)
fig.suptitle("4단계 진행: 사람 대신 for 문이 조건을 바꿔 계산 → 파일에 쌓임 → 끊겨도 이어서", fontsize=14)
fig.tight_layout(); fig.savefig(OUT + "viz4.png", dpi=110); plt.close(fig)
print("saved viz1~4")
