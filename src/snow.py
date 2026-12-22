# -*- coding: utf-8 -*-
"""먼지가 눈처럼 내려오는 실시간 화면.
python snow.py --bake     GPU로 기준안·200건 AI안·AI 추천안 바람장을 계산해 results/fields/*.npz 저장 (한 번만)
python snow.py            실시간 창 (GPU 없어도 됨): 안 바꾸기, FFU 풍속 슬라이더
python snow.py --mp4      같은 장면을 docs/snow.mp4 로 저장 (기준안 | 200건 AI안 | 1,000건 추천안 나란히)
흰 점 = FFU에서 내려오는 공기, 주황 점 = 로봇·LPM에서 나온 먼지. 정면(x-z)으로 본 모습."""
import argparse, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 저장소 맨 위 (코드는 src/)
FD = os.path.join(HERE, "results", "fields")
DT = 0.02                                       # 실제 시간 간격 [s]

def plans():
    r = json.load(open(os.path.join(HERE, "results", "ai_report.json"), encoding="utf-8"))
    return {"기준안": r["기준안"], "200건 AI안": r["이전_추천안_200건"]["추천안"], "AI 추천안": r["추천안"]}   # AI 추천안 = 1,000건 최종

def bake():
    import torch, sim
    os.makedirs(FD, exist_ok=True)
    for nm, p in plans().items():
        r = sim.run_case(p["U"], None, 0.4, 0.0, 0.5, n_each=2000, keep=True, sigma=(p["앞판_구멍비율"], p["뒤판_구멍비율"]))
        g = r["_g"]
        pts, sid, names, _ = sim.emit(g["src"], 400, g["solid"], torch.Generator().manual_seed(1), r["_u"].device)
        np.savez_compressed(os.path.join(FD, f"{nm}.npz"), u=r["_u"].cpu().numpy().astype(np.float32), nut=r["_nut"].cpu().numpy().astype(np.float32),
                            solid=g["solid"].cpu().numpy(), ffu=g["ffu"].cpu().numpy(), src=pts.cpu().numpy(), U=p["U"],
                            exhaust=r["particles"]["exhaust_pct"], lo=np.array([sim.X0, sim.Y0, sim.Z0]), dx=sim.DX)
        print("저장:", nm, r["particles"]["exhaust_pct"], "% 배기")

class Field:
    def __init__(s, nm):
        d = np.load(os.path.join(FD, f"{nm}.npz"))
        s.u, s.nut, s.solid, s.ffu, s.src = d["u"], d["nut"], d["solid"], d["ffu"], d["src"]
        s.U0, s.lo, s.dx, s.name = float(d["U"]), d["lo"], float(d["dx"]), nm
        s.hi = s.lo + np.array(s.solid.shape) * s.dx
        fi, fj = np.nonzero(s.ffu)                               # 천장 필터 칸
        s.ffu_xy = np.column_stack([s.lo[0] + (fi + 0.5) * s.dx, s.lo[1] + (fj + 0.5) * s.dx])
        sp = np.linalg.norm(s.u, axis=0); j = int((0.16 - s.lo[1]) / s.dx)   # 앞 바닥판 창(y 0.06~0.27)을 지나는 단면
        s.bg = np.ma.masked_where(s.solid[:, j, :].T, sp[:, j, :].T); s.wall = s.solid[:, j, :].T

    def vel(s, p, scale):
        from scipy.ndimage import map_coordinates      # 엘리스 서버엔 scipy 없음: 화면 쪽에서만 씀
        c = ((p - s.lo) / s.dx - 0.5).T
        v = np.stack([map_coordinates(s.u[k], c, order=1, mode="nearest") for k in range(3)], 1)
        nt = map_coordinates(s.nut, c, order=1, mode="nearest")
        return v * scale, nt * scale

    def blocked(s, p):
        i = ((p - s.lo) / s.dx).astype(int)
        out = np.any((i < 0) | (i >= np.array(s.solid.shape)), 1)
        i = np.clip(i, 0, np.array(s.solid.shape) - 1)
        return out | s.solid[i[:, 0], i[:, 1], i[:, 2]]

class Snow:
    """공기 점과 먼지 점을 계속 뿌리고 바람장 따라 움직임. shortcut: 풍속은 바람장을 비례로 키움(형태 같다고 가정), 정확한 값은 sim.py."""
    def __init__(s, f, seed=0, once=False):
        s.f, s.rng, s.scale = f, np.random.default_rng(seed), 1.0
        s.air = np.zeros((0, 3)); s.dust = np.zeros((0, 3)); s.age = np.zeros(0)
        s.made = 0; s.gone = 0; s.n_air = 14          # 공기 점은 먼지가 가려지지 않을 만큼만
        s.once = once                                  # True: 처음에 한 번만 뿌리고 다 빠질 때까지 봄 (수명 제한 없음)
        if once: s.dust = f.src.astype(float).copy(); s.age = np.zeros(len(s.dust)); s.made = len(s.dust)

    def step(s):
        f, r = s.f, s.rng
        n = s.n_air
        xy = f.ffu_xy[r.integers(len(f.ffu_xy), size=n)] + r.uniform(-f.dx / 2, f.dx / 2, (n, 2))
        s.air = np.vstack([s.air, np.column_stack([xy, np.full(n, f.hi[2] - 0.03)])])
        new = f.src[r.integers(len(f.src), size=6)]
        if not s.once: s.dust = np.vstack([s.dust, new]); s.age = np.concatenate([s.age, np.zeros(6)]); s.made += 6
        for nm in ("air", "dust"):
            p = getattr(s, nm)
            v, nt = f.vel(p, s.scale)
            q = p + v * DT + r.standard_normal(p.shape) * np.sqrt(2 * np.maximum(nt, 1e-6) * DT)[:, None]
            hit = f.blocked(q); q[hit] = p[hit]
            down = q[:, 2] < f.lo[2] + f.dx * 1.2                 # 바닥판으로 빠짐
            if nm == "dust":
                s.age += DT; old = (s.age > 40) & (not s.once)
                s.gone += int(down.sum()); keep = ~down & ~old
                s.age = s.age[keep]; s.dust = q[keep]
            else:
                s.air = q[~down][-12000:]          # 바닥까지 약 5초 × 초당 2,000개가 들어가게

def draw_setup(ax, f):
    import matplotlib.pyplot as plt
    e = [f.lo[0], f.hi[0], f.lo[2], f.hi[2]]
    ax.imshow(f.bg, origin="lower", extent=e, cmap="Blues_r", vmin=0, vmax=f.U0 * 2.2, alpha=0.35)
    ax.imshow(np.ma.masked_where(~f.wall, f.wall), origin="lower", extent=e, cmap="Greys", vmin=0, vmax=3, alpha=0.95)
    ax.set_facecolor("#0b1020"); ax.set_xlim(e[0], e[1]); ax.set_ylim(e[2] - 0.075, e[3]); ax.set_aspect("equal")
    draw_floor(ax, f)
    ax.set_xticks([]); ax.set_yticks([])
    glow = ax.scatter([], [], s=18, c="#ffffff", alpha=0.05, linewidths=0)
    air = ax.scatter([], [], s=3, c="#e8f1ff", alpha=0.4, linewidths=0)
    dg = ax.scatter([], [], s=60, c="#ff9a3c", alpha=0.15, linewidths=0)
    dust = ax.scatter([], [], s=9, c="#ffb35c", alpha=0.95, linewidths=0)
    txt = ax.text(0.02, 0.97, "", transform=ax.transAxes, color="white", fontsize=12, va="top", weight="bold")
    return glow, air, dg, dust, txt

def draw_floor(ax, f):
    """바닥 아래에 타공 바닥판 두 줄(앞판·뒤판)을 옆에서 본 모양으로: 구멍(Ø10) 자리는 뚫린 틈으로 그림."""
    from matplotlib.patches import Rectangle
    p = plans().get(f.name)
    if not p: return
    W = json.load(open(os.path.join(HERE, "data", "floor_plates.json"), encoding="utf-8"))
    win = [tuple(v / 1000 for v in w) for q in W["plates"] for w in q["windows"]]
    z = f.lo[2]
    for row, (front, pitch, lab) in enumerate(((True, p["앞판_간격_mm"], "앞판"), (False, p["뒤판_간격_mm"], "뒤판"))):
        z1 = z - 0.012 - row * 0.032; h = 0.02
        ax.add_patch(Rectangle((f.lo[0], z1 - h), f.hi[0] - f.lo[0], h, color="#aeb6c4", lw=0))
        for x0, y0, x1, y1 in win:
            if (y0 < 0.40) != front: continue
            for x in np.arange(x0 + 0.008, x1 - 0.005, pitch / 1000 * 0.866):   # 60° 엇갈림: 옆에서 보면 0.866p 간격
                ax.add_patch(Rectangle((x, z1 - h), 0.010, h, color="#0b1020", lw=0))
        ax.text(f.hi[0] - 0.01, z1 - h / 2, f"{lab} Ø10 간격 {pitch:g} mm", color="white", fontsize=8, ha="right", va="center",
                bbox=dict(fc="#0b1020", ec="none", pad=1))

def update(sn, arts, title):
    glow, air, dg, dust, txt = arts
    sn.step()
    a, d = sn.air[:, [0, 2]], sn.dust[:, [0, 2]]
    glow.set_offsets(a); air.set_offsets(a); dg.set_offsets(d); dust.set_offsets(d)
    out = 100 * sn.gone / max(sn.made, 1)
    txt.set_text(f"{title}   FFU {sn.f.U0 * sn.scale:.2f} m/s\n바닥으로 빠진 먼지 {out:4.1f}%   공중 {len(sn.dust)}개")
    return arts

def font():
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    for p in ("C:/Windows/Fonts/malgun.ttf", "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"):
        if os.path.exists(p):
            fm.fontManager.addfont(p); plt.rcParams["font.family"] = fm.FontProperties(fname=p).get_name(); break
    plt.rcParams["axes.unicode_minus"] = False

def live():
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation
    from matplotlib.widgets import RadioButtons, Slider
    font()
    F = {nm: Field(nm) for nm in plans()}
    fig = plt.figure(figsize=(12, 8.2), facecolor="#0b1020"); fig.canvas.manager.set_window_title("EFEM 먼지 실시간 보기")
    ax = fig.add_axes([0.03, 0.16, 0.94, 0.80])
    st = {"sn": Snow(F["AI 추천안"]), "nm": "AI 추천안"}
    st["arts"] = draw_setup(ax, st["sn"].f)
    rax = fig.add_axes([0.03, 0.02, 0.16, 0.1], facecolor="#151b30")
    rb = RadioButtons(rax, list(F), active=2, label_props={"color": ["white"] * 3}, radio_props={"facecolor": ["#ff9a3c"] * 3, "edgecolor": ["white"] * 3, "s": [90] * 3})
    sax = fig.add_axes([0.32, 0.06, 0.5, 0.03], facecolor="#151b30")
    sl = Slider(sax, "FFU 풍속 [m/s]", 0.20, 0.45, valinit=st["sn"].f.U0, color="#4c8dff")
    sl.label.set_color("white"); sl.valtext.set_color("white")
    def pick(nm):
        ax.clear(); st["nm"] = nm; st["sn"] = Snow(F[nm]); st["arts"] = draw_setup(ax, F[nm]); sl.set_val(F[nm].U0)
    def speed(v): st["sn"].scale = v / st["sn"].f.U0
    rb.on_clicked(pick); sl.on_changed(speed)
    fig._anim = FuncAnimation(fig, lambda i: update(st["sn"], st["arts"], st["nm"]), interval=30, blit=False, cache_frame_data=False)
    plt.show()

def mp4(n=450):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, FFMpegWriter
    import imageio_ffmpeg; plt.rcParams["animation.ffmpeg_path"] = imageio_ffmpeg.get_ffmpeg_exe()
    font()
    fig, axs = plt.subplots(1, 3, figsize=(20, 6.2), facecolor="#0b1020")
    S = [(Snow(Field(nm)), nm, ax) for nm, ax in zip(plans(), axs)]
    A = [draw_setup(ax, sn.f) for sn, nm, ax in S]
    fig.suptitle("EFEM 안 먼지 흐름 (GPU 계산 바람장)  ·  흰 점 공기, 주황 점 로봇·LPM 먼지", color="white", fontsize=14)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    an = FuncAnimation(fig, lambda i: [update(sn, a, nm) for (sn, nm, _), a in zip(S, A)], frames=n)
    out = os.path.join(HERE, "docs", "snow.mp4"); an.save(out, writer=FFMpegWriter(fps=30, bitrate=4000), dpi=110, savefig_kwargs={"facecolor": "#0b1020"})
    print("저장:", out)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--bake", action="store_true"); ap.add_argument("--mp4", action="store_true")
    a = ap.parse_args()
    bake() if a.bake else mp4() if a.mp4 else live()
