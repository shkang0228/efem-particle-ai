# -*- coding: utf-8 -*-
"""EFEM 파티클 스튜디오: 먼지 보기(snow) + 바닥판 추천(predict) + 검증을 한 창에 모은 프로그램.
python studio.py              화면
python studio.py --selftest   탭 전환·애니메이션·슬라이더·내보내기 검사 + docs/studio_tab*.png 캡처"""
import os, sys, subprocess, tempfile, threading, time, tkinter as tk
from tkinter import ttk
import numpy as np
try:
    import ctypes; ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass
import matplotlib; matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.collections import EllipseCollection
from matplotlib.patches import Polygon, Rectangle
from PIL import Image, ImageTk, ImageGrab
import ai, predict, snow, floor_plate as fp
import json

HERE = snow.HERE
NAVY, LIGHT, INK, ACC = "#0b1020", "#f5f7fb", "#1d2433", "#2f6fed"
TEAL, MINT = "#13897A", "#2ec4b6"   # AI 추천안 강조색
F = lambda n=10, w="normal": ("Malgun Gothic", n, w)
REP = predict.REP
VER = json.load(open(os.path.join(HERE, "results", "verify.json"), encoding="utf-8"))["조건6개"]
V_BASE, V_REC = (next(v for k, v in VER.items() if k.startswith(n)) for n in ("기준안", "추천안"))
snow.font()

def snow_setup(ax, f):
    """snow.draw_setup 그대로(바닥판 줄 포함) + 부드러운 배경·먼지 꼬리. 글자는 매 프레임 그리면 느려서 Tk 라벨로 뺌."""
    arts = list(snow.draw_setup(ax, f))
    for im in ax.images:
        im.set_interpolation("bilinear")
    for t in ax.texts:
        if "간격" in t.get_text():
            t.set_fontsize(6)                                       # 작은 패널에서 앞판·뒤판 글자 겹침 방지
    arts[0].set_visible(False); arts[4].set_visible(False)          # 공기 번짐(거의 안 보임)·축 안 글자 끔
    arts[2].set_sizes([28]); arts[2].set_alpha(0.2)                 # 먼지 번짐 작게: 그리기 시간 절반 (먼지 3천 개에서도 20fps 이상)
    trail = ax.scatter([], [], s=4, c="#ff9a3c", alpha=0.25, linewidths=0, zorder=2)
    for x in arts + [trail]:
        x.set_animated(True)
    return arts, trail

class Studio:
    def __init__(s, root):
        s.root = root
        root.title("EFEM 파티클 스튜디오"); k = min(float(root.tk.call("tk", "scaling")) / 1.333, 0.9 * root.winfo_screenwidth() / 1400, 0.85 * root.winfo_screenheight() / 880)
        root.geometry(f"{int(1400 * max(k, 1))}x{int(880 * max(k, 1))}")   # 1400x880 (100% 기준) 을 화면 배율만큼 키움; root.configure(bg=LIGHT)
        st = ttk.Style(root); st.theme_use("clam")
        st.configure(".", font=F(10), background=LIGHT, foreground=INK)
        st.configure("TNotebook", background=LIGHT, borderwidth=0)
        st.configure("TNotebook.Tab", font=F(11, "bold"), padding=(18, 6), background="#dfe5ef")
        st.map("TNotebook.Tab", background=[("selected", "white")], foreground=[("selected", ACC)])
        st.configure("Treeview", font=F(10), rowheight=30); st.configure("Treeview.Heading", font=F(10, "bold"))
        st.configure("Accent.TButton", font=F(10, "bold"), foreground="white", background=ACC)
        st.map("Accent.TButton", background=[("active", "#1f56c6")])
        st.configure("Hero.TButton", font=F(10, "bold"), foreground=TEAL, background="white")
        st.map("Hero.TButton", background=[("active", "#d9fbf5")])
        hd = tk.Frame(root, bg=NAVY, height=58); hd.pack(fill="x")
        tk.Label(hd, text="EFEM 파티클 스튜디오", font=F(17, "bold"), bg=NAVY, fg="white").pack(side="left", padx=(20, 12), pady=10)
        tk.Label(hd, text="GPU 200건 해석 + AI 추천 · 4차 (12-21)", font=F(10), bg=NAVY, fg="#9fb0d0").pack(side="left", pady=(16, 10))
        s.nb = ttk.Notebook(root); s.nb.pack(fill="both", expand=True, padx=10, pady=(8, 10))
        s.t1, s.t2, s.t3 = tk.Frame(s.nb, bg=NAVY), tk.Frame(s.nb, bg=LIGHT), tk.Frame(s.nb, bg=LIGHT)
        for t, n in ((s.t1, "  먼지 보기  "), (s.t2, "  바닥판 추천  "), (s.t3, "  검증  ")):
            s.nb.add(t, text=n)
        s.build_snow(); s.build_plate(); s.build_verify()
        s.tick()

    # ---------- 1. 먼지 보기 ----------
    def build_snow(s):
        s.fields = {nm: snow.Field(nm) for nm in snow.plans()}
        fig = Figure(figsize=(6, 3), facecolor=NAVY); s.fig1 = fig   # 작게 시작해 pack 이 늘림
        s.axs = fig.subplots(1, 2); fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01, wspace=0.02)
        s.cv1 = FigureCanvasTkAgg(fig, s.t1); s.cv1.mpl_connect("draw_event", s.cache_bg)
        bar = tk.Frame(s.t1, bg=NAVY); bar.pack(side="bottom", fill="x", padx=14, pady=(2, 8))
        s.figc = Figure(figsize=(6, 1.4), facecolor=NAVY); s.axc = s.figc.add_axes([0.04, 0.2, 0.82, 0.6], facecolor="#111831")
        s.cvc = FigureCanvasTkAgg(s.figc, s.t1); s.cvc.get_tk_widget().config(height=140); s.cvc.get_tk_widget().pack(side="bottom", fill="x", padx=10)
        s.lines = [s.axc.plot([], [], c=c, lw=2, label=f"{nm} 공중 먼지")[0] for c, nm in zip(("#8a94a6", "#2ec4b6"), s.fields)]
        s.axc.tick_params(colors="#9fb0d0", labelsize=8); [sp.set_color("#26304d") for sp in s.axc.spines.values()]
        s.axc.set_title("공중 먼지 개수 (적을수록 잘 빠짐) · 가로 = 시간 [s]      흰 점 공기 · 주황 점 먼지 · 아래 줄 타공 바닥판", color="#9fb0d0", fontsize=9, loc="left")
        s.axc.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8, frameon=False, labelcolor="white")
        top = tk.Frame(s.t1, bg=NAVY); top.pack(side="top", fill="x", padx=10, pady=(6, 0))
        s.stat = [tk.Label(top, font=F(10, "bold"), bg=NAVY, fg="white", anchor="w") for _ in s.fields]
        for lb, nm in zip(s.stat, s.fields):
            lb.pack(side="left", expand=True, fill="x", padx=8)
            if "추천" in nm:
                lb.config(fg=MINT)
        s.cv1.get_tk_widget().pack(fill="both", expand=True)
        ttk.Button(bar, text="다시 시작", style="Accent.TButton", command=s.restart).pack(side="right", padx=8)  # 먼저 pack 해야 안 잘림
        s.speed = []
        for nm in s.fields:
            box = tk.Frame(bar, bg=NAVY); box.pack(side="left", padx=(4, 20))
            tk.Label(box, text=f"{nm}  FFU 풍속 [m/s]", font=F(10, "bold"), bg=NAVY, fg="white").pack(side="left")
            sc = tk.Scale(box, from_=0.20, to=0.45, resolution=0.01, orient="horizontal", length=200, bg=NAVY, fg="white",
                          troughcolor="#26304d", highlightthickness=0, font=F(9), activebackground=ACC)
            sc.set(s.fields[nm].U0); sc.pack(side="left", padx=8); s.speed.append(sc)
        s.restart()

    def restart(s):
        s.sn, s.arts, s.trail, s.frame, s.hist = [], [], [], 0, [[], [], []]
        for ax, (nm, f) in zip(s.axs, s.fields.items()):
            ax.clear(); s.sn.append(snow.Snow(f))
            a, tr = snow_setup(ax, f); s.arts.append((a, tr)); s.trail.append([])
            if "추천" in nm:                                         # 추천안 패널: 청록 테두리 + 배지 (배경에 한 번만 그려져 속도 영향 없음)
                ax.add_patch(Rectangle((0, 0), 1, 1, transform=ax.transAxes, fill=False, ec=MINT, lw=5, clip_on=False, zorder=10))
                r = REP["추천안"]
                s.badge = ax.text(0.5, 0.985, f"★ AI 최고 추천 바닥판   Ø{ai.HOLE_D} · 앞 {r['앞판_간격_mm']:g} mm / 뒤 {r['뒤판_간격_mm']:g} mm · FFU {r['U']} m/s",
                        transform=ax.transAxes, ha="center", va="top", fontsize=10, fontweight="bold", color="white", zorder=11,
                        bbox=dict(boxstyle="round,pad=0.35", fc=TEAL, ec=MINT, lw=1.5))
                s.badge.set_animated(True)                          # 점들 위에 매 프레임 다시 그림
        s.bg = None; s.cv1.draw()     # draw_event 가 배경을 다시 저장

    def cache_bg(s, _=None):
        s.bg = s.cv1.copy_from_bbox(s.fig1.bbox)

    def anim_step(s):
        if s.bg is None:
            return
        s.frame += 1; t = s.frame * snow.DT
        s.cv1.restore_region(s.bg)
        for sn, (a, tr), hist, nm, sc, ax, lb in zip(s.sn, s.arts, s.trail, s.fields, s.speed, s.axs, s.stat):
            sn.scale = sc.get() / sn.f.U0
            snow.update(sn, a, nm)
            hist.append(sn.dust[:, [0, 2]]); del hist[:-3]          # 먼지 꼬리: 직전 2프레임 위치
            tr.set_offsets(np.vstack(hist[:-1]) if len(hist) > 1 else np.zeros((0, 2)))
            for x in (tr, a[1], a[2], a[3]):
                ax.draw_artist(x)
            if ax is s.axs[1]:
                ax.draw_artist(s.badge)
            if s.frame % 5 == 1:
                lb.config(text=("★ " if "추천" in nm else "") + a[4].get_text().replace("\n", "   ·   ") + f"   ·   t = {t:4.1f} s")
        s.cv1.blit(s.fig1.bbox)
        if s.frame % 15 == 0:                                       # 0.5초마다 작은 그래프
            s.hist[0].append(t); s.hist[1].append(len(s.sn[0].dust)); s.hist[2].append(len(s.sn[1].dust))
            for ln, y in zip(s.lines, s.hist[1:]):
                ln.set_data(s.hist[0], y)
            s.axc.set_xlim(0, max(10, t)); s.axc.set_ylim(0, max(10, max(s.hist[1] + s.hist[2]) * 1.15))
            s.cvc.draw_idle()

    def tick(s):
        t0 = time.perf_counter()
        if s.nb.index("current") == 0:
            s.anim_step()
        s.root.after(max(8, 33 - int(1000 * (time.perf_counter() - t0))), s.tick)   # 그린 뒤 최소 8ms 쉬어야 입력·update() 가 끼어듦

    # ---------- 2. 바닥판 추천 ----------
    def build_plate(s):
        left = tk.Frame(s.t2, bg="white", padx=20, pady=16, highlightbackground="#dde3ec", highlightthickness=1)
        left.pack(side="left", fill="y", padx=(12, 8), pady=12)
        r = REP["추천안"]
        hero = tk.Frame(left, bg=TEAL, padx=16, pady=10); hero.pack(fill="x", pady=(0, 12))
        tk.Label(hero, text="★ AI 최고 추천 바닥판", font=F(14, "bold"), bg=TEAL, fg="white").pack(anchor="w")
        tk.Label(hero, text=f"Ø{ai.HOLE_D} 구멍 · 앞판 간격 {r['앞판_간격_mm']:g} mm · 뒤판 간격 {r['뒤판_간격_mm']:g} mm\n"
                            f"FFU {r['U']} m/s · 구멍 {REP['추천_바닥판']['전체_구멍수']:,}개 · 압력손실 {r['바닥판_압력손실_Pa']:g} Pa",
                 font=F(11, "bold"), bg=TEAL, fg="white", justify="left").pack(anchor="w", pady=(2, 4))
        tk.Label(hero, text=f"GPU 재검증 최악 조건 안 빠진 먼지  {V_BASE['안빠진먼지_최악']:.1f} % → {V_REC['안빠진먼지_최악']:.1f} %   (평균 {V_BASE['안빠진먼지_평균']} → {V_REC['안빠진먼지_평균']} %)",
                 font=F(10), bg=TEAL, fg="#d9fbf5", justify="left").pack(anchor="w")
        ttk.Button(hero, text="★ 이 추천안 적용", style="Hero.TButton", command=lambda: s.preset(r["U"], r["앞판_간격_mm"], r["뒤판_간격_mm"])).pack(anchor="w", pady=(8, 0))
        rows = [("FFU 풍속 [m/s]", 0.20, 0.45, 0.01, r["U"]), ("앞 바닥판 구멍 간격 [mm]", 13, 30, 0.5, r["앞판_간격_mm"]),
                ("뒤 바닥판 구멍 간격 [mm]", 13, 30, 0.5, r["뒤판_간격_mm"]), ("로봇 좌우 위치 [m]", -0.55, 0.40, 0.05, 0.0),
                ("로봇 높이 [m]", 0.0, 0.25, 0.05, 0.1), ("먼지 크기 [µm]", 0.1, 5.0, 0.1, 0.5)]   # predict.gui 와 같은 범위
        tk.Label(left, text="운전 조건", font=F(12, "bold"), bg="white", fg=INK).pack(anchor="w")
        s.S = []
        g = tk.Frame(left, bg="white"); g.pack(anchor="w", pady=(4, 0))
        for i, (t, lo, hi, step, v) in enumerate(rows):          # 이름과 슬라이더를 한 줄에: 화면이 작아도 결과 칸이 안 잘림
            tk.Label(g, text=t, font=F(10), bg="white", fg="#4a5568").grid(row=i, column=0, sticky="sw", pady=2)
            sc = tk.Scale(g, from_=lo, to=hi, resolution=step, orient="horizontal", length=220, bg="white",
                          highlightthickness=0, font=F(9), troughcolor="#e3e9f3", activebackground=ACC, command=s.changed)
            sc.set(v); sc.grid(row=i, column=1, padx=(10, 0)); s.S.append(sc)
        bt = tk.Frame(left, bg="white"); bt.pack(fill="x", pady=(12, 4))
        ttk.Button(bt, text="AI 최적값", command=lambda: s.preset(r["U"], r["앞판_간격_mm"], r["뒤판_간격_mm"])).pack(side="left", padx=(0, 6))
        ttk.Button(bt, text="기준안", command=lambda: s.preset(0.30, 20.0, 20.0)).pack(side="left", padx=6)
        ttk.Button(bt, text="STEP 내보내기", style="Accent.TButton", command=s.export_click).pack(side="left", padx=6)
        s.rib = tk.BooleanVar(value=False)                       # 판 아래 보강 평강 리브 (경간 절반, 리브 위 구멍 줄 뺌)
        tk.Checkbutton(left, text="보강 리브 추가  (판 아래 평강 FB 6×40 SS400, 경간 가운데)", variable=s.rib, command=s.changed,
                       font=F(10, "bold"), bg="white", fg="#c05a00", activebackground="white", selectcolor="white").pack(anchor="w", pady=(2, 0))
        s.msg = tk.StringVar(value="")
        tk.Label(left, textvariable=s.msg, font=F(9), bg="white", fg="#2f855a", wraplength=420, justify="left").pack(anchor="w", pady=(4, 0))
        s.out = {}
        card = tk.Frame(left, bg="#eef4fb", padx=16, pady=10); card.pack(fill="x", pady=(10, 0))
        for k, t in (("left", "안 빠진 먼지"), ("sec", "평균 배출시간"), ("dp", "바닥판 압력손실"), ("W", "팬 동력(추정)"), ("holes", "구멍 수")):
            row = tk.Frame(card, bg="#eef4fb"); row.pack(fill="x", pady=2)
            tk.Label(row, text=t, font=F(10), bg="#eef4fb", fg="#4a5568").pack(side="left")
            s.out[k] = tk.Label(row, font=F(15, "bold"), bg="#eef4fb", fg=INK); s.out[k].pack(side="right")
        cv = REP["교차검증_5겹"]
        tk.Label(left, font=F(8), bg="white", fg="#718096", justify="left", wraplength=420,
                 text=f"교차검증 R²: 안 빠진 먼지 {cv[ai.YN[1]]['R2_AI']}, 배출시간 {cv[ai.YN[2]]['R2_AI']}. "
                      "조건끼리 비교하는 용도이며 실제 오염량이 아닙니다.").pack(anchor="w", pady=(8, 0))
        right = tk.Frame(s.t2, bg="white", highlightbackground="#dde3ec", highlightthickness=1)
        right.pack(side="left", fill="both", expand=True, padx=(0, 12), pady=12)
        s.fig2 = Figure(figsize=(6, 4), facecolor="white"); s.ax2 = s.fig2.add_axes([0.04, 0.05, 0.94, 0.86])
        s.cv2 = FigureCanvasTkAgg(s.fig2, right); s.cv2.get_tk_widget().pack(fill="both", expand=True)
        s.job = None; s.refresh()

    def preset(s, U, pf, pr):
        for sc, v in zip(s.S, (U, pf, pr)):
            sc.set(v)
        s.changed()

    def changed(s, _=None):
        if s.job:
            s.root.after_cancel(s.job)
        s.job = s.root.after(200, s.refresh)

    def rib_size(s):
        return (6, 40) if s.rib.get() else None

    def pitches(s):
        return float(s.S[1].get()), float(s.S[2].get())

    def refresh(s):
        s.job = None
        U, pf, pr, xr, dz, d = (float(sc.get()) for sc in s.S)
        y = predict.predict(U, pf, pr, xr, dz, d)
        for k, v in (("left", f"{y['left']:.1f} %"), ("sec", f"{y['sec']:.1f} 초"), ("dp", f"{y['dp']:.1f} Pa"),
                     ("W", f"{y['W']:.0f} W"), ("holes", f"Ø{ai.HOLE_D} × {y['holes']:,}개")):
            s.out[k].config(text=v)
        r = fp.design(d=ai.HOLE_D, p=pf, rear=(ai.HOLE_D, pr), rib=s.rib_size()); ax = s.ax2; ax.clear()
        if r["rib"]:                                                # 리브 위 줄이 빠져 구멍 수가 줄어듦. shortcut: 먼지·압력 예측은 리브 없는 AI 값 그대로
            s.out["holes"].config(text=f"Ø{ai.HOLE_D} × {r['n']:,}개 (리브)")
        is_rec = abs(pf - REP["추천안"]["앞판_간격_mm"]) < 1e-6 and abs(pr - REP["추천안"]["뒤판_간격_mm"]) < 1e-6
        for q, p in zip(fp.PLATES, r["plates"]):
            o = np.array(q["outline"])
            ax.add_patch(Polygon(o, fc="#eef1f4", ec="#333", lw=1))
            for w in p["wins"]:
                x0, y0, x1, y1 = w["window"]
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="#d03b3b", lw=0.6))
                ax.add_collection(EllipseCollection(p["d"], p["d"], 0, units="xy", offsets=w["centers"], offset_transform=ax.transData,
                                                    fc="white", ec=TEAL if is_rec else "#2a5fa8", lw=0.6 if is_rec else 0.4))
            if p["rib"]:
                b = p["rib"]; ax.add_patch(Rectangle((b["x0"], b["y"] - b["t"] / 2), b["x1"] - b["x0"], b["t"], fc="#e8730c", ec="none", zorder=5))
            front = o[:, 1].min() < 300
            ax.text(o[:, 0].mean(), 312 if front else 788, f"{q['name']}  {p['n']}개", ha="center", va="bottom", fontsize=9)
        ax.set(xlim=(0, 1578), ylim=(20, 830), aspect="equal"); ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title(f"바닥판 타공 배치 (Ø{ai.HOLE_D}, 60° 엇갈림)   앞 간격 {pf:g} mm · 뒤 간격 {pr:g} mm\n"
                     f"구멍 {r['n']:,}개 · 열린 면적 {r['open_m2']:.4f} m²" + (f" · 보강 리브 FB 6×40 {r['n_rib']}개 (주황, 판 아래)" if r["rib"] else ""), fontsize=11, color=INK, loc="left")
        ax.text(1, 1.005, "★ AI 최고 추천안" if is_rec else "추천안과 다른 배치", transform=ax.transAxes, ha="right", va="bottom", fontsize=12, fontweight="bold",
                color="white" if is_rec else "#718096", bbox=dict(boxstyle="round,pad=0.4", fc=TEAL if is_rec else "#eef1f4", ec="none"))
        s.ax2.text(0, -0.04, "아래쪽 = 로드포트 쪽 (앞판 a), 위쪽 = 뒤판 b · 빨간 틀 = 뚫어도 되는 창", transform=ax.transAxes, fontsize=9, color="#718096")
        s.cv2.draw_idle()

    def export(s, outdir):
        pf, pr = s.pitches()
        r = fp.design(d=ai.HOLE_D, p=pf, rear=(ai.HOLE_D, pr), rib=s.rib_size())
        os.makedirs(outdir, exist_ok=True)
        base = os.path.join(outdir, f"floor_d{r['d']:g}_p{r['p']:g}_rear_d{r['rear'][0]:g}_p{r['rear'][1]:g}"
                            + (f"_rib{r['rib'][0]:g}x{r['rib'][1]:g}" if r["rib"] else ""))  # CLI 와 같은 이름
        fp.write_csv(r, base + ".csv"); fp.write_png(r, base + ".png"); fp.write_step(r, base + ".stp"); fp.check(r, base + ".stp")
        return base + ".stp"

    def export_click(s):
        s.msg.set("STEP 만드는 중… (수십 초 걸릴 수 있음)")
        def run():
            try:
                p = s.export(fp.OUT)
                s.root.after(0, lambda: (s.msg.set("저장: " + os.path.basename(p) + " (+ .csv .png)"),
                                         subprocess.Popen(["explorer", "/select,", p])))
            except Exception as e:
                s.root.after(0, lambda: s.msg.set(f"실패: {e}"))
        threading.Thread(target=run, daemon=True).start()

    # ---------- 3. 검증 ----------
    def build_verify(s):
        top = tk.Frame(s.t3, bg=LIGHT); top.pack(fill="x", padx=14, pady=(12, 4))
        tb = tk.Frame(top, bg="white", padx=12, pady=10, highlightbackground="#dde3ec", highlightthickness=1)
        tb.pack(side="left", fill="both", expand=True)
        tk.Label(tb, text="GPU 재해석 검증: 안 빠진 먼지 [%] (로봇 위치·높이·먼지 크기 6조건)", font=F(11, "bold"), bg="white").pack(anchor="w")
        cols = ("안", "평균", "최악", "AI 예측 최악")
        tv = ttk.Treeview(tb, columns=cols, show="headings", height=3)
        for c, w in zip(cols, (360, 110, 110, 130)):
            tv.heading(c, text=c); tv.column(c, width=w, anchor="w" if c == "안" else "center")
        for k, v in VER.items():
            tv.insert("", "end", values=(k, f"{v['안빠진먼지_평균']:.2f}", f"{v['안빠진먼지_최악']:.2f}", f"{v['AI_최악']:.2f}"))
        tv.pack(fill="x", pady=(6, 0))
        cb = tk.Frame(top, bg="white", padx=14, pady=10, highlightbackground="#dde3ec", highlightthickness=1)
        cb.pack(side="left", fill="y", padx=(10, 0))
        tk.Label(cb, text="AI 5겹 교차검증 R²", font=F(11, "bold"), bg="white").pack(anchor="w")
        for k, v in REP["교차검증_5겹"].items():
            bad = v["R2_AI"] < 0.1
            tk.Label(cb, bg="white", font=F(10), fg="#a0aec0" if bad else INK, anchor="w",
                     text=f"{k}:  R² {v['R2_AI']:.2f}" + ("  (예측 불가 → 제외)" if bad else f"  · 오차 {v['MAE_AI']}")).pack(anchor="w", pady=2)
        tk.Label(cb, text="웨이퍼 위 위험도는 R²≈0 이라 추천 기준에서 뺐습니다.", font=F(8), bg="white", fg="#718096").pack(anchor="w", pady=(4, 0))
        s.imgbox = tk.Frame(s.t3, bg=LIGHT); s.imgbox.pack(fill="both", expand=True, padx=14, pady=(6, 12))
        s.imgbox.pack_propagate(False); s.isz = None   # 그림 크기가 틀 크기를 다시 키우는 되먹임 막기
        s.imgs, s.lbls = [Image.open(os.path.join(HERE, "docs", n)) for n in ("verify.png", "cpu_gpu.png")], []
        for _ in s.imgs:
            l = tk.Label(s.imgbox, bg="white", highlightbackground="#dde3ec", highlightthickness=1)
            l.pack(side="left", fill="both", expand=True, padx=4); s.lbls.append(l)
        s.imgbox.bind("<Configure>", s.fit_imgs)

    def fit_imgs(s, e):
        w, h = e.width // 2 - 16, e.height - 8
        if w < 50 or h < 50 or s.isz == (w, h):
            return
        s.isz = (w, h)
        s.tk_imgs = []
        for im, l in zip(s.imgs, s.lbls):
            k = min(w / im.width, h / im.height)
            ti = ImageTk.PhotoImage(im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS))
            l.config(image=ti); s.tk_imgs.append(ti)

def grab(root, path):
    t = time.time()
    while time.time() - t < 0.8:                                     # 화면이 다 그려질 때까지
        root.update()
    x, y = root.winfo_rootx(), root.winfo_rooty()
    ImageGrab.grab(bbox=(x, y, x + root.winfo_width(), y + root.winfo_height()), all_screens=True).save(path)

def selftest():
    root = tk.Tk(); root.attributes("-topmost", True); app = Studio(root)
    for _ in range(1000):                                        # 20초 진행시켜 먼지가 많이 쌓인 상태에서 fps 측정
        [sn.step() for sn in app.sn]; app.frame += 1
    root.update()
    t, f0 = time.time(), app.frame
    while app.frame - f0 < 60 or time.time() - t < 3:          # 실제 after() 루프로 돈 프레임 수
        root.update()
    fps = (app.frame - f0) / (time.time() - t)
    assert all(len(sn.dust) > 0 and len(sn.air) > 0 for sn in app.sn)
    print(f"애니메이션 {app.frame - f0}프레임: {fps:.1f} fps (목표 30, 최소 20), 창 {root.winfo_width()}x{root.winfo_height()}, 공기 점 {len(app.sn[0].air)}개, 먼지 {len(app.sn[0].dust)}개")
    grab(root, os.path.join(HERE, "docs", "studio_tab1.png"))
    app.nb.select(1); root.update()
    app.preset(0.30, 20.0, 20.0); app.refresh()
    assert app.out["holes"].cget("text").startswith("Ø10"), app.out["holes"].cget("text")
    base = app.out["left"].cget("text")
    r = REP["추천안"]; app.preset(r["U"], r["앞판_간격_mm"], r["뒤판_간격_mm"]); app.S[3].set(REP["최악_운전조건"]["xr"])
    app.S[4].set(REP["최악_운전조건"]["dz"]); app.S[5].set(REP["최악_운전조건"]["d_um"]); app.refresh()
    print("기준안", base, "→ 추천안(최악 조건)", app.out["left"].cget("text"), app.out["holes"].cget("text"))
    assert app.out["holes"].cget("text") == f"Ø{ai.HOLE_D} × {REP['추천_바닥판']['전체_구멍수']:,}개"
    app.preset(r["U"], r["앞판_간격_mm"], r["뒤판_간격_mm"]); [sc.set(v) for sc, v in zip(app.S[3:], (0.0, 0.1, 0.5))]; app.refresh()
    grab(root, os.path.join(HERE, "docs", "studio_tab2.png"))
    app.rib.set(True); app.refresh(); grab(root, os.path.join(HERE, "docs", "studio_tab2_rib.png"))
    with tempfile.TemporaryDirectory() as d:
        p = app.export(d); assert p.endswith("_rib6x40.stp"), p
        print(f"리브 포함 내보내기 확인: {os.path.basename(p)}")
    app.rib.set(False); app.refresh()
    with tempfile.TemporaryDirectory() as d:
        t = time.time(); p = app.export(d)
        assert os.path.getsize(p) > 0 and all(os.path.exists(p[:-4] + e) for e in (".csv", ".png"))
        print(f"내보내기 확인: {os.path.basename(p)} ({time.time() - t:.1f}초)")
    app.nb.select(2); root.update()
    grab(root, os.path.join(HERE, "docs", "studio_tab3.png"))
    print("capture: docs/studio_tab1.png, studio_tab2.png, studio_tab3.png\n자체 검사 통과")
    root.destroy()

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        root = tk.Tk(); Studio(root); root.mainloop()
