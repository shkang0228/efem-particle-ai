"""EFEM 바닥판 6장 타공 설계: python floor_plate.py --sigma 0.4 [--d 10 --p 15] | --selftest  → output_floor/"""
import argparse, csv, json, math, os
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 저장소 맨 위 (코드는 src/)
OUT = os.path.join(HERE, "output_floor")
PLATES = json.load(open(os.path.join(HERE, "data", "floor_plates.json"), encoding="utf-8"))["plates"]
T = PLATES[0]["t"]
DS = (6, 8, 10, 12, 15)
S3 = math.sqrt(3)
RIB_MIN_SPAN = 200      # 판 앞뒤 폭이 이보다 좁으면 리브 없음 (B1b 154 mm)
RIB_END = 24            # 리브 끝 = 판 윤곽 x 끝에서 안쪽 24 mm. shortcut: 팀 보강안 L451/L476 에 맞춘 값, 실제 각관 옆면 좌표로 바꾸면 정확
RIB_GAP = 2             # 리브 면과 구멍 가장자리 사이 최소 간격 [mm]

def ratio(d, p):
    return math.pi / (2 * S3) * (d / p) ** 2

def pick(sigma=None, d=None, p=None):
    """제작 규칙: 구멍 지름 >= 판 두께, 구멍 사이 살 >= 판 두께. 일반적 경험칙(출처 미확인), 타공 업체 확인 필요."""
    if sigma is None and (d is None or p is None):
        raise ValueError("sigma 를 주거나 d 와 p 를 둘 다 줘야 합니다")
    if sigma is not None and p is not None:
        raise ValueError("sigma 와 p 는 같이 줄 수 없습니다")
    if d is not None and d < T:
        raise ValueError(f"구멍 지름 {d} < 판 두께 {T} mm")
    if p is not None:
        if p - d < T:
            raise ValueError(f"구멍 사이 살 {p - d:g} < 판 두께 {T} mm")
        return d, p
    c = [(dd, pp / 2) for dd in ((d,) if d else DS) for pp in range(math.ceil(2 * (dd + T)), int(20 * dd) + 1)]
    top = max(ratio(*q) for q in c)
    if not 0 < sigma <= top + 1e-3:
        raise ValueError(f"sigma {sigma} 는 만들 수 없음 (0 < sigma <= {top:.3f})")
    # 같은 비율(예: 8/12, 10/15)이 여럿이면 구멍 수가 적은 큰 지름
    d, p = min(c, key=lambda q: (round(abs(ratio(*q) - sigma), 6), -q[0]))
    if abs(ratio(d, p) - sigma) > 0.05 * sigma:
        raise ValueError(f"sigma {sigma} 와 5% 안으로 맞는 d/p 없음 (가장 가까운 값 {ratio(d, p):.4f})")
    return d, p

def fill(U, V, p):
    """U x V (중심이 놓일 수 있는 범위) 가운데에 줄이 U 방향인 엇갈림 배열."""
    if U < 0 or V < 0:
        return np.empty((0, 2))
    e = 1e-9
    rows = int(V / (p * S3 / 2) + e) + 1
    pts = [(k % 2 * p / 2 + i * p, k * p * S3 / 2) for k in range(rows) for i in range(int((U - k % 2 * p / 2) / p + 1 + e))]
    pts = np.array(pts)
    return pts + (np.array([U, V]) - pts.max(0)) / 2

def ribs_for(q, rib):
    """판 아래 경간 가운데 평강 리브 1개(판 x 방향). rib=(두께, 높이) mm. 좁은 판은 None."""
    o = np.array(q["outline"])
    if rib is None or np.ptp(o[:, 1]) < RIB_MIN_SPAN:
        return None
    return dict(x0=float(o[:, 0].min() + RIB_END), x1=float(o[:, 0].max() - RIB_END), y=round(float(o[:, 1].min() + o[:, 1].max()) / 2 * 2) / 2,
                t=rib[0], h=rib[1], z_top=q["z0"], span_before=float(np.ptp(o[:, 1])), span_after=float(np.ptp(o[:, 1])) / 2)

def design(sigma=None, d=None, p=None, rear=None, rib=None):
    """rear=(d, p) 를 주면 뒤 바닥판(B?b)만 그 치수로, 나머지는 앞 바닥판 치수. rib=(t, h) 면 판 아래 보강 리브 + 리브 위 구멍 줄 뺌."""
    d, p = pick(sigma, d, p)
    fr, re_, plates = (d, p), pick(None, *rear) if rear else (d, p), []
    for q in PLATES:
        d, p = fr if q["name"].endswith("a") else re_
        hole, wins, rb = math.pi * d * d / 4, [], ribs_for(q, rib)
        for x0, y0, x1, y1 in q["windows"]:
            m = (d + T) / 2                      # 창끼리 맞닿아도 살 >= t 가 되게 T/2 더 안쪽
            U, V = x1 - x0 - 2 * m, y1 - y0 - 2 * m
            a, b = fill(U, V, p), fill(V, U, p)[:, ::-1]
            c, way = (a, "X") if len(a) >= len(b) else (b, "Y")
            if rb:                               # 리브 위는 용접·지지면이라 구멍 없음
                c = c[np.abs(c[:, 1] + y0 + m - rb["y"]) >= rb["t"] / 2 + d / 2 + RIB_GAP]
            wins.append(dict(window=[x0, y0, x1, y1], row_dir=way, centers=c + [x0 + m, y0 + m]))
        n = sum(len(w["centers"]) for w in wins)
        plates.append(dict(name=q["name"], d=d, p=p, n=n, open_mm2=n * hole, wins=wins, rib=rb,
                           window_mm2=sum((w[2] - w[0]) * (w[3] - w[1]) for w in q["windows"])))
    A, W = (sum(r[k] for r in plates) / 1e6 for k in ("open_mm2", "window_mm2"))
    sw = [sum(r["open_mm2"] for r in plates if r["name"][-1] == k) / sum(r["window_mm2"] for r in plates if r["name"][-1] == k) for k in "ab"]
    d, p = fr
    # sigma = 배열 자체 비율, sigma_window = 창 가장자리 손실까지 넣은 실제 비율
    return dict(d=d, p=p, rear=re_, rib=rib, n_rib=sum(1 for r in plates if r["rib"]), sf=sw[0], sr=sw[1], sigma=ratio(d, p), sigma_window=A / W, n=sum(r["n"] for r in plates),
                open_m2=A, window_m2=W, plates=plates)

def write_csv(r, path):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow("판 창 창x0 창y0 창x1 창y1 구멍지름d 간격p 줄방향 줄간격 첫구멍x 첫구멍y 구멍수 열린면적_mm2".split())
        for q in r["plates"]:
            for i, v in enumerate(q["wins"], 1):
                c = v["centers"]
                x, y = c[0].round(2) if len(c) else ("", "")
                w.writerow([q["name"], i, *v["window"], q["d"], q["p"], v["row_dir"], round(q["p"] * S3 / 2, 3),
                            x, y, len(c), round(len(c) * math.pi * q["d"] ** 2 / 4, 1)])
        w.writerow(["합계"] + [""] * 11 + [r["n"], round(r["open_m2"] * 1e6, 1)])
        if r["n_rib"]:
            w.writerow([]); w.writerow("판 리브 재질 두께 높이 길이 x0 x1 y 윗면z 경간_전 경간_후".split())
            for q in r["plates"]:
                if q["rib"]:
                    b = q["rib"]
                    w.writerow([q["name"], f"FB {b['t']:g}x{b['h']:g}", "SS400", b["t"], b["h"], round(b["x1"] - b["x0"], 1), b["x0"], b["x1"], b["y"], b["z_top"],
                                round(b["span_before"]), round(b["span_after"])])

def write_png(r, path):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import EllipseCollection
    from matplotlib.patches import Polygon, Rectangle
    plt.rcParams["font.family"] = "Malgun Gothic"
    fig, ax = plt.subplots(figsize=(18, 10.5))
    circles = lambda c, d, **k: ax.add_collection(EllipseCollection(d, d, 0, units="xy", offsets=c, transOffset=ax.transData, **k))
    for i, (q, s) in enumerate(zip(PLATES, r["plates"])):
        L = lambda t: t if i == 0 else None
        o = np.array(q["outline"])
        ax.add_patch(Polygon(o, fc="#eef1f4", ec="black", lw=1.2, label=L("판 윤곽")))
        for w in s["wins"]:
            x0, y0, x1, y1 = w["window"]
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="#d03b3b", lw=1, label=L("뚫어도 되는 창")))
            circles(w["centers"], s["d"], fc="white", ec="#2a5fa8", lw=0.5)
        circles(q["bolts"], 10.4, fc="black", ec="black")
        if s["rib"]:
            b = s["rib"]
            ax.add_patch(Rectangle((b["x0"], b["y"] - b["t"] / 2), b["x1"] - b["x0"], b["t"], fc="#e8730c", ec="none", zorder=5, label=L("보강 리브(판 아래)") if i == 0 else None))
            ax.text((b["x0"] + b["x1"]) / 2, b["y"] + 6, f"리브 FB {b['t']:g}×{b['h']:g}  L{b['x1'] - b['x0']:g}", ha="center", fontsize=10, color="#e8730c", fontweight="bold", zorder=6,
                    bbox=dict(fc="white", ec="none", alpha=0.85, pad=1))
        front = o[:, 1].min() < 300
        ax.text(o[:, 0].mean(), 312 if front else 788, f"{q['name']}   구멍 {s['n']}개, 열린 면적 {s['open_mm2'] / 100:.0f} cm²",
                ha="center", va="bottom", fontsize=13)
    ax.scatter([], [], fc="white", ec="#2a5fa8", label="타공 구멍"); ax.scatter([], [], c="black", label="고정 볼트 M5")
    ax.set(xlim=(0, 1578), ylim=(20, 830), aspect="equal", xlabel="x [mm]", ylabel="y [mm]  (아래쪽 = 로드포트 쪽)")
    ax.set_title(f"바닥판 타공 배치(60° 엇갈림): 앞 Ø{r['d']:g} 간격 {r['p']:g} mm, 뒤 Ø{r['rear'][0]:g} 간격 {r['rear'][1]:g} mm, "
                 f"구멍 {r['n']}개, 열린 면적 {r['open_m2']:.4f} m² (창 {r['window_m2']:.4f} m²)"
                 + (f"\n보강 리브 FB {r['rib'][0]:g}×{r['rib'][1]:g} (SS400) {r['n_rib']}개: 판 경간 절반, 리브 위 구멍 줄 뺌" if r["n_rib"] else ""), fontsize=14)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=4, frameon=False, fontsize=12)
    fig.savefig(path, dpi=130, bbox_inches="tight"); plt.close(fig)

def write_step(r, path):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeWire
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCone, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
    from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pln, gp_Pnt, gp_Vec
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopTools import TopTools_ListOfShape
    from OCP.XCAFDoc import XCAFDoc_DocumentTool
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    for q, s in zip(PLATES, r["plates"]):
        z = q["z0"]
        poly = BRepBuilderAPI_MakePolygon()
        o = q["outline"]
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, o[1:] + o[:1])) < 0:
            o = o[::-1]                          # 바깥은 반시계, 구멍은 시계 방향이어야 바른 면
        for x, y in o:
            poly.Add(gp_Pnt(x, y, z))
        poly.Close()
        face = BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(0, 0, z), gp_Dir(0, 0, 1)), poly.Wire())
        for w in s["wins"]:
            for x, y in w["centers"]:
                c = gp_Circ(gp_Ax2(gp_Pnt(float(x), float(y), z), gp_Dir(0, 0, -1)), s["d"] / 2)
                face.Add(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(c).Edge()).Wire())
        body, cut = TopTools_ListOfShape(), TopTools_ListOfShape()
        body.Append(BRepPrimAPI_MakePrism(face.Face(), gp_Vec(0, 0, q["t"])).Shape())
        for x, y in q["bolts"]:                  # 원본 접시 볼트 자리: 아래 Ø5.5, 윗면 Ø10.38, 90°
            cut.Append(BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, z - 1), gp_Dir(0, 0, 1)), 2.75, q["t"] + 2).Shape())
            cut.Append(BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(x, y, z + q["t"] - 2.44), gp_Dir(0, 0, 1)), 2.75, 5.19, 2.44).Shape())
        op = BRepAlgoAPI_Cut(); op.SetArguments(body); op.SetTools(cut); op.Build()
        if not op.IsDone():
            raise RuntimeError(f"{q['name']} 볼트 구멍 불리언 실패")
        TDataStd_Name.Set_s(tool.AddShape(op.Shape(), False), TCollection_ExtendedString(f"FLOOR_{q['name']}_PERF"))
        if s["rib"]:
            b = s["rib"]
            box = BRepPrimAPI_MakeBox(gp_Pnt(b["x0"], b["y"] - b["t"] / 2, b["z_top"] - b["h"]), b["x1"] - b["x0"], b["t"], b["h"]).Shape()
            TDataStd_Name.Set_s(tool.AddShape(box, False), TCollection_ExtendedString(f"FLOOR_{q['name']}_RIB_FB{b['t']:g}x{b['h']:g}_SS400"))
    wr = STEPCAFControl_Writer()
    if not wr.Transfer(doc) or int(wr.Write(path)) != 1:
        raise RuntimeError("STEP 쓰기 실패: " + path)

def check(r, path):
    """STEP 을 다시 읽어 판마다 뚫린 부피와 구멍 수 계산을 비교."""
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    rd = STEPControl_Reader()
    assert int(rd.ReadFile(path)) == 1
    rd.TransferRoots()
    ex, got, ribs = TopExp_Explorer(rd.OneShape(), TopAbs_SOLID), {}, []
    while ex.More():
        g = GProp_GProps(); BRepGProp.VolumeProperties_s(ex.Current(), g); c = g.CentreOfMass()
        assert BRepCheck_Analyzer(ex.Current()).IsValid()
        if c.Z() < PLATES[0]["z0"]:              # 판 아래 = 리브
            ribs.append(g.Mass()); ex.Next(); continue
        i = min(range(6), key=lambda i: math.dist((c.X(), c.Y()), np.mean([[w[0] + w[2], w[1] + w[3]] for w in PLATES[i]["windows"]], 0) / 2))
        assert i not in got
        got[i] = g.Mass(); ex.Next()
    assert len(got) == 6
    want_rib = [b["t"] * b["h"] * (b["x1"] - b["x0"]) for b in (q["rib"] for q in r["plates"]) if b]
    assert sorted(round(v) for v in ribs) == sorted(round(v) for v in want_rib), (ribs, want_rib)
    if ribs:
        print(f"리브 {len(ribs)}개 부피 확인")
    for i, (q, s) in enumerate(zip(PLATES, r["plates"])):
        want = s["open_mm2"] * q["t"]            # 원본 CAD 부피 - 새 부피
        err = (q["vol_mm3"] - got[i]) / want - 1
        print(f"{q['name']}: 구멍 {s['n']}, 새 판 {got[i] / 1000:.2f} cm3, 뚫린 부피 오차 {err * 100:+.3f} %")
        assert abs(err) < 0.005

def selftest():
    from scipy.spatial import cKDTree
    for kw in (dict(sigma=0.4), dict(sigma=0.4, d=6), dict(sigma=0.62), dict(sigma=0.05), dict(d=10, p=14)):
        r = design(**kw)
        assert r["d"] >= T and r["p"] - r["d"] >= T
        for q, s in zip(PLATES, r["plates"]):
            c = np.vstack([w["centers"] for w in s["wins"]])
            assert len(c) == s["n"] > 0 and cKDTree(c).query(c, k=2)[0][:, 1].min() >= r["d"] + T - 1e-6
            for w in s["wins"]:
                lo, hi = w["centers"].min(0) - r["d"] / 2, w["centers"].max(0) + r["d"] / 2
                assert (lo >= w["window"][:2]).all() and (hi <= w["window"][2:]).all()
        assert abs(r["sigma_window"] / r["sigma"] - 1) < 0.2, r["sigma_window"]   # 가장자리 효과 (성기면 +, 촘촘하면 -)
    r = design(d=10, p=13, rear=(10, 20))
    assert r["sf"] > r["sr"] and {(q["d"], q["p"]) for q in r["plates"]} == {(10, 13), (10, 20)}
    for bad in (dict(sigma=0.7), dict(sigma=0), dict(sigma=0.5, d=6), dict(d=2, p=10), dict(d=10, p=12), dict()):
        try:
            design(**bad)
        except ValueError as e:
            print("오류 확인:", e)
        else:
            raise AssertionError(f"{bad} 가 통과됨")
    r0, r1 = design(d=8, p=11), design(d=8, p=11, rib=(6, 40))
    assert r1["n_rib"] == 5 and r1["n"] < r0["n"]                              # B1b(폭 154)만 리브 없음
    for q in r1["plates"]:
        if q["rib"]:
            c = np.vstack([w["centers"] for w in q["wins"]])
            assert (np.abs(c[:, 1] - q["rib"]["y"]) >= q["rib"]["t"] / 2 + q["d"] / 2 + RIB_GAP - 1e-9).all()
    print(f"리브 확인: 구멍 {r0['n']} -> {r1['n']}, 리브 {r1['n_rib']}개")
    for kw in (dict(sigma=0.4), dict(d=10, p=13, rear=(10, 20)), dict(d=10, p=15.5, rear=(10, 28.5), rib=(6, 40))):
        r, f = design(**kw), os.path.join(OUT, "_selftest.stp")
        write_step(r, f); check(r, f); os.remove(f)
    print("자체 검사 통과")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k in ("sigma", "d", "p"):
        ap.add_argument("--" + k, type=float)
    ap.add_argument("--rear", type=float, nargs=2, metavar=("지름", "간격"), help="뒤 바닥판만 다른 치수")
    ap.add_argument("--rib", type=float, nargs=2, metavar=("두께", "높이"), help="판 아래 보강 평강 리브, 예: --rib 6 40")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.selftest:
        selftest()
    else:
        try:
            r = design(a.sigma, a.d, a.p, a.rear, a.rib)
        except ValueError as e:
            ap.error(str(e))
        base = os.path.join(OUT, f"floor_d{r['d']:g}_p{r['p']:g}" + (f"_rear_d{r['rear'][0]:g}_p{r['rear'][1]:g}" if a.rear else "") + (f"_rib{a.rib[0]:g}x{a.rib[1]:g}" if a.rib else ""))
        write_csv(r, base + ".csv"); write_png(r, base + ".png"); write_step(r, base + ".stp"); check(r, base + ".stp")
        print({k: v for k, v in r.items() if k != "plates"}, base + ".csv/.png/.stp", sep="\n")
