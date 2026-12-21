# 5단계: 실제 GPU 200건으로 AI(선형 모델) 학습 + 5겹 교차검증 R²
import json
import numpy as np

rows = [json.loads(l) for l in open("results/dataset.jsonl", encoding="utf-8")]
keys = ["U", "sf", "sr", "xr", "dz", "d_um"]                      # 입력 6개
X = np.array([[r["inputs"][k] for k in keys] for r in rows])
X[:, 5] = np.log10(X[:, 5])                                     # 먼지 크기는 log 로
y = np.array([r["particles"]["mean_res_s"] for r in rows])      # 출력: 평균 배출시간 [s]

def fit(X, y):                                                  # 최소제곱: y ≈ X·w + b
    A = np.c_[X, np.ones(len(X))]
    return np.linalg.lstsq(A, y, rcond=None)[0]

def predict(w, X):
    return np.c_[X, np.ones(len(X))] @ w

if __name__ == "__main__":                                      # 6단계에서 불러 쓸 때는 실행 안 함
    idx = np.random.default_rng(0).permutation(len(y)); folds = np.array_split(idx, 5)
    pred = np.zeros_like(y)
    for f in folds:                                                 # 5조각 중 1조각은 숨기고 4조각으로 학습
        train = np.setdiff1d(idx, f)
        pred[f] = predict(fit(X[train], y[train]), X[f])
    r2 = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    print(f"5겹 교차검증 R² = {r2:.3f},  평균 오차 MAE = {np.abs(y - pred).mean():.3f} s")
    print("계수(풍속·앞판·뒤판·로봇x·로봇z·log먼지):", fit(X, y)[:6].round(2))
