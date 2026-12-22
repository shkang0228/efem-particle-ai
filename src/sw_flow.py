# -*- coding: utf-8 -*-
"""SOLIDWORKS Flow Simulation 자동 실행 (공식 API). SOLIDWORKS가 켜져 있어야 함.
python src/sw_flow.py open            nfx_geom과 같은 상자들로 속이 빈 고체 파트 만들기
python src/sw_flow.py setup 추천안     새 프로젝트 + 입구 2·출구 6 조건
python src/sw_flow.py solve 추천안 5   전역 메시 단계 5로 계산
python src/sw_flow.py read 추천안 keep/rec_L6/1.fld   GPU와 같은 격자점 속도 저장"""
import json, os, sys, time
import numpy as np, pythoncom, win32com.client as w
sys.stdout.reconfigure(encoding="utf-8")
O = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "sw_check"))
PRT = r"F:\claude-work\sw_flow\gpu_check\EFEM_FLOW_GPU.SLDPRT"   # 11월 공기·내부 유동 프로젝트가 든 파트의 복사본
C = json.load(open(os.path.join(O, "조건.json"), encoding="utf-8"))
def g(o, n):
    v = getattr(o, n); return v() if type(v).__name__ == "method" else v
sw = w.GetActiveObject("SldWorks.Application")
def doc():
    md = sw.ActiveDoc
    for n in ("GetBodies2", "ClearSelection2", "SetEntityName", "GetEntityName", "SaveAs3", "GetType", "GetTitle", "GetPathName", "Save3"): md._FlagAsMethod(n)
    return md
def flow():
    global KEEP
    nca = w.gencache.EnsureDispatch("NIKCommonApi2.BaseApiObject"); assert nca.LoadProductAPI2("Flow Simulation", "2026")
    ia = g(nca, "Attach2RunningObject"); fmd = g(ia, "ActiveDocument"); mc = g(fmd, "ActiveConfiguration")
    KEEP = (nca, ia, fmd, mc); return KEEP                       # 중간 객체를 잡아 둬야 연결이 안 끊김

cmd = sys.argv[1]; name = sys.argv[2] if len(sys.argv) > 2 else None
if cmd == "open":
    import nfx_geom as G
    mod = sw.GetModeler(); mod = mod if hasattr(mod, "CreateBodyFromBox3") else w.Dispatch(mod)
    d0 = sw.OpenDoc6(PRT, 1, 1, "", 0, 0)[0]; md = sw.ActiveDoc
    for n in ("CreateFeatureFromBody3", "GetBodies2", "Save3", "GetTitle", "ClearSelection2"): md._FlagAsMethod(n)
    md.ClearSelection2(True); f = md.FirstFeature; old = []
    while f:
        if g(f, "GetTypeName2") == "BaseBody": old.append(f)
        f = g(f, "GetNextFeature")
    for f in old: f.Select2(True, 0)
    print("옛 상자", len(old), "삭제", w.Dispatch(md.Extension).DeleteSelection2(2))
    try: mod._FlagAsMethod("CreateBodyFromBox3")
    except AttributeError: pass
    def box(b):                                                # 칸 번호 상자 -> m
        x0, x1, y0, y1, z0, z1 = [v * .02 for v in b]
        a = [(x0 + x1) / 2 - .52, (y0 + y1) / 2 - .06, z0 + .1, 0, 0, 1, x1 - x0, y1 - y0, z1 - z0]
        return mod.CreateBodyFromBox3(w.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, a))
    def op(a, b, kind):                                        # 15902 빼기, 15903 합치기
        r = a.Operations2(kind, b, 0); r = r[0] if isinstance(r, tuple) and not hasattr(r[0], "Operations2") or isinstance(r[0], tuple) else r
        r = r if isinstance(r, tuple) else (r,); assert len(r) == 1, r; return r[0]
    gr, _ = G.grid(G.PLANS["추천안"]["sigma"])
    b = op(box((-1, G.NX + 1, 1, G.NY + 1, -1, G.NZ + 1)), box((1, G.NX - 1, 3, G.NY - 1, 1, G.NZ - 1)), 15902)
    L = []                                                       # 입구·출구 뚜껑은 따로 만든 고체라야 Flow가 면을 구분함
    for r in G.rects(gr["open_floor"].numpy()): b = op(b, box((*r, -1, 1)), 15902); L.append((*r, -1, 0))
    for r in G.rects(gr["ffu"].numpy()): b = op(b, box((*r, G.NZ - 1, G.NZ + 1)), 15902); L.append((*r, G.NZ, G.NZ + 1))
    for x0, x1, y0, y1, z0, z1 in G.BOX.values(): b = op(b, box((max(x0, 0), x1, max(y0, 2), y1, z0, z1)), 15903)
    md.CreateFeatureFromBody3(b, False, 2)
    for q in L: md.CreateFeatureFromBody3(box(q), False, 2)
    bs = md.GetBodies2(0, False)
    v = [x.GetMassProperties(1.0)[3] for x in bs]; print("고체", len(bs), "면", [len(x.GetFaces()) for x in bs], "공기 부피 m3", 2.14 * .86 * 1.74 - sum(v), "기대", float((~gr["solid"].numpy()).sum() * 8e-6))
    print("save", d0.Save3(1, 0, 0))

HOLD = []
def params(ft):
    pf = ft.GetInterface("IParametrizedFeature"); ep = g(pf, "EnumParameters"); ep.Reset(); P = {}; HOLD.extend((ft, pf, ep))   # 놓치면 API가 죽음
    while True:
        p = g(ep, "Next")
        if p is None: return P
        P[g(p, "Type")] = p
def feats(fda):
    ef = g(fda, "EnumFeatures"); out = []
    if ef is None: return out
    ef.Reset()
    while True:
        ft = g(ef, "Next")
        if ft is None: return out
        out.append(ft)

if cmd == "setup":
    nca, ia, fmd, mc = flow(); fda = g(mc, "GetFluidDynamicAnalysisProject"); print("project", g(fda, "Name"))
    for ft in feats(fda):
        if g(ft, "Type") == 2: ft.Delete()
    cds = g(fda, "ComputationalDomainSettings"); dom = params(cds)
    for k, v in zip((1, 2, 3, 4, 5, 6), (-.53, 1.59, -.03, .81, .09, 1.81)): dom[k].SetValue(v)   # shortcut: 공기 상자 + 1 cm (딱 맞추면 뚜껑이 잘려 조건이 안 걸림), 형상 바꾸면 같이 수정
    print("영역", [dom[k].GetValue()[1] for k in range(1, 7)])
    md = sw.ActiveDoc
    for n in ("GetBodies2", "ClearSelection2", "SetEntityName", "GetEntityName"): md._FlagAsMethod(n)
    inl, outl = [], []
    for f in [f for x in md.GetBodies2(0, False) if len(x.GetFaces()) == 6 for f in x.GetFaces()]:   # 뚜껑 8개
        b = [round(v * 1e3) for v in g(f, "GetBox")]
        if b[2] == b[5] == 1800: inl.append((f, b))
        if b[2] == b[5] == 100: outl.append((f, b))
    assert len(inl) == 2, (len(inl), len(outl)); c = C[name]; BC = []; A = []
    for k, (f, b) in enumerate(sorted(inl, key=lambda q: q[1][0])): BC.append((f"IN{k}", f, 1, {18: c["Q"] / 2}))
    for k, (f, b) in enumerate(outl):                            # L자 창은 뚜껑이 2개라 면적 비로 유량을 나눔
        v = next(v for v in c["창"] if v["상자_mm"][0] <= b[0] and v["상자_mm"][1] <= b[1] and v["상자_mm"][2] >= b[3] and v["상자_mm"][3] >= b[4])
        a = (b[3] - b[0]) * (b[4] - b[1]) / 1e6; A.append(a); v = {**v, "Q_m3s": v["Q_m3s"] * a / v["면적"]}
        BC.append((f"OUT{k}", f, 11, {9: 101325.0}) if k == 0 else (f"OUT{k}", f, 6, {18: v["Q_m3s"]}))      # 하나는 압력 출구여야 풀림: 나머지 유량이 자동으로 나감
    assert abs(sum(A) - sum(v["면적"] for v in c["창"])) < 1e-6, A
    for nm, f, typ, vals in BC:
        if md.GetEntityName(f) != nm: md.SetEntityName(f, nm)
        ft = fda.CreateTemporaryFeature(2); P = params(ft); P[41].SetLongValue(typ); P = params(ft)
        r = [(P[k].SetValue(v), P[k].GetValue()) for k, v in vals.items()] if all(k in P for k in vals) else sorted(P)
        n = ft.GetInterface("ITopologyBasedFeature").AddFaces(0, "", "", True, nm, False, 0, 0, 0)
        print(nm, typ, r, "면", n, fda.AddTemporaryFeature(ft))
    print([g(x, "Name") for x in feats(fda)])

if cmd == "solve":
    nca, ia, fmd, mc = flow(); fda = g(mc, "GetFluidDynamicAnalysisProject")
    ms = g(fda, "GlobalMeshSettings"); P = params(ms); P[7].SetValue(float(sys.argv[3])); print("메시 단계", P[7].GetValue())
    c = g(fda, "GetCalculationControlOptions")
    c.UseGoalsConvergence = False; c.UseMaximumTravels = True; c.UseManualMaximumTravels = True; c.MaximumTravels = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0
    ok = fda.Solve2(True, True, True, False); print("계산", ok, time.strftime("%H:%M:%S"))
    d = os.path.join(os.path.dirname(PRT), "1"); W = os.path.join(d, "calculation_warnings.txt")
    warn = open(W, encoding="utf-8", errors="replace").read() if os.path.exists(W) and time.time() - os.path.getmtime(W) < 600 else ""
    inf = open(os.path.join(d, "1.info"), encoding="utf-8", errors="replace").read(); print([l.strip() for l in inf.splitlines() if any(s in l for s in ("Status", "Total cells", "Iterations:", "Travels:", "Solver CPU"))])
    if "Warnings" in warn: print(warn)
    assert ok and "Finished" in inf and "미해결" not in warn, "경계 조건이 안 걸린 결과라 쓰지 않음"
    import shutil; k = os.path.join(os.path.dirname(PRT), "keep", f"{ {'추천안': 'rec', '기준안': 'base'}[name]}_L{sys.argv[3]}")   # 폴더째 보관해야 다시 열림
    shutil.copytree(d, k, dirs_exist_ok=True); print("보관", k)

if cmd == "read":                                               # GPU 격자(2 cm)의 막히지 않은 칸 중심마다 속도
    import nfx_geom as G
    gr, _ = G.grid(G.PLANS[name]["sigma"]); s = gr["solid"].numpy(); ij = np.argwhere(~s)
    nca = w.gencache.EnsureDispatch("NIKCommonApi2.BaseApiObject"); assert nca.LoadProductAPI2("Flow Simulation", "2026")
    rh = nca.LoadFDAResultFile(sys.argv[3], False); vp = rh.GetVisualizationParameters()
    U = [vp.GetParamByEnglishName(f"Velocity ({a})").UUID for a in "XYZ"]; u = np.full((3, *s.shape), np.nan, "f4"); t = time.time()
    for i, j, k in ij:
        e = rh.CreateParametersEvaluatorAtPoint(-.52 + (i + .5) * .02, -.06 + (j + .5) * .02, .1 + (k + .5) * .02, True)
        if e is None: continue                                    # Flow가 고체로 본 점
        for a in range(3): r = e.Evaluate4(U[a]); u[a, i, j, k] = r[1] if isinstance(r, tuple) else r
    np.savez_compressed(os.path.join(O, f"sw_{os.path.basename(os.path.dirname(sys.argv[3]))}.npz"), u=u); print("점", len(ij), "값 없는 점", int(np.isnan(u[0][~s]).sum()), "초", round(time.time() - t, 1), "최대 속력", float(np.nanmax(np.sqrt((u ** 2).sum(0)))))
