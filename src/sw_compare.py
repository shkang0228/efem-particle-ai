# -*- coding: utf-8 -*-
"""SOLIDWORKS Flow 속도장과 GPU(LBM) 속도장을 같은 칸에서 비교.  python src/sw_compare.py rec_L4 rec_L6 base_L6 ..."""
import json, os, sys
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
C = json.load(open(os.path.join(R, "sw_check", "조건.json"), encoding="utf-8"))

def stat(tag):
    name = {"rec": "추천안", "base": "기준안"}[tag.split("_")[0]]; U = C[name]["U"]
    d = np.load(os.path.join(R, "nfx_check", f"gpu_{name}.npz")); a = d["u"]; b = np.load(os.path.join(R, "sw_check", f"sw_{tag}.npz"))["u"]
    m = ~d["solid"]; m[:, :, [0, -1]] = False; miss = int((m & np.isnan(b[0])).sum()); m &= ~np.isnan(b[0])                     # 입구·출구 바로 앞 한 칸은 조건을 준 자리라 뺌
    assert a.shape == b.shape; A, B = a[:, m], b[:, m]; sa, sb = (np.sqrt((q ** 2).sum(0)) for q in (A, B))
    lv = [k for k in range(8, 84, 12)]
    down = [(round(.1 + (k + .5) * .02, 2), round(float(-a[2, :, :, k][m[:, :, k]].mean()), 4), round(float(-b[2, :, :, k][m[:, :, k]].mean()), 4)) for k in lv]
    r = dict(tag=tag, U=U, 칸=int(m.sum()), 값없는칸=miss, 속력평균_GPU=float(sa.mean()), 속력평균_SW=float(sb.mean()), 평균차_퍼센트=float((sb.mean() / sa.mean() - 1) * 100),
             상관_세로속도=float(np.corrcoef(A[2], B[2])[0, 1]), 상관_속력=float(np.corrcoef(sa, sb)[0, 1]), 벡터RMS차_퍼센트U=float(np.sqrt(((A - B) ** 2).sum(0).mean()) / U * 100),
             방향차_중앙값_도=float(np.degrees(np.median(np.arccos(np.clip((A * B).sum(0) / np.maximum(sa * sb, 1e-9), -1, 1))))), 높이별_하강속도_GPU_SW=down)
    return r

if __name__ == "__main__":
    out = [stat(t) for t in sys.argv[1:]]
    for r in out: print(json.dumps({k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()}, ensure_ascii=False))
    json.dump(out, open(os.path.join(R, "sw_check", "비교.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
