# -*- coding: utf-8 -*-
"""다른 EFEM에도 쓰는 바닥판 추천 프로그램 (가상 EFEM 1,000건으로 학습한 AI).
python src/any_efem.py --train      학습 → results/any_efem.pkl (데이터가 바뀌면 다시)
python src/any_efem.py              화면
python src/any_efem.py --selftest   검사 + docs/any_efem.png 캡처"""
import json, math, os, pickle, sys, threading, time, warnings
import numpy as np
import ai_generic as g
sys.stdout.reconfigure(encoding="utf-8") if sys.stdout else None
RES = g.ai.RES; PKL = os.path.join(RES, "any_efem.pkl"); LO, HI, KEYS = g.LO, g.HI, g.KEYS
OURS = dict(n_lp=3, D=.80, H=1.70, tower=1, margin=.03, cov=.668, yr=.5, U=.30, sf=.224, sr=.222, xr=0., logd=math.log10(.5))    # 우리 EFEM을 상자 치수로 근사

def fit_one(k, X, y):
    from sklearn.gaussian_process import GaussianProcessRegressor as GP
    from sklearn.gaussian_process.kernels import ConstantKernel as C, Matern, WhiteKernel
    from sklearn.model_selection import KFold
    warnings.filterwarnings("ignore"); m = GP(C(1) * Matern(np.ones(12), (1e-2, 1e3), nu=2.5) + WhiteKernel(.1), normalize_y=True).fit(X, y); P = np.zeros(len(X))
    for a, b in KFold(5, shuffle=True, random_state=0).split(X): P[b] = GP(m.kernel_, optimizer=None, normalize_y=True).fit(X[a], y[a]).predict(X[b])
    return {k: m, k + "_r2": float(1 - ((y - P) ** 2).sum() / ((y - y.mean()) ** 2).sum()), k + "_mae": float(np.abs(y - P).mean())}

def train():
    from joblib import Parallel, delayed
    q, n_all = g.load_rows(); X = (np.array([[r["inputs"][k] for k in KEYS] for r in q]) - LO) / (HI - LO)
    T = dict(sec=np.array([r["particles"]["mean_res_s"] for r in q]), left=np.log1p([100 - r["particles"]["exhaust_pct"] for r in q]), dp=np.log([r["flow"]["plate_dp_Pa_per_U2"] for r in q])); M = {"n": len(q), "n_all": n_all}
    for r in Parallel(n_jobs=3)(delayed(fit_one)(k, X, y) for k, y in T.items()): M.update(r)
    for k in T: print(k, "R2 %.3f MAE %.3f" % (M[k + "_r2"], M[k + "_mae"]))
    # 우리 EFEM 보정: 실제 형상으로 계산한 200건 중 10건만 씀 (a + b x 예측)
    R = [json.loads(l) for l in open(os.path.join(RES, "dataset.jsonl"), encoding="utf-8")]; Z = np.array([vec({**OURS, "U": r["inputs"]["U"], "sf": r["inputs"]["sf"], "sr": r["inputs"]["sr"],
                 "xr": min(.4, max(-.4, (.913 + r["inputs"]["xr"] - .789) / .539)), "logd": math.log10(r["inputs"]["d_um"])}) for r in R]); y = np.array([r["particles"]["mean_res_s"] for r in R])
    s = np.random.default_rng(0).permutation(200); p = M["sec"].predict(Z); M["fit"] = np.polyfit(p[s[:10]], y[s[:10]], 1).tolist(); e = np.polyval(M["fit"], p[s[10:]])
    M["fit_mae"] = float(np.abs(y[s[10:]] - e).mean()); print("우리 EFEM 10건 보정, 나머지 190건 MAE %.2f s" % M["fit_mae"]); pickle.dump(M, open(PKL, "wb"))

def vec(c): return (np.array([c[k] for k in KEYS], float) - LO) / (HI - LO)
def pitch(sig, d=10): return d * math.sqrt(math.pi / (2 * math.sqrt(3)) / sig)

def predict(M, cs, ours=False):
    X = np.array([vec(c) for c in cs]); U = np.array([c["U"] for c in cs]); s, e = M["sec"].predict(X, return_std=True)
    if ours: s, e = np.polyval(M["fit"], s), e * abs(M["fit"][0])
    return dict(sec=s, err=e, left=np.expm1(M["left"].predict(X)).clip(0), dp=np.exp(M["dp"].predict(X)) * U ** 2)

def recommend(M, c, lim):
    """풍속은 그대로 두고 앞·뒤 구멍 비율을 고름: 바닥판 압력손실 <= lim 인 것 중 로봇 위치 3곳에서 가장 느린 배출시간이 가장 짧은 것"""
    G = [(a, b) for a in np.arange(.10, .511, .02) for b in np.arange(.10, .511, .02)]; X = (-.4, 0, .4)
    p = predict(M, [{**c, "sf": a, "sr": b, "xr": x} for a, b in G for x in X]); w = p["sec"].reshape(-1, 3).max(1); w[p["dp"].reshape(-1, 3).max(1) > lim] = np.inf
    return G[int(w.argmin())] if np.isfinite(w.min()) else None

ROWS = [("로드포트 수 [대]", "n_lp", 2, 4, 1), ("깊이 [m]", "D", .6, 1., .01), ("높이 [m]", "H", 1.5, 2., .01), ("좌우 여유 [m]", "margin", .03, .25, .01), ("FFU가 덮는 비율", "cov", .55, .95, .01), ("로봇 앞뒤 위치 (0 앞 ~ 1 뒤)", "yr", .35, .65, .01),
        ("FFU 풍속 [m/s]", "U", .2, .45, .01), ("앞 바닥판 구멍 비율", "sf", .1, .51, .01), ("뒤 바닥판 구멍 비율", "sr", .1, .51, .01), ("로봇 좌우 위치 (−0.4 ~ 0.4)", "xr", -.4, .4, .05), ("먼지 크기 [µm]", "um", .1, 5., .1)]

def gui(selftest=False):
    import tkinter as tk
    from tkinter import ttk
    try: import ctypes; ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception: pass
    import matplotlib; matplotlib.use("TkAgg")
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    from matplotlib.patches import Rectangle
    matplotlib.rcParams.update({"font.family": "Malgun Gothic", "axes.unicode_minus": False})
    if not os.path.exists(PKL): train()
    M = pickle.load(open(PKL, "rb")); NAVY, TEAL, INK, SUB, BG = "#14305a", "#0e8a7d", "#1f2933", "#5f6b76", "#f5f7fb"; F = lambda n=10, w="normal": ("Malgun Gothic", n, w)
    root = tk.Tk(); root.title("다른 EFEM 바닥판 추천"); k = float(root.tk.call("tk", "scaling")) / 1.333; root.geometry(f"{min(int(1240 * k), root.winfo_screenwidth() - 40)}x{min(int(800 * k), root.winfo_screenheight() - 90)}"); root.configure(bg=BG)
    hd = tk.Frame(root, bg=NAVY); hd.pack(fill="x"); tk.Label(hd, text="다른 EFEM 바닥판 추천", font=F(17, "bold"), bg=NAVY, fg="white").pack(side="left", padx=(20, 12), pady=10)
    tk.Label(hd, text=f"가상 EFEM {M['n_all']:,}건 중 {M['n']}건 학습 · 배출시간 R² {M['sec_r2']:.2f}", font=F(10), bg=NAVY, fg="#b9c6da").pack(side="left", pady=(6, 0))
    L = tk.Frame(root, bg="white", padx=18, pady=10); L.pack(side="left", fill="y", padx=(12, 6), pady=12); Rr = tk.Frame(root, bg="white"); Rr.pack(side="left", fill="both", expand=True, padx=(6, 12), pady=12)
    V, busy, last = {}, [False], {}
    def head(t): tk.Label(L, text=t, font=F(12, "bold"), bg="white", fg=NAVY).pack(anchor="w", pady=(8, 2))
    tower = tk.IntVar(value=1)
    def cur(): c = {k: V[k].get() for k in V if k != "um"}; c["n_lp"] = int(round(c["n_lp"])); return {**c, "tower": tower.get(), "logd": math.log10(V["um"].get())}
    def ours(c): return c["tower"] == 1 and all(abs(c[kk] - OURS[kk]) < 6e-3 for kk in ("n_lp", "D", "H", "margin", "cov", "yr"))    # 치수가 같을 때만 보정
    for i, (t, key, lo, hi, st) in enumerate(ROWS):
        if i == 0: head("① EFEM 치수")
        if i == 6: ttk.Checkbutton(L, text="왼쪽 얼라이너 타워 있음", variable=tower, command=lambda: show()).pack(anchor="w"); head("② 운전 조건과 구멍")
        r = tk.Frame(L, bg="white"); r.pack(fill="x"); V[key] = tk.DoubleVar(value=.5 if key == "um" else OURS[key]); tk.Label(r, text=t, font=F(10), bg="white", fg=INK, width=24, anchor="w").pack(side="left")
        tk.Scale(r, variable=V[key], from_=lo, to=hi, resolution=st, orient="horizontal", length=int(190 * k), bg="white", highlightthickness=0, bd=0, font=F(9), troughcolor="#dfe5ef", sliderlength=int(16 * k),
                 command=lambda _v: show()).pack(side="right")
    lim = tk.DoubleVar(value=20.); r = tk.Frame(L, bg="white"); r.pack(fill="x", pady=(4, 0)); tk.Label(r, text="바닥판 압력손실 한도 [Pa]", font=F(10), bg="white", fg=INK).pack(side="left"); tk.Scale(r, variable=lim, from_=5, to=60, resolution=1, orient="horizontal", length=int(190 * k), bg="white", highlightthickness=0, bd=0, font=F(9), troughcolor="#dfe5ef").pack(side="right")
    b = tk.Frame(L, bg="white"); b.pack(fill="x", pady=(10, 0)); msg = tk.StringVar(value="치수를 바꾸면 바로 다시 예측합니다")
    def do_rec():
        q = recommend(M, cur(), lim.get())
        if q is None: msg.set("이 풍속에서는 압력손실 한도 안에 드는 구멍이 없습니다. 한도를 올리거나 풍속을 낮추세요"); return
        V["sf"].set(round(q[0], 2)); V["sr"].set(round(q[1], 2)); show(); msg.set(f"추천: Ø10 구멍, 앞 간격 {pitch(q[0]):.1f} mm / 뒤 간격 {pitch(q[1]):.1f} mm")
    def do_our():
        for kk in V: V[kk].set(.5 if kk == "um" else OURS[kk])
        tower.set(1); show(); msg.set("우리 EFEM: 실제 형상으로 계산한 10건으로 보정한 값입니다")
    def do_gpu():
        if busy[0]: return
        busy[0] = True; c = cur(); msg.set("GPU로 다시 계산하는 중입니다 (1~2분)"); res = {}; p = last["p"]["sec"][0]
        def work():
            try: import gen_efem; r, _ = gen_efem.run(c); res["t"] = f"GPU 재계산(상자로 단순화한 형상): 배출시간 {r['particles']['mean_res_s']:.1f}초, AI {p:.1f}초 · 안 빠진 먼지 {100 - r['particles']['exhaust_pct']:.1f}%" + ("" if abs(r["flow"]["mass_err_pct"]) <= 5 else " · 공기량 오차가 커서 믿기 어려움")
            except FloatingPointError: res["t"] = "이 치수에서는 GPU 계산이 발산해 확인하지 못했습니다"
            except RuntimeError as e: res["t"] = "로봇이 벽에 걸리는 배치입니다. 깊이나 로봇 위치를 바꿔 주세요" if "빈 자리" in str(e) else f"GPU 계산 실패: {e}"
            except Exception as e: res["t"] = f"GPU 계산 실패: {e}"
        def poll():
            if "t" in res: msg.set(res["t"]); busy[0] = False
            else: root.after(300, poll)
        threading.Thread(target=work, daemon=True).start(); poll()
    for t, f, col in (("구멍 추천", do_rec, TEAL), ("GPU로 확인", do_gpu, NAVY), ("우리 EFEM", do_our, "#5f6b76")): tk.Button(b, text=t, command=f, font=F(11, "bold"), bg=col, fg="white", bd=0, padx=14, pady=6, activebackground=col, activeforeground="white").pack(side="left", padx=(0, 8))
    tk.Label(L, textvariable=msg, font=F(10), bg="white", fg=TEAL, wraplength=int(400 * k), justify="left").pack(anchor="w", pady=(8, 0))
    card = tk.Frame(Rr, bg="white"); card.pack(fill="x", padx=16, pady=(14, 0)); big, small = {}, {}
    for j, (kk, t) in enumerate((("sec", "평균 배출시간"), ("left", "안 빠진 먼지 (순서 참고용)"), ("dp", "바닥판 압력손실"))):
        f = tk.Frame(card, bg="#eef3f8", padx=14, pady=8); f.grid(row=0, column=j, sticky="nsew", padx=(0, 10)); card.columnconfigure(j, weight=1, uniform="a"); tk.Label(f, text=t, font=F(10), bg="#eef3f8", fg=SUB).pack(anchor="w")
        big[kk] = tk.Label(f, font=F(20, "bold"), bg="#eef3f8", fg=NAVY); big[kk].pack(anchor="w"); small[kk] = tk.Label(f, font=F(9), bg="#eef3f8", fg=SUB); small[kk].pack(anchor="w")
    tk.Label(Rr, text="AI 예측은 상자로 단순화한 EFEM을 배운 결과입니다. 최종 설계는 실제 형상으로 GPU 계산을 해서 확인하세요.", font=F(9), bg="white", fg=SUB).pack(side="bottom", anchor="w", padx=16, pady=(0, 10))
    fig = Figure(figsize=(6, 4), facecolor="white"); ax = fig.subplots(); fig.subplots_adjust(0.02, .03, .98, .93); cv = FigureCanvasTkAgg(fig, Rr); cv.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=8)
    def show(*_):
        if "um" not in V: return                                 # 화면을 만드는 중
        c = cur(); p = predict(M, [c], ours(c)); last.update(c=c, p=p); big["sec"].config(text=f"{p['sec'][0]:.1f}초"); small["sec"].config(text=f"예측 불확실도 ±{p['err'][0]:.1f}초" + (" · 우리 EFEM 보정" if ours(c) else " · 보정 전"))
        big["left"].config(text=f"{p['left'][0]:.1f}%"); small["left"].config(text=f"R² {M['left_r2']:.2f} (로그값 기준)"); big["dp"].config(text=f"{p['dp'][0]:.1f} Pa"); small["dp"].config(text=f"앞 간격 {pitch(c['sf']):.1f} / 뒤 {pitch(c['sr']):.1f} mm (Ø10)")
        W = c["n_lp"] * .526 + 2 * c["margin"]; D = c["D"]; tw = .5 * c["tower"]; ax.clear(); R_ = lambda x, y, w, h, **kw: ax.add_patch(Rectangle((x, y), w, h, **kw))       # 위에서 본 배치
        R_(0, 0, W, D, fc="white", ec=NAVY, lw=2); xc = W / 2 + c["xr"] * (W / 2 - .25); fy = min(.30, .38 * D)
        if tw: R_(-tw, 0, tw, D, fc="#e4e8ee", ec=NAVY, lw=1.5); ax.text(-tw / 2, D / 2, "얼라이너\n타워", ha="center", va="center", color=SUB, fontsize=9)
        for (y0, y1), s_, n_ in (((.06, fy), c["sf"], "앞"), ((D - .27, D - .06), c["sr"], "뒤")):
            R_(c["margin"], y0, W - 2 * c["margin"], y1 - y0, fc=TEAL, alpha=.12 + .8 * s_, ec=TEAL); ax.text(c["margin"] + .03, (y0 + y1) / 2, f"{n_} 바닥판 {s_ * 100:.0f}% 열림", va="center", color=INK, fontsize=10)
        for i in range(c["n_lp"]): R_(c["margin"] + .526 * i + .05, -.36, .426, .34, fc="#dfe5ef", ec=SUB); ax.text(c["margin"] + .526 * (i + .5), -.19, f"로드포트 {i + 1}", ha="center", va="center", fontsize=9, color=INK)
        yr = c["yr"] * D; R_(xc - .14, yr - .14, .28, .28, fc=NAVY, ec="none"); ax.text(xc, yr, "로봇", ha="center", va="center", color="white", fontsize=9)
        ax.set_xlim(-tw - .12, W + .12); ax.set_ylim(-.42, D + .08); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(f"위에서 본 배치 · 폭 {W + tw:.2f} m × 깊이 {D:.2f} m × 높이 {c['H']:.2f} m", loc="left", fontsize=11, color=NAVY, fontweight="bold"); cv.draw_idle()
    do_our()
    if not selftest: root.mainloop(); return
    from PIL import ImageGrab
    def snap(n): root.attributes("-topmost", True); root.update(); time.sleep(.6); root.update(); x, y = root.winfo_rootx(), root.winfo_rooty(); ImageGrab.grab((x, y, x + root.winfo_width(), y + root.winfo_height())).save(os.path.join(g.ai.RES, "..", "docs", n))
    snap("any_efem_ours.png"); assert ours(cur()); a = last["p"]["sec"][0]
    for kk, v in dict(n_lp=4, D=.9, H=1.9, margin=.1, U=.36).items(): V[kk].set(v)
    show(); root.update(); assert not ours(cur()); before = max(predict(M, [{**cur(), "xr": x} for x in (-.4, 0, .4)])["sec"]); do_rec(); c = cur(); after = max(predict(M, [{**c, "xr": x} for x in (-.4, 0, .4)])["sec"])
    assert after <= before and last["p"]["dp"][0] <= lim.get() * 1.03, (before, after, last["p"]["dp"]); snap("any_efem.png"); print("검사 통과: 우리 EFEM %.2f초, 4포트 추천 전 %.2f → 후 %.2f초, 구멍 앞 %.2f 뒤 %.2f, %.1f Pa" % (a, before, after, c["sf"], c["sr"], last["p"]["dp"][0]))
    do_gpu(); t = time.time()
    while busy[0] and time.time() - t < 150: root.update(); time.sleep(.05)
    print("GPU 확인 버튼:", msg.get(), f"{time.time() - t:.0f}s"); assert not busy[0]; root.destroy()

if __name__ == "__main__":
    train() if "--train" in sys.argv else gui("--selftest" in sys.argv)
