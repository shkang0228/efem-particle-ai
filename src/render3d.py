# -*- coding: utf-8 -*-
"""3D 해석 그림: EFEM 형상(GPU 격자) + FFU 바람 흐름선(풍속 색) + 먼지 발생원 경로 + 타공 바닥판, 개선 전/후 -> docs/3d_*.png
입력: results/fields/{기준안,AI 추천안}.npz (snow.py --bake 결과, 2 cm 격자)
shortcut: 먼지 경로는 기류를 따라가는 흐름선(0.5 µm 이하는 침강이 작아 거의 같음), 큰 입자 경로가 필요하면 sim.track 궤적으로 교체"""
import json, os
import numpy as np
import pyvista as pv
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import floor_plate as fp
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FD = os.path.join(HERE, "results", "fields")   # HERE = 저장소 맨 위
plt.rcParams["font.family"] = "Malgun Gothic"
PLANS = {"기준안": (20.0, 20.0), "AI 추천안": (15.5, 28.5)}       # 앞·뒤 구멍 간격 [mm], Ø10
REP = json.load(open(os.path.join(HERE, "results", "ai_report.json"), encoding="utf-8"))["재확인"]
N = 120000; LEFT = {"기준안": np.mean([x["시뮬"]["안빠진먼지"] for x in REP["기준안"]]), "AI 추천안": np.mean([x["시뮬"]["안빠진먼지"] for x in REP["추천안"]])}

def scene(nm, size=(1600, 1150)):
    d = np.load(os.path.join(FD, f"{nm}.npz"))
    u, solid, ffu, lo, dx = d["u"], d["solid"].copy(), d["ffu"], d["lo"], float(d["dx"])
    nx, ny, nz = solid.shape
    yc = lo[1] + (np.arange(ny) + 0.5) * dx
    shell = np.zeros_like(solid)                                  # 바깥 벽·천장·바닥·앞판은 안 그림(안이 보이게)
    shell[[0, -1]] = shell[:, [0, -1]] = shell[:, :, [0, -1]] = True; shell[:, yc < 0.0] = True
    g = pv.ImageData(dimensions=(nx + 1, ny + 1, nz + 1), spacing=(dx,) * 3, origin=tuple(lo))
    g.cell_data["s"] = (solid & ~shell).ravel(order="F").astype(np.uint8)
    parts = g.threshold(0.5, scalars="s").extract_surface(algorithm="dataset_surface")
    f = pv.ImageData(dimensions=(nx, ny, nz), spacing=(dx,) * 3, origin=tuple(lo + dx / 2))
    f.point_data["v"] = u.reshape(3, -1, order="F").T
    f.point_data["풍속"] = np.linalg.norm(f.point_data["v"], axis=1)
    f.set_active_vectors("v")
    ix, iy = np.nonzero(ffu)                                      # FFU 필터 바로 아래에서 바람 출발
    sel = (ix % 6 == 0) & (iy % 6 == 0)
    seeds = pv.PolyData(np.c_[lo[0] + (ix[sel] + 0.5) * dx, lo[1] + (iy[sel] + 0.5) * dx, np.full(sel.sum(), lo[2] + (nz - 2.5) * dx)])
    air = f.streamlines_from_source(seeds, vectors="v", max_length=6.0, integration_direction="forward", initial_step_length=0.5, max_steps=4000)
    src = d["src"][np.random.default_rng(0).choice(len(d["src"]), 160, replace=False)]
    dust = f.streamlines_from_source(pv.PolyData(src.astype(float)), vectors="v", max_length=4.0, integration_direction="forward", initial_step_length=0.5, max_steps=3000)
    p = pv.Plotter(off_screen=True, window_size=size); p.set_background("white")
    p.add_mesh(parts, color="#9aa5b8", opacity=0.35, smooth_shading=False)
    p.add_mesh(air.tube(radius=0.003), scalars="풍속", cmap="turbo", clim=(0, 0.6), show_scalar_bar=False, opacity=0.6)
    p.add_mesh(dust.tube(radius=0.0055), color="#e0218a")
    p.add_points(src, color="#b0006b", point_size=9, render_points_as_spheres=True)
    pf, pr = PLANS[nm]; r = fp.design(d=10, p=pf, rear=(10, pr)); z = 0.1095 + 0.003
    for q, pl in zip(fp.PLATES, r["plates"]):                    # 바닥판: 판 + 구멍 점
        o = np.array(q["outline"]) / 1000
        p.add_mesh(pv.Box(bounds=(o[:, 0].min(), o[:, 0].max(), o[:, 1].min(), o[:, 1].max(), z - 0.003, z)), color="#13897A" if "추천" in nm else "#6b7686", opacity=0.55)
        c = np.vstack([w["centers"] for w in pl["wins"] if len(w["centers"])]) / 1000
        p.add_points(np.c_[c, np.full(len(c), z + 0.001)], color="#0b1020", point_size=3)
    p.camera_position = [(lo[0] + 3.6, lo[1] - 3.4, lo[2] + 3.0), (0.5, 0.35, 0.85), (0, 0, 1)]
    p.camera.zoom(1.2)
    img = p.screenshot(return_img=True); p.close()
    return img, float(d["exhaust"]), float(d["U"])

def main():
    out = {nm: scene(nm) for nm in PLANS}
    fig, axs = plt.subplots(1, 2, figsize=(16, 6.6), dpi=150)
    for ax, (nm, (img, ex, U)) in zip(axs, out.items()):
        ax.imshow(img); ax.axis("off")
        pf, pr = PLANS[nm]; good = "추천" in nm
        ax.set_title(f"{'개선 후 · ' if good else '개선 전 · '}{nm}   FFU {U:.2f} m/s · 바닥판 Ø10 앞 {pf:g} / 뒤 {pr:g} mm\n"
                     f"6조건 평균 안 빠진 먼지 {LEFT[nm] * N / 100:,.0f}개 / 120,000개 ({LEFT[nm]:.1f}%)",
                     fontsize=13, fontweight="bold", color="#13897A" if good else "#4A5568", loc="left")
        Image = __import__("PIL.Image", fromlist=["Image"]); Image.fromarray(img).save(os.path.join(HERE, "docs", f"3d_{'after' if good else 'before'}.png"))
    sm = plt.cm.ScalarMappable(cmap="turbo", norm=plt.Normalize(0, 0.6))
    cb = fig.colorbar(sm, ax=axs, orientation="horizontal", fraction=0.035, pad=0.02, aspect=60); cb.set_label("바람 흐름선 색 = 풍속 [m/s]")
    fig.text(0.01, 0.015, "회색 반투명 = EFEM 부품(GPU 2 cm 격자) · 자홍 = 로봇·로드포트 먼지 발생원과 경로 · 바닥 판 = 타공 바닥판(검은 점 = 구멍) · 앞면 벽은 안이 보이게 숨김",
             fontsize=9, color="#718096")
    fig.suptitle("EFEM 3D 기류·먼지 경로: 개선 전 vs AI 추천 바닥판", fontsize=16, fontweight="bold", x=0.01, ha="left", color="#1F2A44")
    fig.savefig(os.path.join(HERE, "docs", "3d_compare.png"), bbox_inches="tight")
    print("saved docs/3d_compare.png, 3d_before.png, 3d_after.png")

if __name__ == "__main__":
    main()
