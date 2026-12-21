# 6단계: 학습한 AI로 후보 수만 개를 1초 안에 평가하고, 가장 나쁜 운전 조건에서도 좋은 안 고르기
import itertools, json
import numpy as np
from importlib import import_module
m = import_module("05_ai")                                      # 5단계의 X, y, fit, predict 재사용
w = m.fit(m.X, m.y)

U = np.arange(0.20, 0.451, 0.02); sf = np.arange(0.10, 0.51, 0.02); sr = np.arange(0.10, 0.51, 0.02)
worst_cond = [(xr, dz, np.log10(d)) for xr in (-0.4, 0, 0.4) for dz in (0, 0.2) for d in (0.1, 1, 5)]
best = None
for u, a, b in itertools.product(U, sf, sr):                    # 후보 = 풍속 x 앞판 x 뒤판
    X = np.array([[u, a, b, *c] for c in worst_cond])
    score = m.predict(w, X).max()                               # 18가지 운전 조건 중 가장 나쁜 값
    if best is None or score < best[0]:
        best = (score, u, a, b)
print(f"후보 {len(U) * len(sf) * len(sr):,}개 중 최적: 풍속 {best[1]:.2f} m/s, 앞판 비율 {best[2]:.2f}, 뒤판 비율 {best[3]:.2f}, 최악 배출시간 {best[0]:.2f} s")
