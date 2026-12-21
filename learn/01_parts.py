# 1단계: STEP에서 뽑은 부품 목록(json)을 읽어 EFEM 공간을 2 cm 칸으로 나누고, 부품이 차지한 칸을 표시
import json
import numpy as np

parts = json.load(open("data/efem_parts.json", encoding="utf-8"))   # 부품 7,520개: 이름, 최소 좌표 mn, 크기 size [mm]
print("부품 수:", len(parts))

dx = 20                                    # 칸 크기 20 mm
origin = np.array([-520, -60, 100])        # 공간 시작점 [mm] (왼쪽 전장 타워 포함)
nx, ny, nz = 105, 43, 85                   # x 2.1 m, y 0.86 m, z 1.7 m
solid = np.zeros((nx, ny, nz), dtype=bool) # 처음엔 전부 빈 공기

for p in parts:
    box_cm3 = np.prod(p["size"]) / 1000
    if p["vol_cm3"] < 0.002 * box_cm3:     # 속이 빈 큰 틀(상자로 바꾸면 꽉 차 버림)은 건너뜀
        continue
    lo = (np.array(p["mn"]) - origin) // dx                     # 부품 시작 칸 번호
    hi = (np.array(p["mn"]) + np.array(p["size"]) - origin) // dx + 1
    lo, hi = np.clip(lo, 0, [nx, ny, nz]).astype(int), np.clip(hi, 0, [nx, ny, nz]).astype(int)
    solid[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]] = True    # 그 상자 칸을 "막힘"으로

print("전체 칸:", solid.size, " 막힌 칸 비율:", round(solid.mean() * 100, 1), "%")
