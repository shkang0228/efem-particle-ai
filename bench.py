# -*- coding: utf-8 -*-
"""같은 계산을 CPU 와 GPU 로 짧게 돌려 속도 비교 -> results/bench.json
python bench.py   (데이터셋 계산이 끝난 뒤, GPU 가 비어 있을 때 실행)"""
import json, os, time
import torch
import sim

STEPS_LBM, N_EACH, T_P = 300, 20000, 2.0         # 짧게 재고 6000스텝·40초로 비례 환산

def one(device):
    d = torch.device(device)
    g = sim.build_grid(0.0, 0.0, 0.0, d, sigma=(0.3, 0.3))
    t0 = time.time()
    u, nut, _ = sim.run_flow(g, warm=STEPS_LBM - 100, avg=100, log=lambda m: None)
    t_lbm = time.time() - t0
    t0 = time.time()
    sim.track(g, u * 7.5, nut * 0.15,            0.5e-6, n_each=N_EACH, t_max=T_P)
    if d.type == "cuda":
        torch.cuda.synchronize()
    t_p = time.time() - t0
    return dict(기류_s=round(t_lbm, 2), 입자_s=round(t_p, 2), 한건_환산_s=round(t_lbm * 6000 / STEPS_LBM + t_p * 40 / T_P, 1))

if __name__ == "__main__":
    torch.set_num_threads(os.cpu_count())
    r = dict(cpu_threads=os.cpu_count(), gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
             측정=f"LBM {STEPS_LBM}스텝, 입자 {N_EACH}x6개 {T_P}초", CPU=one("cpu"))
    if torch.cuda.is_available():
        one("cuda")                                  # 첫 실행은 준비 시간이 섞여서 버림
        r["GPU"] = one("cuda")
        r["배속"] = round(r["CPU"]["한건_환산_s"] / r["GPU"]["한건_환산_s"], 1)
        r["200건_CPU_h"] = round(200 * r["CPU"]["한건_환산_s"] / 3600, 1)
        r["200건_GPU_h"] = round(200 * r["GPU"]["한건_환산_s"] / 3600, 2)
    json.dump(r, open(os.path.join(sim.HERE, "results", "bench.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(r, ensure_ascii=False, indent=1))
