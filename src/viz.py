# -*- coding: utf-8 -*-
"""그림: 형상 단면, 기류 속도 단면 + 입자 경로. python viz.py [--U 0.3 --phi 0.5 --xr 0 --dz 0]"""
import argparse, os
import numpy as np
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sim

import logging; logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
from matplotlib import font_manager as _fm
for _f in ("C:/Windows/Fonts/malgun.ttf", "/usr/share/fonts/truetype/nanum/NanumGothic.ttf", "/usr/share/fonts/truetype/nanum/NanumSquare_acR.ttf"):
    if os.path.exists(_f):
        _fm.fontManager.addfont(_f); plt.rcParams["font.family"] = _fm.FontProperties(fname=_f).get_name(); break
plt.rcParams["axes.unicode_minus"] = False
OUT = os.path.join(sim.HERE, "results", "figs")

def ext(ax_a, ax_b):
    lim = {"x": (sim.X0, sim.X1), "y": (sim.Y0, sim.Y1), "z": (sim.Z0, sim.Z1)}
    return [*lim[ax_a], *lim[ax_b]]

def main(U, phi, xr, dz, tracks=True, sigma=None):
    os.makedirs(OUT, exist_ok=True)
    r = sim.run_case(U, None if sigma else phi, xr, dz, 0.5, n_each=3000, keep=True, sigma=sigma)
    g, u = r["_g"], r["_u"].cpu().numpy()
    solid = g["solid"].cpu().numpy()
    spd = np.linalg.norm(u, axis=0)
    wc = g["wafer"][0]
    j = int((wc[1] - sim.Y0) / sim.DX)                    # 로봇·웨이퍼 지나는 앞뒤 위치
    k = int((wc[2] - sim.Z0) / sim.DX)                    # 웨이퍼 높이
    fig, axs = plt.subplots(1, 2, figsize=(16, 6.5), gridspec_kw=dict(width_ratios=[2.1, 1]))
    for ax, sl, s2, lab, e in (
        (axs[0], spd[:, j, :].T, solid[:, j, :].T, f"정면 단면 y={wc[1]:.2f} m (로봇 웨이퍼 지남)", ext("x", "z")),
        (axs[1], spd[int((sim.LPM_X[1] - sim.X0) / sim.DX), :, :].T, solid[int((sim.LPM_X[1] - sim.X0) / sim.DX), :, :].T,
         f"옆 단면 x={sim.LPM_X[1]:.2f} m (2번 로드포트)", ext("y", "z"))):
        im = ax.imshow(np.ma.masked_where(s2, sl), origin="lower", extent=e, cmap="viridis", vmin=0, vmax=U * 1.6)
        ax.imshow(np.ma.masked_where(~s2, s2), origin="lower", extent=e, cmap="Greys", vmin=0, vmax=1.4, alpha=0.9)
        ax.set_title(lab); ax.set_aspect("equal")
    axs[0].set_xlabel("x [m]"); axs[0].set_ylabel("z [m]"); axs[1].set_xlabel("y [m] (0 = 로드포트 면)")
    fig.colorbar(im, ax=axs, label="풍속 [m/s]", shrink=0.8)
    if tracks:                                             # 입자 몇 개 경로(정면 투영)
        dev = r["_u"].device
        field = torch.cat([r["_u"], r["_nut"].unsqueeze(0)])
        rng = torch.Generator().manual_seed(1)
        p, sid, names, _ = sim.emit(g["src"], 40, g["solid"], rng, dev)
        col = plt.cm.tab10(np.arange(len(names)))
        path = [p.cpu().numpy()]
        for _ in range(int(15 / 0.02)):
            s = sim.sample(field, p)
            q = p + s[:, :3] * 0.02
            hit = sim.in_solid(q, g["solid"]); q[hit] = p[hit]
            p = q; path.append(p.cpu().numpy())
        path = np.array(path); sidn = sid.cpu().numpy()
        for m in range(path.shape[1]):
            axs[0].plot(path[:, m, 0], path[:, m, 2], lw=0.6, color=col[sidn[m]], alpha=0.8)
        for kk, nm in enumerate(names):
            axs[0].plot([], [], color=col[kk], label=nm)
        axs[0].legend(loc="upper right", fontsize=7)
    pp = r["particles"]
    fig.suptitle(f"FFU {U} m/s · " + (f"바닥판 구멍 비율 앞 {sigma[0]:.2f}·뒤 {sigma[1]:.2f}" if sigma else f"바닥 타공 {phi*100:.0f}%") + f" · 로봇 x+{xr:.2f} m, z+{dz:.2f} m  →  "
                 f"웨이퍼 {pp['wafer_ppm']:.2f} ppm, FOUP {sum(pp['foup_by_port_ppm']):.0f} ppm, 배기 {pp['exhaust_pct']:.1f}%")
    fn = os.path.join(OUT, f"flow_U{U}_" + (f"plate{sigma[0]:.2f}_{sigma[1]:.2f}" if sigma else f"phi{phi}") + f"_xr{xr}_dz{dz}.png")
    fig.savefig(fn, dpi=130, bbox_inches="tight"); plt.close(fig)
    print("저장:", fn)
    return fn

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--U", type=float, default=0.3); ap.add_argument("--phi", type=float, default=0.5)
    ap.add_argument("--xr", type=float, default=0.0); ap.add_argument("--dz", type=float, default=0.0); ap.add_argument("--sigma", type=float, nargs=2)
    a = ap.parse_args()
    main(a.U, a.phi, a.xr, a.dz, sigma=a.sigma)
