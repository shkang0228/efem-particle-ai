# 2단계: 먼지 한 알이 가만히 있는 공기에서 떨어지는 속도 (스토크스 법칙) + 무작위 브라운 운동
import numpy as np

rho, mu, g = 1000.0, 1.81e-5, 9.81          # 먼지 밀도 [kg/m3], 공기 점성 [Pa·s], 중력
kB, T = 1.380649e-23, 293.0

for d_um in (0.1, 0.5, 1, 5):
    d = d_um * 1e-6                          # µm -> m
    vs = rho * d**2 * g / (18 * mu)          # 침강 속도 [m/s]
    D = kB * T / (3 * np.pi * mu * d)        # 브라운 확산 계수 [m2/s]
    print(f"{d_um:>4} µm: 떨어지는 속도 {vs * 1000:.4f} mm/s, 1초에 흔들리는 거리 {np.sqrt(2 * D) * 1000:.4f} mm")

# 0.5 µm 먼지 1000개를 10초 동안 따라가 보기
rng = np.random.default_rng(0)
d = 0.5e-6; vs = rho * d**2 * g / (18 * mu); D = kB * T / (3 * np.pi * mu * d)
z = np.zeros(1000); dt = 0.01
for step in range(1000):                     # 10초 = 0.01초 x 1000번
    z += -vs * dt + np.sqrt(2 * D * dt) * rng.standard_normal(1000)
print("10초 뒤 평균 높이 변화:", round(z.mean() * 1000, 3), "mm  (공식:", round(-vs * 10 * 1000, 3), "mm)")
