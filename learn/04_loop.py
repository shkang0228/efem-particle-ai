# 4단계: 반복 자동화 - 조건을 바꿔 가며 계산하고 한 줄씩 저장, 끊겨도 이어서 (실제 dataset.py 와 같은 구조)
import json, os, time
import numpy as np
from importlib import import_module
run = import_module("03_track").run          # 3단계 함수 재사용 (실제 프로젝트에서는 GPU 해석 sim.run_case)

out = "learn/my_dataset.jsonl"
done = {json.loads(l)["case"] for l in open(out, encoding="utf-8")} if os.path.exists(out) else set()
rng = np.random.default_rng(0)
cases = [dict(case=i, U=round(rng.uniform(0.2, 0.45), 3)) for i in range(20)]

for c in cases:
    if c["case"] in done:                     # 이미 한 건은 건너뜀 = 이어하기
        continue
    t = time.time()
    c["left_pct"] = round(float(run(c["U"], n=500)), 2)
    c["sec"] = round(time.time() - t, 2)
    open(out, "a", encoding="utf-8").write(json.dumps(c) + "\n")
    print(c)
