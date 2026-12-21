# 3단계: FFU 바람(위->아래)을 타고 먼지가 바닥 구멍으로 빠지는지 따라가기 (2D 단순 모델)
import numpy as np

def run(U, n=2000, seconds=40, dt=0.01, seed=0):
    """U = FFU 바람 [m/s]. 바닥(z=0)에 닿으면 빠짐. 40초 뒤 남은 먼지 비율을 돌려줌."""
    rng = np.random.default_rng(seed)
    x = rng.uniform(0.2, 1.4, n); z = rng.uniform(0.3, 1.2, n)   # 로봇 근처에서 생긴 먼지
    alive = np.ones(n, bool)
    for _ in range(int(seconds / dt)):
        w = -U * (1 - 1.4 * np.exp(-((x - 0.8) / 0.15) ** 2))     # 로봇 뒤는 바람이 거꾸로 도는 소용돌이
        x += 0.05 * rng.standard_normal(n) * np.sqrt(dt)          # 난류로 옆으로 흔들림
        z += w * dt + 0.05 * rng.standard_normal(n) * np.sqrt(dt)
        out = (z <= 0) & (np.abs(x - 0.8) > 0.2)                   # 바닥 구멍(가운데 빔 자리는 막힘)에 닿으면 배기
        alive &= ~out
        z = np.where(z <= 0, -z, np.minimum(z, 1.6))               # 막힌 바닥·천장에서는 튕김
        x = np.clip(x, 0, 1.6)
    return alive.mean() * 100

for U in (0.2, 0.3, 0.42):
    print(f"FFU {U} m/s -> 40초 뒤 안 빠진 먼지 {run(U):.1f} %")
