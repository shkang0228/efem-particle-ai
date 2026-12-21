# EFEM 파티클 이동 경로 추적 · GPU AI 바닥판 추천

ATM 로봇과 로드포트(LPM)에서 나온 먼지가 EFEM 안에서 어디로 가는지 GPU로 계산하고, 그 결과를 학습한 AI가 **FFU 풍속과 바닥판 구멍 치수**를 추천한다. 추천안은 GPU로 다시 계산해 확인하고, 바닥판 6장의 치수표와 STEP까지 자동으로 만든다.

> 1차 프로젝트 "AI 기반 ATM Robot·LPM Unit 설계·해석 자동화", 평가 4번(AI·자동화) L4 목표 · 최종 4차 결과 (2026-12-21)

![파이프라인과 모듈 구조](docs/pipeline_table.png)

## 핵심 결과

| 항목 | 값 |
|---|---|
| 업로드 용량 (경량화) | STEP 344 MB → 부품 상자 JSON + 파이썬 약 1 MB (약 1/330) |
| 해석 규모 | 2 cm 격자 383,775칸, 먼지 120,000개 / 건 |
| 데이터 | 200건 (엘리스 A100 130 + RTX 3060 70, 약 70분), 공기량 오차 1.25~3.55%, 실패 0건 |
| GPU 속도 | 해석 1건 CPU 16스레드 363.8초 → A100 약 33초 (**약 11배**, 200건 20.2시간 → 1.8시간) |
| AI 정확도 (5겹 교차검증 R²) | 평균 배출시간 **0.81** (MAE 0.59 s), 안 빠진 먼지 **0.42** (MAE 1.21 %p), 웨이퍼 위 위험도 −0.01 (예측 불가 → 추천 기준에서 제외) |
| AI 속도 | 학습 약 1초, 후보 172만 개 평가 0.3초(GPU) |

![CPU 대 GPU](docs/cpu_gpu.png)

### AI 추천 바닥판

- **FFU 0.42 m/s, Ø10 구멍 60° 엇갈림, 앞 바닥판(로드포트 쪽) 간격 15.5 mm, 뒤 바닥판 간격 28.5 mm**, 구멍 1,465개
- 바닥판 압력 손실 16 Pa, 팬 동력 약 237 W (기준안 122 W의 약 2배)
- 제작용 STEP·치수표: [output_floor/ai_recommended.stp](output_floor/ai_recommended.stp), [csv](output_floor/ai_recommended.csv)

![추천 바닥판 배치](docs/ai_recommended.png)

![해석 단면: 위 기준안(배기 82.3%), 아래 추천안(배기 91.1%)](docs/flow_compare.png)

### 다시 계산해 확인 (로봇 위치·높이·먼지 크기 6조건)

![재확인 결과](docs/verify.png)

| 안 | 안 빠진 먼지 평균 | 최악 조건 | AI 예측 (최악) |
|---|---|---|---|
| 기준안 (0.30 m/s, 앞뒤 간격 20 mm) | 9.5% | 18.1% | 10.5% |
| 같은 풍속, 균일판 (0.42 m/s, 앞뒤 20 mm) | 7.4% | 12.7% | 8.2% |
| **AI 추천안** | **6.5%** | **9.1%** | 8.0% |

- 같은 풍속에서 바닥판 배치만 바꿔도 최악 조건이 12.7% → 9.1%로 줄었다.
- AI는 나쁜 조건을 낮게 보는 경향이 있다(기준안 예측 10.5%, 재계산 18.1%). 그래서 추천은 반드시 GPU 재계산으로 확인한다.
- 웨이퍼 부착과 FOUP 유입은 모든 계산에서 0이었다.

## 검증 중 고친 형상 문제

해석 그림을 CATIA 실제 형상과 비교해 두 가지를 고치고 200건을 다시 계산했다(4차).
가운데 뚫린 테두리 판이 상자 단순화로 막힌 판이 되던 문제, 그리고 이름에 '배선·케이블'이 들어간 판금까지 전선으로 보고 빼던 문제다.

## 폴더

| 폴더 | 내용 |
| --- | --- |
| `run/` | 더블클릭 실행: `studio.bat`(스튜디오) · `predict.bat`(예측) · `dust_live_view.bat`(먼지 실시간 보기) |
| `src/` | 파이썬 코드 (해석 sim · 데이터 dataset · AI ai · 바닥판 floor_plate · 그림 등), `src/tools_floor/` 바닥판 윤곽 추출 |
| `data/` | EFEM 부품 위치·크기, 바닥판 윤곽 |
| `results/` | 4차 200건 데이터, AI 모델, 검증·팬 대조 결과 |
| `docs/` | 그림·PPT·영상 |
| `output_floor/` | 추천 바닥판 STEP·구멍 좌표 |

## 실행

```bash
python src/step_to_boxes.py input/EFEM/EFEM.stp data/efem_parts.json   # PC, 한 번만
python src/sim.py --selftest                                           # 자체 검사
python src/dataset.py --n 200 [--lo 0 --hi 122]                        # GPU, 이어하기·구간 나누기 가능
python src/ai.py --verify                                              # 학습·추천·6조건 재확인
python src/floor_plate.py --d 10 --p 15.5 --rear 10 28.5               # 추천 바닥판 치수표·STEP
python src/make_figs.py                                                # docs 그림
python src/predict.py          # 슬라이더 예측 화면 (run/predict.bat)
python src/snow.py             # 먼지가 눈처럼 내려오는 실시간 보기 (run/dust_live_view.bat), --bake 는 GPU로 바람장 저장
```

![예측 화면](docs/predict_gui.png)

## 계산의 한계

- 부품은 바깥 상자로 단순화했다. 로봇이 움직일 때의 바람과 정전기는 뺐다.
- 먼지 발생량은 부위별로 같다고 가정했다. 결과는 조건끼리 비교하는 값이며 실제 오염량이 아니다.
- 타공판 손실은 Idelchik 식, "구멍 사이 살 ≥ 판 두께"는 가정이다.
- 이 EFEM 형상으로 학습한 모델이다. 다른 장비는 새 STEP과 설정값, GPU 200건, 재학습이 필요하다.
- 구멍 뚫은 바닥판의 강도·처짐과 NFX 유동해석 비교는 아직 하지 않았다.
- 원본 STEP(`input/`)은 용량 때문에 올리지 않았다.
