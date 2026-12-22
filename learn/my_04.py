import json
import os
import time
import numpy as np
from my_03 import run

out = "learn/my_dataset.jsonl"

done = set()
if os.path.exists(out):
    for line in open(out, encoding="utf-8"):
        done.add(json.loads(line)["case"])
print("이미 끝난 건:", len(done), "개")

rng = np.random.default_rng(1)

for i in range(10):
    U = round(rng.uniform(0.2, 0.45), 3)
    if i in done:
        continue
    t = time.time()
    left = run(U)
    row = {"case": i, "U": U, "left_pct": round(float(left), 2), "sec": round(time.time() - t, 1)}
    open(out, "a", encoding="utf-8").write(json.dumps(row) + "\n")
    print(row)