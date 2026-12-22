# -*- coding: utf-8 -*-
"""먼지 배출 화면(카드 3장): 스튜디오 '먼지 보기' 탭과 GIF·MP4 가 같이 씀. 배경(data/efem_front.png)은 EFEM 을 앞에서 본 모습:
틀·판·전장은 STEP 부품 치수로, 로봇은 실제 STEP 형상으로 그림 (앞벽·로드포트는 떼고, 로봇은 계산 조건과 같은 오른쪽 끝).
python src/hmi.py --gif    한 번 뿌린 먼지가 100% 가까이 빠질 때까지 → docs/drain.gif, docs/drain.mp4
python src/hmi.py --test   배출률·도달 시각 검사"""
import os, sys
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Circle, FancyBboxPatch
import snow

HERE = snow.HERE
BG, CARD, INK, SUB, LINE, FILL = "#F2F2F7", "#FFFFFF", "#1C1C1E", "#8E8E93", "#E5E5EA", "#E9E9EE"
BLUE, GREEN, ORANGE, GRAY = "#007AFF", "#34C759", "#FF9500", "#8E8E93"
SCENES = {"기준안": ("기준안", GRAY), "200건 AI안": ("AI 200건 학습", BLUE), "AI 추천안": ("AI 1,000건 최종", GREEN)}
EXT = (-0.60, 1.66, 0.0, 2.26)                 # data/efem_front.png 이 덮는 범위 x, z [m]
W, H = 1400, 772
MARKS = (90, 99)                               # 도달 시각을 재는 배출률 [%]. 100% 는 마지막 한두 알의 운이라 판정에 안 씀

def box(ax, x, y, w, h, r, fc, **k):
    return ax.add_patch(FancyBboxPatch((x + r, y + r), w - 2 * r, h - 2 * r, boxstyle=f"round,pad={r}", fc=fc, ec=k.pop("ec", "none"), **k))

class Board:
    def __init__(s, fig, once=True, ui=False):
        from matplotlib.image import imread
        snow.font(); s.fig, s.once, s.ui = fig, once, ui; s.speed, s.pause, s.drag = 2, False, None
        fig.set_facecolor(BG); s.P = snow.plans(); s.F = {nm: snow.Field(nm) for nm in s.P}
        s.img = imread(os.path.join(HERE, "data", "efem_front.png")); s.scale = {nm: 1.0 for nm in s.P}
        s.restart()

    def restart(s, once=None):
        s.once = s.once if once is None else once
        s.sn = {nm: snow.Snow(f, once=s.once) for nm, f in s.F.items()}
        for nm, sn in s.sn.items():
            sn.scale, sn.n_air = s.scale[nm], 4
        s.t, s.hist, s.reach = 0.0, {nm: [(0.0, 0.0)] for nm in s.P}, {nm: {} for nm in s.P}
        s.draw()

    def draw(s):
        """안 움직이는 것(카드·장비 그림·제목)을 그리고, 매 프레임 바뀌는 것은 s.dyn 에 모음"""
        s.fig.clear(); R = s.R = s.fig.add_axes([0, 0, 1, 1]); R.set(xlim=(0, W), ylim=(H, 0), aspect="equal"); R.axis("off")
        s.dyn, s.a, s.hit = [], {}, []; fk = s.fk = min(s.fig.get_figwidth() / (W / 100), s.fig.get_figheight() / (H / 100))   # 창 크기에 글자·점 크기를 맞춤
        T = lambda x, y, t="", n=10, c=INK, b=False, ha="left", ax=R: ax.text(x, y, t, fontsize=n * fk, color=c, fontweight="bold" if b else "normal", ha=ha, va="center")
        inset = lambda x, y, w, h: R.inset_axes([x / W, 1 - (y + h) / H, w / W, h / H])
        def D(o): o.set_animated(True); s.dyn.append(o); return o
        for i, nm in enumerate(s.P):
            x, p, (name, c) = 16 + i * 460, s.P[nm], SCENES[nm]
            box(R, x, 10, 448, 592, 18, CARD); R.add_patch(Circle((x + 24, 34), 6, fc=c, ec="none"))
            T(x + 38, 34, name, 14, b=True); T(x + 18, 58, f"구멍 간격 앞 {p['앞판_간격_mm']:g} · 뒤 {p['뒤판_간격_mm']:g} mm", 9.5, SUB)
            ax = inset(x + 14, 74, 420, 420); ax.set(xlim=EXT[:2], ylim=EXT[2:]); ax.axis("off")
            im = ax.imshow(s.img, extent=EXT, aspect="auto", interpolation="antialiased", zorder=0); ax.set(xlim=EXT[:2], ylim=EXT[2:])
            clip = FancyBboxPatch((EXT[0] + .07, .07), EXT[1] - EXT[0] - .14, EXT[3] - .14, boxstyle="round,pad=0.07", transform=ax.transData); im.set_clip_path(clip)
            n0 = len(ax.texts); snow.draw_floor(ax, s.F[nm]); [t.set_visible(False) for t in ax.texts[n0:]]
            k = dict(linewidths=0, zorder=5); d = {}
            d["air"] = D(ax.scatter([], [], s=2.5 * fk ** 2, c="#0A6CFF", alpha=.40, **k)); d["dust"] = D(ax.scatter([], [], s=9 * fk ** 2, c="#FF2D20", ec="white", lw=.5 * fk, zorder=5))
            d["pct"] = D(T(x + 18, 521, "", 25, b=True)); d["left"] = D(T(x + 432, 536, "", 9.5, SUB, ha="right")); d["reach"] = D(T(x + 432, 516, "", 12.5, b=True, ha="right"))
            d["pill"] = D(ax.text(EXT[1] - .06, EXT[3] - .09, "", fontsize=10 * fk, fontweight="bold", color="white", ha="right", va="center", zorder=9, bbox=dict(boxstyle="round,pad=0.45,rounding_size=0.9", fc=ORANGE, ec="none")))
            box(R, x + 18, 553, 414, 9, 4.5, LINE); d["bar"] = D(box(R, x + 18, 553, 9.02, 9, 4.5, c)); d["bx"] = x + 18
            T(x + 18, 583, "FFU 풍속", 9.5, SUB); s.a[nm] = d
        box(R, 16, 612, 908, 150, 18, CARD); T(34, 632, "바닥으로 빠진 비율 [%]", 11, b=True); s.clock = D(T(906, 632, "", 11, ha="right", b=True))
        g = s.g = inset(64, 650, 842, 88); g.set(xlim=(0, 30), ylim=(0, 104)); g.set_yticks([0, 50, 100]); g.tick_params(colors=SUB, labelsize=8 * fk, length=0)
        [g.spines[k].set_visible(False) for k in ("top", "right", "left")]; g.spines["bottom"].set_color(LINE); g.grid(axis="y", color=LINE, lw=.8); g.set_axisbelow(True); g.patch.set_alpha(0)
        for nm in s.P: s.a[nm]["line"] = D(g.plot([], [], c=SCENES[nm][1], lw=2.4 * fk, ls="--" if nm.startswith("200") else "-", solid_capstyle="round")[0])
        box(R, 936, 612, 448, 150, 18, CARD)
        if s.ui: s.controls(T)

    # ---- 단추·슬라이더 (스튜디오에서만). 누르는 자리는 s.hit 에 (x, y, w, h, 이름, 값) ----
    def controls(s, T):
        R = s.R
        def seg(x, y, w, key, items, cur):
            box(R, x, y, w, 32, 9, FILL); n = w / len(items)
            for i, (lab, v) in enumerate(items):
                if v == cur: box(R, x + i * n + 2, y + 2, n - 4, 28, 7, CARD, ec="#D1D1D6", lw=.6)
                T(x + (i + .5) * n, y + 16, lab, 10, b=v == cur, ha="center"); s.hit.append((x + i * n, y, n, 32, key, v))
        seg(954, 626, 250, "once", (("한 번 뿌리기", True), ("계속 발생", False)), s.once); seg(1216, 626, 150, "speed", (("1×", 1), ("2×", 2), ("5×", 5)), s.speed)
        for x, w, lab, key, fc, c in ((954, 200, "계속" if s.pause else "일시정지", "pause", FILL, BLUE), (1166, 200, "다시 시작", "restart", BLUE, "white")):
            box(R, x, 670, w, 40, 12, fc); T(x + w / 2, 690, lab, 11.5, c, True, "center"); s.hit.append((x, 670, w, 40, key, None))
        T(954, 736, "먼지 0.5 µm · 로봇이 오른쪽 끝일 때 · GPU 계산 바람" if s.once else "로봇·로드포트에서 먼지가 계속 나오는 상태", 9, SUB)
        for i, nm in enumerate(s.P):
            x = 16 + i * 460 + 100; u = s.F[nm].U0 * s.scale[nm]; q = (u - .20) / .25
            box(R, x, 581, 240, 5, 2.4, LINE); box(R, x, 581, max(240 * q, 5), 5, 2.4, BLUE); R.add_patch(Circle((x + 240 * q, 583.5), 9, fc="white", ec="#C7C7CC", lw=1))
            T(x + 332, 583, f"{u:.2f} m/s", 11, b=True, ha="right"); s.hit.append((x - 10, 571, 260, 25, "wind", nm))

    def press(s, x, y):
        """누른 자리에 맞는 동작. 화면을 다시 그려야 하면 True"""
        for hx, hy, w, h, key, v in s.hit:
            if hx <= x <= hx + w and hy <= y <= hy + h:
                if key == "wind": s.drag = v; return s.move(x)
                if key == "pause": s.pause = not s.pause
                if key == "speed": s.speed = v
                if key in ("once", "restart"): s.pause = False; s.restart(v)
                else: s.draw()
                return True

    def move(s, x):
        i = list(s.P).index(s.drag); u = .20 + .25 * min(max((x - 116 - i * 460) / 240, 0), 1)
        s.scale[s.drag] = round(u, 2) / s.F[s.drag].U0; s.sn[s.drag].scale = s.scale[s.drag]; s.draw(); return True

    def step(s, k=1):
        for _ in range(k):
            s.t += snow.DT
            for nm, sn in s.sn.items():
                sn.step(); q = 100 * sn.gone / max(sn.made, 1)
                if s.once:
                    for m in MARKS:
                        if q >= m: s.reach[nm].setdefault(m, s.t)
                if s.t - s.hist[nm][-1][0] >= 0.5: s.hist[nm].append((s.t, q))

    def show(s):
        """화면 값 갱신. 시간축이 늘어나야 하면 True (바닥 그림을 다시 그려야 함)"""
        for nm, sn in s.sn.items():
            d, q = s.a[nm], 100 * sn.gone / max(sn.made, 1); xy = sn.dust[:, [0, 2]]
            d["dust"].set_offsets(xy); d["air"].set_offsets(sn.air[:, [0, 2]])
            q = min(q, 99.9) if len(xy) else q                                            # 한 알이라도 남으면 100 으로 반올림하지 않음
            d["pct"].set_text(f"{q:.1f}%"); d["left"].set_text(f"남은 먼지 {len(xy):,}개 / {sn.made:,}개" if s.once else f"공중 먼지 {len(xy):,}개")
            r = s.reach[nm]; d["reach"].set_text("  ·  ".join(f"{m}% " + (f"{r[m]:.0f}초" if m in r else "—") for m in MARKS) if s.once else "먼지가 계속 나오는 상태")
            done = 99 in r; d["pill"].set_text("99% 배출 완료" if done else "배출 중" if s.once else "계속 발생"); d["pill"].get_bbox_patch().set_facecolor(GREEN if done else ORANGE if s.once else BLUE)
            d["bar"].set_width(max(414 * q / 100 - 9, .02)); h = np.array(s.hist[nm] + [(s.t, q)]); d["line"].set_data(h[:, 0], h[:, 1])
        s.clock.set_text(f"경과 {s.t:.1f}초")
        if s.t > s.g.get_xlim()[1]: s.g.set_xlim(0, s.g.get_xlim()[1] * 1.6); return True

    def paint(s):
        for o in s.dyn: o.axes.draw_artist(o)

def export():
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from PIL import Image
    import imageio_ffmpeg, subprocess
    fig = Figure(figsize=(W / 100, H / 100), dpi=100); cv = FigureCanvasAgg(fig); b = Board(fig)
    s = b.R
    for i, nm in enumerate(b.P): s.text(16 + i * 460 + 82, 583, f"{b.F[nm].U0:.2f} m/s", fontsize=10.5, fontweight="bold", va="center")
    for i, l in enumerate(("먼지 2,400개를 한 번에 뿌리고 빠지는 시간을 잽니다.", "로봇이 오른쪽 끝에 있을 때, 먼지 0.5 µm, GPU 계산 바람.", "재생은 뒤로 갈수록 빨라집니다. 실제 시간은 '경과'를 보세요.")):
        s.text(954, 642 + i * 30, l, fontsize=10, color=INK if i == 0 else SUB, va="center")
    plan = [10] * 50 + [30] * 50 + [75] * 90                                             # 프레임당 스텝: 0~10초, ~40초, ~175초
    out = os.path.join(HERE, "docs", "drain"); fps = 12
    ff = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-pix_fmt", "yuv420p", "-crf", "18", out + ".mp4"], stdin=subprocess.PIPE)
    b.show(); cv.draw(); bg = cv.copy_from_bbox(fig.bbox)
    for i, k in enumerate([0] * 8 + plan + [0] * 30):
        b.step(k)
        if b.show(): cv.draw(); bg = cv.copy_from_bbox(fig.bbox)
        cv.restore_region(bg); b.paint(); ff.stdin.write(bytes(cv.buffer_rgba()))
        if abs(b.t - 5.8) < 1e-6: Image.fromarray(np.asarray(cv.buffer_rgba())).convert("RGB").save(os.path.join(HERE, "docs", "drain_view.png"))   # PPT 표지·README 용 한 장면
    ff.stdin.close(); assert ff.wait() == 0
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-i", out + ".mp4", "-vf", "fps=8,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", out + ".gif"], check=True)
    v2 = "split[a][b];[a]crop=456:600:12:6[l];[b]crop=456:600:932:6[r];[l][r]hstack,fps=8,scale=640:-1:flags=lanczos,split[c][d];[c]palettegen=max_colors=96[p];[d][p]paletteuse=dither=none:diff_mode=rectangle"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-i", out + ".mp4", "-filter_complex", v2, "-loop", "0", out + "_2.gif"], check=True)   # 기준안 | 최종안 두 장면만 (기준표 PPT 용)
    print("저장:", out + ".gif", f"{os.path.getsize(out + '.gif') / 1e6:.1f} MB", {nm: (b.reach[nm], round(b.sn[nm].gone / b.sn[nm].made * 100, 2)) for nm in b.P})

def test():
    f = {nm: snow.Field(nm) for nm in snow.plans()}
    for nm, x in f.items():
        sn = snow.Snow(x, once=True); n = sn.made; sn.n_air = 0
        for _ in range(500): sn.step()
        assert sn.made == n and sn.gone + len(sn.dust) == n and sn.gone > n * .5, nm      # 한 번 뿌리기: 새로 생기거나 사라지는 먼지 없음
    b = Board(Figure(figsize=(14, 7.72)), ui=True); b.press(1300, 640); assert b.speed == 2 or b.speed == 5
    b.press(116 + 240, 583); assert abs(b.scale["기준안"] * b.F["기준안"].U0 - .45) < 1e-9; b.press(1100, 640); assert not b.once; b.press(1000, 690); assert b.pause; b.press(1200, 690); assert not b.pause and b.t == 0
    c = snow.Snow(f["기준안"]); [c.step() for _ in range(50)]; assert c.made == 300        # 계속 발생은 예전 그대로 (6개/스텝)
    print("검사 통과")

if __name__ == "__main__":
    test() if "--test" in sys.argv else export()
