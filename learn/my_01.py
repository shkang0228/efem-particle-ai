import json
import numpy as np

parts = json.load(open("data/efem_parts.json", encoding="utf-8"))
print("부품 수:", len(parts))
print(parts[0])

dx = 20
origin = np.array([-520, -60, 100])
nx, ny, nz = 105, 43, 85
solid = np.zeros((nx, ny, nz), dtype=bool)
print("칸 모양:", solid.shape, " 전체 칸 수:", solid.size)
for p in parts:
    box_cm3 = np.prod(p["size"]) / 1000
    if p["vol_cm3"] < 0.002 * box_cm3:
        continue
    lo = (np.array(p["mn"]) - origin) // dx
    hi = (np.array(p["mn"]) + np.array(p["size"]) - origin) // dx + 1
    lo = np.clip(lo, 0, [nx, ny, nz]).astype(int)
    hi = np.clip(hi, 0, [nx, ny, nz]).astype(int)
    solid[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]] = True

print("막힌 칸 비율:", round(solid.mean() * 100, 1), "%")
rho = 1000.0
mu = 1.81e-5
g = 9.81

for d_um in [0.1, 0.5, 1, 5]:
    d = d_um * 1e-6
    vs = rho * d**2 * g / (18 * mu)
    hours = 1.0 / vs / 3600
    print(d_um, "um  떨어지는 속도:", round(vs * 1000, 5), "mm/s   1 m 떨어지는 데:", round(hours, 1), "시간")
    import numpy as np

rho = 1000.0
mu = 1.81e-5
g = 9.81

for d_um in [0.1, 0.5, 1, 5]:
    d = d_um * 1e-6
    vs = rho * d**2 * g / (18 * mu)
    hours = 1.0 / vs / 3600
    print(d_um, "um  떨어지는 속도:", round(vs * 1000, 5), "mm/s   1 m 떨어지는 데:", round(hours, 1), "시간")

kB = 1.380649e-23
T = 293.0
d = 0.5e-6
vs = rho * d**2 * g / (18 * mu)
D = kB * T / (3 * np.pi * mu * d)

rng = np.random.default_rng(0)
z = np.zeros(1000)
dt = 0.01
for step in range(1000):
    z = z - vs * dt + np.sqrt(2 * D * dt) * rng.standard_normal(1000)

print("10초 뒤 평균 높이 변화:", round(z.mean() * 1000, 3), "mm")
print("공식으로 계산한 값:   ", round(-vs * 10 * 1000, 3), "mm")
print("흔들림 폭(표준편차):  ", round(z.std() * 1000, 3), "mm")