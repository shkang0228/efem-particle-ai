# -*- coding: utf-8 -*-
"""형상이 다른 가상 EFEM(gen_efem.py, 엘리스 GPU) 데이터로 AI 학습 -> 5겹 교차검증 R².
python src/ai_generic.py      results/dataset_1000.jsonl (가상 EFEM 1,000건) 을 읽음"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai
from gen_efem import RANGES

KEYS = list(RANGES)
LO = np.array([RANGES[k][0] for k in KEYS]); HI = np.array([RANGES[k][1] for k in KEYS])

def load_rows():
    rows = [json.loads(l) for l in open(os.path.join(ai.RES, "dataset_1000.jsonl"), encoding="utf-8")]
    n_all = len(rows)
    rows = [r for r in rows if abs(r["flow"]["mass_err_pct"]) <= 5 and r["flow"]["resid"] <= 0.05] # 공기량이 안 맞거나 바람이 안정되지 않은 건은 제외 (ai.py 와 같은 기준)
    return rows, n_all

def load():
    rows, n_all = load_rows()
    X = np.array([[r["inputs"][k] for k in KEYS] for r in rows])
    Y = np.array([[r["particles"]["zone_ppm_s"], 100 - r["particles"]["exhaust_pct"], r["particles"]["mean_res_s"]] for r in rows])
    return X, Y, n_all

if __name__ == "__main__":
    X, Y, n_all = load()
    ai.XN = KEYS                                                       # Net 입력 수를 12개로
    Xn = (X - LO) / (HI - LO)
    out, P = ai.cv(Xn, ai.fy(Y), Y)
    res = dict(건수=n_all, 학습에_쓴_건수=len(X), 입력=KEYS, 결과=out)
    json.dump(res, open(os.path.join(ai.RES, "ai_generic_cv.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
