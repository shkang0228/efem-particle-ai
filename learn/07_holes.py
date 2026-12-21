# 7단계: 고른 구멍 비율을 실제 타공 배치(60° 엇갈림)로 바꾸기
import math
import numpy as np

def ratio(d, p):                       # 엇갈림 배열의 구멍 비율 공식
    return math.pi / (2 * math.sqrt(3)) * (d / p) ** 2

def holes(W, H, d, p):                 # W x H 창 안에 구멍 중심 좌표 만들기
    pts, k, y = [], 0, d / 2
    while y <= H - d / 2:
        x = d / 2 + (p / 2 if k % 2 else 0)        # 홀수 줄은 반 칸 밀기
        while x <= W - d / 2:
            pts.append((x, y)); x += p
        y += p * math.sqrt(3) / 2; k += 1
    return np.array(pts)

for d, p in ((10, 20), (10, 15.5), (10, 28.5)):
    c = holes(413, 208, d, p)
    print(f"Ø{d} 간격 {p} mm: 구멍 비율 {ratio(d, p):.3f}, 창 413x208 mm 에 구멍 {len(c)}개, 실제 비율 {len(c) * math.pi * d * d / 4 / (413 * 208):.3f}")
