# -*- coding: utf-8 -*-
"""조건 N개를 라틴 하이퍼큐브로 뽑아 sim.run_case 반복 -> results/dataset.jsonl (중간에 끊겨도 이어서 실행).
python dataset.py --n 200"""
import argparse, json, os, time, traceback, datetime
import numpy as np
import sim

# 변수 범위: FFU 풍속, 앞·뒤 바닥판 구멍 비율(Ø10 구멍 간격 30~13 mm 로 실제 만들 수 있는 범위), 로봇 주행축 위치, 로봇 승강, 입자 크기(로그)
RANGES = dict(U=(0.20, 0.45), sf=(0.10, 0.51), sr=(0.10, 0.51), xr=(-0.55, 0.40), dz=(0.00, 0.25), logd=(np.log10(0.1), np.log10(5.0)))

def lhs(n, seed=0):
    rng = np.random.default_rng(seed)
    cols = {k: (rng.permutation(n) + rng.random(n)) / n for k in RANGES}
    return [{k: lo + cols[k][i] * (hi - lo) for k, (lo, hi) in RANGES.items()} for i in range(n)]

def main(n, n_each, seed, lo=0, hi=None):
    out = os.path.join(sim.HERE, "results", "dataset.jsonl")
    logf = os.path.join(sim.HERE, "results", "run_log.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = set()
    if os.path.exists(out):
        done = {json.loads(l)["case"] for l in open(out, encoding="utf-8") if l.strip()}
    def log(msg):
        line = f"[{datetime.datetime.now():%m-%d %H:%M:%S}] {msg}"
        print(line, flush=True)
        open(logf, "a", encoding="utf-8").write(line + "\n")
    log(f"시작: {n}건, 이미 끝난 {len(done)}건 건너뜀, 장치 {sim.dev()}")
    t0 = time.time()
    for i, c in enumerate(lhs(n, seed)):
        if i in done or i < lo or (hi is not None and i >= hi):   # 두 GPU가 구간을 나눠 계산
            continue
        x = dict(U=round(float(c["U"]), 4), sigma=(round(float(c["sf"]), 4), round(float(c["sr"]), 4)), xr=round(float(c["xr"]), 4), dz=round(float(c["dz"]), 4), d_um=round(float(10 ** c["logd"]), 4))
        try:
            r = sim.run_case(**x, n_each=n_each, log=lambda m: None)
            r["case"] = i
            open(out, "a", encoding="utf-8").write(json.dumps(r, ensure_ascii=False) + "\n")
            p = r["particles"]
            log(f"{i:3d} {x} -> 웨이퍼 {p['wafer_ppm']:.3f} ppm, 주변 {p['zone_ppm_s']:.0f} ppm·s, FOUP {sum(p['foup_by_port_ppm']):.0f} ppm, "
                f"배기 {p['exhaust_pct']:.1f}%, 수지 {r['flow']['mass_err_pct']}%, {r['total_sec']} s")
        except Exception as e:                                   # 한 건 실패해도 나머지 계속, 기록은 남김
            log(f"{i:3d} {x} 실패: {e!r}\n{traceback.format_exc()}")
    log(f"끝: {time.time() - t0:.0f} s")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200); ap.add_argument("--n_each", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--lo", type=int, default=0); ap.add_argument("--hi", type=int)
    a = ap.parse_args()
    main(a.n, a.n_each, a.seed, a.lo, a.hi)
