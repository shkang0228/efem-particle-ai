import numpy as np


def run(U):
    rng = np.random.default_rng(0)
    n = 2000
    dt = 0.01
    x = rng.uniform(0.2, 1.4, n)
    z = rng.uniform(0.3, 1.2, n)
    alive = np.ones(n, dtype=bool)
    for step in range(4000):
        w = -U * (1 - 1.4 * np.exp(-((x - 0.8) / 0.15) ** 2))
        x = x + 0.05 * rng.standard_normal(n) * np.sqrt(dt)
        z = z + w * dt + 0.05 * rng.standard_normal(n) * np.sqrt(dt)
        out = (z <= 0) & (np.abs(x - 0.8) > 0.2)
        alive = alive & ~out
        z = np.where(z <= 0, -z, np.minimum(z, 1.6))
        x = np.clip(x, 0, 1.6)
    return alive.mean() * 100


if __name__ == "__main__":
    for U in [0.2, 0.3, 0.42]:
        left = run(U)
        print(f"FFU {U} m/s  ->  40초 뒤 안 빠진 먼지 {left:.1f} %")