# EFEM 바닥판 추천 AI · GPU 먼지 경로 해석

치수가 다른 **가상 EFEM 1,000대**를 GPU로 계산하고, 그 결과를 학습한 AI가 **바닥판 구멍 배치**를 추천한다. 추천한 판은 실제 부품 배치로 GPU에서 다시 계산하고, SOLIDWORKS Flow와 midas NFX로 따로 검증한 뒤 제작용 STEP과 치수표까지 자동으로 만든다.

> 1차 프로젝트 "AI 기반 ATM Robot·LPM Unit 설계·해석 자동화", 평가 4번(AI·자동화) L4 · 1,000건 최종본 (2026-12-22)

![가상 EFEM 60대: 색이 진할수록 먼지가 늦게 빠짐](docs/any_mosaic.png)

## 핵심 결과

| 항목 | 값 |
|---|---|
| 데이터 | 가상 EFEM **1,000건** 계산 완료, 품질 기준을 통과한 **847건**으로 학습 |
| AI 정확도 (5겹 교차검증) | 평균 배출시간 **R² 0.81**, 평균 오차 0.70초 |
| 우리 EFEM 최악 조건에서 안 빠진 먼지 | 기준안 18.1% → **AI 추천안 8.3%** (GPU 재계산) |
| 다른 EFEM 3종에 추천 적용 | 평균 배출시간 **19~28% 단축** (GPU 재계산, 가상 EFEM) |
| 유동 검증 (SOLIDWORKS Flow) | 평균 속력 차이 1.6%, 하강 속도 상관 0.93, 방향 차이 약 3° |
| 구조 검증 (midas NFX) | 앞판 250 MPa → 보강 리브 추가 후 **135 MPa** (항복 205 MPa, 재질은 가정) |
| GPU 속도 | 정밀 해석 1건 CPU 16스레드 363.8초 → A100 34.5초 (**10.5배**) |

![AI 예측과 GPU 계산 비교](docs/any_scatter.png)

## AI 추천 바닥판

- **FFU 0.42 m/s, Ø10 구멍, 앞판(로드포트 쪽) 간격 13.5 mm, 뒤판 간격 30 mm, 보강 리브 FB 6×40**, 구멍 1,615개
- 바닥판 압력손실 11.5 Pa, 팬 동력 추정 233 W (기준안 122 W)
- 제작용 파일: [STEP](output_floor/ai_recommended.stp) · [치수표](output_floor/ai_recommended.csv)

![추천 바닥판 배치](docs/ai_recommended.png)
![개선 전후 먼지 개수](docs/before_after.png)
![3D 기류와 먼지 경로, 개선 전후](docs/3d_compare.png)

## 다른 EFEM에 쓰는 프로그램

`run/any_efem.bat` 을 더블클릭하고 로드포트 수·깊이·높이·로봇 위치를 넣으면 배출시간을 바로 예측하고 구멍을 추천한다. "GPU로 확인" 버튼을 누르면 약 30초 안에 다시 계산해 AI 값과 비교한다.

![다른 EFEM 바닥판 추천 화면](docs/any_efem.png)

## 검증

![SOLIDWORKS Flow와 GPU 계산 비교](docs/sw_compare.png)

유동 비교에 쓴 판은 앞 15.5 / 뒤 28.5 mm다. 같은 계산 코드를 검증한 것이며, 먼지 개수는 비교하지 않았다.

![바닥판 구조 해석](docs/plate_nfx.png)

구조 해석 가정: 3 mm SUS304, 한 발 1,000 N(250×100 mm), 판 둘레가 틀에 얹힘. 앞판은 리브 없이 쓰면 안 된다.

## 폴더

| 폴더 | 내용 |
| --- | --- |
| `run/` | 더블클릭 실행: `any_efem.bat`(다른 EFEM 추천) · `studio.bat`(우리 EFEM 스튜디오) · `predict.bat`(예측) · `dust_live_view.bat`(먼지 실시간 보기) |
| `src/` | 파이썬 코드 |
| `data/` | EFEM 부품 위치·크기, 바닥판 윤곽 |
| `results/` | `dataset_1000.jsonl`(가상 EFEM 1,000건), 학습 모델, 확인 결과 |
| `docs/` | PPT·그림·영상 |
| `output_floor/` | 추천 바닥판 STEP·치수표 |
| `learn/` | 파이썬 7단계 연습 코드 |

## 실행

```bash
python src/gen_efem.py             # 가상 EFEM 계산 (GPU)
python src/any_efem.py --train     # 1,000건으로 AI 학습
python src/any_efem.py             # 추천 화면 (run/any_efem.bat)
python src/ours_1000.py            # 우리 EFEM 추천 + 실제 부품 배치로 GPU 6조건 재계산
python src/apply_final.py          # 최종안을 스튜디오·그림에 반영, STEP·치수표 생성
python src/plate_nfx.py            # NFX 구조해석 입력 파일 생성
```

## 한계

- 가상 EFEM은 큰 상자 몇 개로 단순화했다. 처음 쓰는 실제 EFEM은 5~10건을 정밀 계산해 보정해야 값이 맞는다(우리 EFEM: 보정 전 R² 0.18, 10건 보정 후 0.74). 실제 부품 배치로 시험한 EFEM은 우리 것 1대다.
- 로봇이 움직일 때의 바람과 정전기는 뺐다. 먼지 양은 조건끼리 비교하는 값이며 실제 오염량이 아니다.
- 웨이퍼 위 위험도는 예측이 맞지 않아 추천 기준에서 뺐다. 재계산한 6조건 평균은 기준안 13.3 → 추천안 10.1로 줄었지만, 6조건 중 3조건에서는 늘었다.
- 스튜디오의 슬라이더 예측은 우리 EFEM 정밀 계산 200건으로 학습한 모델이다.
- 원본 STEP(`input/`)은 용량 때문에 올리지 않았다.
