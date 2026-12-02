# AR(1)-CEM for Frozen LeWorldModel (`ar1-cem-lewm`)

**가중치가 고정된 월드 모델(Frozen LeWorldModel) 장거리 시각 계획에서 1차 자기회귀 모형 기반 잡음(`AR(1)-CEM`)을 통한 하위 목표 과도한 최적화 회피 및 계산 효율화 연구**

> *Avoiding Subgoal Over-Optimization and Accelerating Long-Horizon Visual Planning in Frozen LeWorldModel via AR(1) Temporally Correlated Noise CEM*  
> 경희대학교 소프트웨어융합대학 컴퓨터공학부 졸업논문 연구 저장소

---

## 핵심 요약 (TL;DR)

사전학습된 **LeWorldModel (`LeWM`)**과 관측 메모리 기반 **Anchored Planning (`AP-CEM`)**에서 월드 모델 가중치를 전혀 수정하지 않은 채, **`CEM`이 후보 행동을 생성할 때 1차 자기회귀 모형(`AR(1)`, $\rho = 0.75$, $\sigma_0 = 0.5$) 기반의 시간 상관 가우시안 잡음을 적용하고 `10번째 반복(iteration)`에서 조기 종료하는 단일 개입(`AR(1)-CEM`)**만으로 다음을 달성했습니다.

| 평가 과제 및 규모 | `AP-CEM (10회)` | `AP-CEM (30회)` | **`AR(1)-CEM` (제안)** | 핵심 개선 효과 |
|---|---:|---:|---:|---|
| **`Push-T` 독립 본 평가** (`n = 128`, `H = 140`) | `55.47%` (`71/128`) | `67.97%` (`87/128`) | **`67.97%` (`87/128`)** | `AP-CEM (10회)` 대비 **`+12.50%p`** (`p = 0.0037`), `30회`와 **동률** + 예측 계산량 **`66.72%` (`3.00×`) 절감**, 실행 시간 **`2.27×` 단축** |
| **`TwoRoom` 무재조정 교차 전이** (`n = 64`, `H = 100`) | `42.19%` (`27/64`) | `40.62%` (`26/64`) | **`90.62%` (`58/64`)** | `AP-CEM (30회)` 대비 **`+50.00%p`** (`32건 vs 0건`, `p < 10⁻⁹`) + 예측 계산량 **`78.97%` (`4.76×`) 절감**, 실행 시간 **`3.50×` 단축** |
| **목표 거리(`H`) 확장성** (`Push-T 25~180`, `TwoRoom 20~100`, `n = 32`) | — | — | **`10 / 10` 전 구간 1위** | 단거리부터 초장거리까지 모든 구간에서 가장 우수한 성공률 + **`66.8%~80.3%`** 계산 절감 |

---

## 왜 `AR(1)-CEM`이 효과적인가?

1. **원인 1 — 백색소음으로 인한 단기 행동 상쇄 (`AP-CEM 10회` 실패 원인):**  
   기존 `AP-CEM`은 `5 step` 행동 블록마다 독립 백색소음($\sigma_0 = 1/3$)을 뽑아 앞뒤 방향이 서로 상쇄됩니다(`5 step` 누적 변위 표준편차 `0.745`).
2. **원인 2 — 하위 목표(Subgoal)에 대한 과도한 최적화 (`AP-CEM 30회` 한계):**  
   단일 블록 분기 비교 실험(`n = 72`)에서 `10회 → 30회` 반복 연장은 모델 예측 비용을 `72/72 (100%)` 낮췄지만 닫힌 루프 성공률은 오히려 `75.00% → 65.28% (-9.72%p)`로 하락했고, 손실 사례 `7/7` 모두 노이즈가 섞인 단기 하위 목표에만 지나치게 맞추다 최종 목표에서 이탈했습니다.
3. **단일 해법 — `AR(1)-CEM`:**  
   $$z_0 = \epsilon_0, \qquad z_t = \rho\, z_{t-1} + \sqrt{1 - \rho^2}\, \epsilon_t \quad (\rho = 0.75,\; \sigma_0 = 0.5,\; t = 1, \dots, 4)$$
   각 시점의 주변 분산을 보존하면서 `5 step` 누적 변위 표준편차를 **`2.74배` (`0.745 → 2.043`, 클리핑 시 약 `2.71배`)** 확대해 `10회` 반복만으로 일관된 밀기·통과 궤적을 찾고, `10번째 반복` 조기 종료로 하위 목표 과도한 최적화를 차단합니다.

---

## 주요 실험 시각화

### 1. Push-T 독립 128개 평가 및 파레토 전선
![Push-T 128-episode Evaluation and Pareto Front](reports/figures/neon_fig2_pusht_128_main.png)

### 2. Push-T & TwoRoom 목표 거리(`H`) 10/10 전 구간 확장성
![Horizon Sweep across Push-T and TwoRoom](reports/figures/neon_fig5_horizon_sweep.png)

### 3. 실제 시뮬레이터 렌더링 궤적 비교 (`Push-T` & `TwoRoom`)
![Push-T Rendered Trajectories](reports/figures/neon_fig4_pusht_trajectories.png)
![TwoRoom Rendered Trajectories](reports/figures/neon_fig6_tworoom_trajectories.png)

---

## 최종 졸업논문 파일

- **Word 최종본 (경희대 2단 학술 양식, Keynote/Pages/Word 호환):** [`reports/thesis_neon.docx`](reports/thesis_neon.docx)
- **독립 실행 HTML (단일 파일, 그림·SVG 내장):** [`reports/thesis_neon.html`](reports/thesis_neon.html)
- **Markdown 원문:** [`reports/thesis_neon.md`](reports/thesis_neon.md)

---

## 저장소 구조

```text
├── preregistration/
│   └── final_eval_protocol.json          # Push-T 독립 128개 평가 사전등록 프로토콜
├── reports/
│   ├── thesis_neon.docx                  # 최종 졸업논문 (경희대 2단 양식)
│   ├── thesis_neon.html                  # 독립 실행 HTML 버전
│   ├── thesis_neon.md                    # Markdown 원문
│   └── figures/                          # 실험 차트, SVG 다이어그램, 실제 시뮬레이터 렌더링
├── results/
│   ├── dev_diagnosis/                    # 단일 블록 분기 비교(n=72) 및 검증셋(n=48) 결과
│   ├── final_eval_pusht/                 # Push-T 독립 본 평가(n=128) 원시 CSV 및 통계 JSON
│   ├── final_eval_tworoom/               # TwoRoom 무재조정 전이(n=64) 원시 CSV 및 통계 JSON
│   └── horizon_sweep/                    # 목표 거리(H) 10개 구간 확장성 실험 결과
└── scripts/
    ├── fast_bank.py                      # 대수적 인수분해 기반 고속 관측 메모리 검색 (300× 가속)
    ├── step7_final_eval_pusht.py         # Push-T 128개 독립 평가 실행 스크립트
    ├── step8_tworoom_scope_eval.py       # TwoRoom 64개 교차 과제 평가 스크립트
    ├── step11_horizon_sweep.py           # Push-T & TwoRoom 목표 거리(H) 확장성 평가 스크립트
    ├── build_thesis_neon.py              # 논문 Markdown/HTML 빌드 스크립트
    └── build_docx_neon.py                # 경희대 2단 양식 DOCX 빌드 스크립트
```

---

## 재현 방법 (Reproducibility)

> 사전학습된 공식 `LeWM` 가중치(`quentinll/lewm-pusht`, `quentinll/lewm-tworooms`) 및 데이터셋은 용량 문제로 `.gitignore`에 의해 제외되어 있습니다.

```bash
# 1. Push-T 독립 128개 episode 사전등록 평가
.venv/bin/python scripts/step7_final_eval_pusht.py \
  --proposed-policy colored_cem_10 --n-eval 128 \
  --policies fixed_10 proposed fixed_30

# 2. TwoRoom 무재조정 64개 episode 교차 과제 평가
.venv/bin/python scripts/step8_tworoom_scope_eval.py \
  --n-eval 64 --policies fixed_10 colored_cem_10 fixed_30

# 3. Push-T & TwoRoom 목표 거리(H) 10개 구간 확장성 평가
.venv/bin/python scripts/step11_horizon_sweep.py --tasks pusht tworoom --n-eps 32
```

---

## 참고문헌

1. D. Ha and J. Schmidhuber, *"World Models,"* arXiv:1803.10122, 2018.
2. L. Maes, Q. Le Lidec, D. Scieur, Y. LeCun, and R. Balestriero, *"LeWorldModel: Stable End-to-End Joint-Embedding Predictive Architecture from Pixels,"* arXiv:2603.19312, 2026.
3. Anchored Planning Authors, *"Aim Short to Reach Far: Your Frozen World Model Can Plan Better Than You Think,"* arXiv:2609.30036v4, 2026.
4. C. Pinneri et al., *"Sample-efficient Cross-Entropy Method for Real-time Planning (iCEM),"* CoRL 2020.
5. C. Chi et al., *"Diffusion Policy: Visuomotor Policy Learning via Action Diffusion,"* RSS 2023.
