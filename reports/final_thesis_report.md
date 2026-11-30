# 고정 잠재 세계모델(Frozen LeWorldModel) 장거리 시각 계획에서 시간 상관 색잡음 CEM을 통한 대리 목표 과최적화 회피 및 계산 효율화 연구

**Avoiding Proxy-Target Over-Optimization and Accelerating Long-Horizon Visual Planning in Frozen LeWorldModel via Temporally Correlated Colored-Noise CEM**

> **경희대학교 소프트웨어융합대학 컴퓨터공학부 졸업논문 최종보고서**  
> **작성일:** 2026년 12월 1일  
> **연구 범위:** Frozen `LeWorldModel(LeWM)` + `Anchored Planning(AP-CEM)` 추론 시점 최적화 메커니즘 규명, 단일 요인 개입 설계, 사전등록 독립 평가(`Push-T n=128`, `TwoRoom n=64`)

---

## Abstract

Frozen visual world models such as LeWorldModel (LeWM) paired with observation-only retrieval (`Anchored Planning`, AP-CEM) enable long-horizon visual manipulation and navigation without policy retraining. However, our paired reanalysis of released AP-CEM trajectories reveals a striking puzzle: tripling Cross-Entropy Method (CEM) iterations from `10` to `30` fails to improve clean success rates on Push-T (`69.53%` tie via `5` losses vs. `5` recoveries) and reduces perturbed success by `-3.12%p`, with statistically repeatable query-level directionality (`Push-T p = 0.00116`, `TwoRoom p = 0.00002`). Through single-block counterfactual branching (`n = 72` held-out states), we demonstrate that additional white-noise CEM iterations reduce predicted latent cost in `72/72` (`100%`) cases yet worsen closed-loop success (`75.0% -> 65.3%`, `7` losses, `0` recoveries) because all `7/7` loss branches move closer to the noisy retrieved proxy subgoal while diverging from the physical final goal—a mechanism we identify as **Proxy-Target Over-Optimization**. Moreover, iteration-10 online signals exhibit a **double dissociation**: standardized retrieval distance (`retrieval_dist`) predicts state hardness (`AUROC 0.924`) but not 1-block gain (`0.482`), whereas optimization-progress signals (`rel_cost_drop_5_to_10`, `mean_shift_5_to_10`, `elite_std_mean_10`) predict 1-block shift (`AUROC 0.764–0.801`) but not state hardness (`0.515–0.599`). Consequently, all five iteration-gating heuristics tested on a disjoint `48`-episode development split (`31–35/48`) underperform the `30`-iteration baseline (`37/48`). Guided by this diagnosis, we propose a single-factor, zero-retraining intervention—**Temporally Correlated Colored-Noise 10-Iteration CEM (`colored_cem_10`)**—which replaces uncorrelated white sampling noise with AR(1) temporally correlated noise (`rho = 0.75`, `init_sigma = 0.5`) across each `5`-step action block while preserving unweighted elite averaging to prevent proxy over-optimization. On a preregistered, untouched `128`-episode Push-T evaluation, `colored_cem_10` matches `fixed_30` exactly at `67.97%` (`87/128`, `0.00%p`), significantly outperforms compute-matched `fixed_10` (`55.47%`) by `+12.50%p` (`95% CI: [+4.69%p, +20.31%p]`, exact McNemar `p = 0.0037`), and reduces predicted action blocks by `66.72%` (`3.00x`, `2.27x` wall-clock speedup). Transferred without any hyperparameter retuning to `64` official held-out TwoRoom navigation episodes, `colored_cem_10` boosts success from `40.62%` (`fixed_30`) and `42.19%` (`fixed_10`) to `90.62%` (`58/64`, `+50.00%p`, `32` wins vs. `0` losses, `p < 10^-9`) while cutting predicted action blocks by `78.97%` (`4.76x`).

**Keywords:** Visual World Model, LeWorldModel (LeWM), Anchored Planning, Cross-Entropy Method (CEM), Colored Noise, Proxy-Target Over-Optimization, Long-Horizon Planning

---

## 핵심 요약 (Executive Summary)

- **핵심 연구 질문 (1문장):** 고정된 `LeWorldModel(LeWM)` 장거리 시각 계획(`Anchored Planning`)에서 반복 횟수 증가가 왜 대리 목표 과최적화를 유발하며, `encoder`·`predictor` 가중치를 전혀 수정하지 않는 단일 최적화기 개입만으로 계산량을 대폭 줄이면서 성능을 보존 또는 향상할 수 있는가?
- **가설 최종 판정:** **지지 (Supported)** — 개발셋(`n=48`)에서 유형 B 기준(`고정 30회` 대비 손실 `-2.1%p` 이내 + 계산량 `40%` 이상 절감)을 완전 동률(`0.00%p`)과 `67.2%` 계산 절감으로 통과했고, 사전등록 독립 `Push-T` 본 평가(`n=128`)에서 동일 계산 기준선(`fixed_10`) 대비 **`+12.50%p` (`p = 0.0037`)** 및 **`66.72%` 계산 절감**, 무재조정 `TwoRoom` 범위 검증(`n=64`)에서 `fixed_30` 대비 **`+50.00%p` (`p < 10^-9`)** 및 **`78.97%` 계산 절감**을 입증함.

| 평가 과제 및 규모 | 정책 이름(코드명) | 성공률 | `고정 10회` 대비 | `고정 30회` 대비 | 평균 예측 `action block` | 계산량 절감 (vs 30회) | 평균 실행 시간 |
|---|---|---:|---:|---:|---:|---:|---:|
| **`Push-T` 독립 본 평가** (`n=128`) | `고정 10회 반복 기준 정책(fixed_10)` | `71/128` (`55.47%`) | `0.00%p` | `-12.50%p` | `122,402개` | `63.17%` | `6.69초` |
| **`Push-T` 독립 본 평가** (`n=128`) | `동일 예측량 무작위 연장 대조 정책(random_matched)` | `78/128` (`60.94%`) | `+5.47%p` | `-7.03%p` | `152,211개` | `54.19%` | `7.73초` |
| **`Push-T` 독립 본 평가** (`n=128`) | `고정 30회 반복 기준 정책(fixed_30)` | `87/128` (`67.97%`) | `+12.50%p` | `0.00%p` | `332,300개` | `0.00%` | `14.26초` |
| **`Push-T` 독립 본 평가** (`n=128`) | **`시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)`** | **`87/128` (`67.97%`)** | **`+12.50%p` (`p=0.0037`)** | **`0.00%p` (동률)** | **`110,605개`** | **`66.72%` (`3.00배`)** | **`6.29초` (`2.27배`)** |
| **`TwoRoom` 범위 검증** (`n=64`) | `고정 10회 반복 기준 정책(fixed_10)` | `27/64` (`42.19%`) | `0.00%p` | `+1.56%p` | `90,435개` | `67.10%` | `4.85초` |
| **`TwoRoom` 범위 검증** (`n=64`) | `고정 30회 반복 기준 정책(fixed_30)` | `26/64` (`40.62%`) | `-1.56%p` | `0.00%p` | `274,842개` | `0.00%` | `11.75초` |
| **`TwoRoom` 범위 검증** (`n=64`) | **`시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)`** | **`58/64` (`90.62%`)** | **`+48.44%p` (`p<10^-9`)** | **`+50.00%p` (`p<10^-9`)** | **`57,789개`** | **`78.97%` (`4.76배`)** | **`3.36초` (`3.50배`)** |

---

## Ⅰ. 서론

### 1. 연구 배경 및 공개 연구가 보여준 사실

픽셀 관측만으로 환경의 동역학을 잠재 공간에서 예측하는 시각 세계모델(Visual World Model)은 별도의 강화학습 정책 재학습 없이도 추론 시점 계획(Inference-Time Planning)을 통해 다양한 조작 및 내비게이션 과제를 수행할 수 있다. 최근 제안된 **LeWorldModel (`LeWM`, Maes et al., 2026)**은 Joint-Embedding Predictive Architecture (`JEPA`) 기반의 경량 잠재 세계모델로, `224×224` RGB 이미지와 `5 step` 단위 행동 블록(`BLOCK=5`)을 입력받아 `192`차원 잠재 상태를 예측한다. 그러나 단일 최종 목표 이미지에 직접 계획하는 기본 `LeWM`은 `100~140 step` 이상의 장거리 과제에서 목표 이미지까지의 기울기·비용 신호가 약화되어 성공률이 급락한다.

이를 해결하기 위해 **Anchored Planning (`AP-CEM`, 2026)**은 행동을 저장하지 않는 **관측 전용 기억 은행(`ObservationBank`)**에서 현재 관측과 최종 목표에 가장 유사한 과거 시연 구간 `(s, s + delta)`를 검색하고, `5 step` 뒤의 관측 프레임 `s + 5`를 단기 잠재 하위목표(subgoal)로 삼아 가우시안 교차 엔트로피 방법(`Cross-Entropy Method`, `CEM`)으로 `5 step` 행동 블록을 최적화한다. 본 연구에서는 먼저 공개 저장소(`Aim-Short-to-Reach-Far`)의 공식 재현 스크립트(`reproduce_table1.py`)를 실행해 공개 `Table 1`의 `128/128` 셀 수치가 `100%` 정확히 일치함을 검증했다(`results/public_reanalysis/table1_verified/`).

### 2. 아직 설명되지 않는 관찰: 반복 예산 증가 시 성능 정체·역전과 쿼리 반복성

공개 결과 데이터를 에피소드 단위 짝지은 비교(`scripts/step1_public_reanalysis.py`)로 재분석한 결과, 기존 연구가 설명하지 못한 두 가지 비직관적 현상이 관찰되었다.

1. **계산량 `3배` 증가에도 성공률 정체 및 하락:** `Push-T` 공식 `clean` 조건(`128개 episode`)에서 `AP-CEM`의 반복 횟수를 `10회`에서 `30회`로 `3배`(예측 `action block` `2.96배`) 늘려도 성공률은 `69.53%`로 완전히 동일했다. 더 주목할 점은 이 동률이 무변화가 아니라 **`10회`만 성공하고 `30회`에서 실패한 `5개` 손실(`10_only`)과 `30회`에서만 회복한 `5개` 복구(`30_only`)의 상쇄**라는 사실이다. 특히 외란이 포함된 `perturbed` 조건(`256개 episode`)에서는 `30회` 반복이 예측량을 `3.04배` 소모하면서도 성공률이 오히려 **`-3.12%p`** 하락했다(`22개` 손실 vs `14개` 복구).
2. **우연이 아닌 쿼리 수준의 구조적 반복성:** 조건(`clean` vs `perturbed`)을 가로질러 같은 쿼리에서 `10회`와 `30회`의 승패 방향이 일관되게 반복되는지 순열 검정(permutation test)을 수행한 결과, **`Push-T`에서 `p = 0.00116`**, **`TwoRoom`에서 `p = 0.00002`**로 통계적으로 매우 유의했다.

즉, "CEM 반복을 더 돌리면 세계모델 계획이 더 정확해진다"는 통념과 달리, **특정 상태에서는 반복을 늘릴수록 성능이 체계적으로 악화되는 구조적 메커니즘**이 존재한다.

### 3. 연구 질문과 핵심 기여

본 연구는 `LeWM`의 `encoder`와 `predictor` 가중치를 완전히 고정(`freeze`)하고 관측 전용 기억 은행 전제를 유지한 상태에서 다음 세 가지 질문에 답한다.

- **질문 1 (원인 규명):** `10회 → 30회` 반복 연장이 특정 에피소드에서 실패를 유발하는 인과적 원인은 모델 예측 오차인가, 아니면 단일 검색 앵커에 대한 **대리 목표 과최적화(Proxy-Target Over-Optimization)**인가?
- **질문 2 (대안 탐색 및 기각):** `10회` 시점의 온라인 신호로 반복 횟수를 조건부 연장하는 게이팅 정책은 이 문제를 해결할 수 있는가?
- **질문 3 (단일 개입 해결 및 범위 검증):** `5 step` 행동 블록의 표본 잡음 구조만을 바꾸는 단일 개입(`시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)`)이 `Push-T`와 `TwoRoom`에서 계산 효율과 성공률을 동시에 개선할 수 있는가?

---

## Ⅱ. 본론: 원인 분해 실험과 제안 방법

### 1. 경쟁 설명을 가르는 3단계 인과 분해 실험 (`Part A/B`)

반복 연장의 실패 원인을 가르기 위해, 기억 은행(`bank_train_episodes`, `16,688개`) 및 공개 `confirm`(`128개`)과 완전히 분리된 미사용 `Push-T` held-out 시연 풀(`450개` 적격 에피소드)에서 `48개` 개발셋과 `402개` 최종 평가 예비 풀을 무작위 분할(`seed=20261201`)했다(`results/dev_diagnosis/dev_eval_splits.json`). 이 중 개발셋 `24개 episode × 3개 시점(t=0, 35, 70) = 72개 분기 상태`에서 **단일 블록 반사실 분기 실험(`Part A/B`)**을 수행했다. 동일한 물리 상태와 동일한 `1~10회` CEM 난수 접두사에서 출발해 해당 블록만 `10회` vs `30회`로 분기하고, 이후 모든 시점은 동일한 `10회` 정책과 동일한 난수 시드로 닫힌 루프(closed-loop)를 이어갔다.

| 측정 계층 (`n = 72개 분기 상태`) | `10회 → 30회` 변화 결과 | 인과적 해석 |
|---|---|---|
| **1단계: 모델 예측 잠재 비용** | **`72/72` (`100.0%`) 감소** (평균 `-1.6235`) | 최적화기는 모든 상태에서 모델 목적함수를 충실히 최소화함 |
| **2단계: 실제 시뮬레이터 1-block 하위목표 오차** | `37/72` (`51.4%`) 개선 vs **`24/72` (`33.3%`) 악화** | 약 1/3 상태에서 모델 예측 비용 감소가 실제 잠재 오차 악화로 역전 |
| **3단계: 최종 물리 목표 닫힌 루프 성공률** | **`75.0%` (`54/72`) → `65.3%` (`47/72`, `-9.72%p`)** | **`7개` 손실 vs `0개` 복구** — 단일 블록 연장이 순손실 유발 |

결정적으로, **손실이 발생한 `7/7` 분기 상태(모두 초기·중기 `t=0, 35`)에서 `30회` 반복은 검색된 대리 하위목표(`s1 + 5`)에는 실제로 더 가까워졌으나(`delta_exact_subgoal_cost < 0`, 중앙값 `-1.45`), 최종 물리 목표와의 오차는 오히려 증가(`+1.41`, `+1.76` 등)했다.** 이는 굿하트의 법칙(Goodhart's Law)에 해당하는 **대리 목표 과최적화(Proxy-Target Over-Optimization)**의 직접적 증거다.

동시에 `10회` 시점에서 계산 가능한 온라인 신호들의 판별력을 분석한 결과(`Part B`, 그림 1(b)), 뚜렷한 **이중 해리(Double Dissociation)**가 관찰되었다.

- **`가장 가까운 과거 기억 구간과의 표준화 잠재 거리(retrieval_dist)`**: 상태 자체의 난이도(`both_fail`)를 **`AUROC 0.924`**로 매우 정확히 예측하지만, `30회` 연장의 1-block 개선 여부는 **`AUROC 0.482`**로 무작위 수준이었다.
- **최적화 진행 신호들** — `5회에서 10회 반복 사이의 초기 비용 대비 예측 비용 감소율(rel_cost_drop_5_to_10)` (`AUROC 0.801`), `5회에서 10회 반복 사이의 상위 30개 행동 평균 이동 거리(mean_shift_5_to_10)` (`AUROC 0.785`), `10회 반복 시점 상위 30개 후보 행동의 평균 표준편차(elite_std_mean_10)` (`AUROC 0.764`) — 은 반대로 1-block 행동 이동·하위목표 개선은 잘 예측하나 상태 난이도(`both_fail AUROC 0.515~0.599`)는 예측하지 못했다.

![그림 1: 개발셋 가설 탐색 역-U자 곡선 및 10회 시점 온라인 신호 이중 해리](figures/fig1_causal_and_signals.png)

### 2. 개발셋(`n=48`) 가설 검증 및 기각 과정: 반복 횟수 게이팅의 구조적 한계

개발셋 `48개 episode` 전체에서 기준선 성능은 `고정 10회 반복 정책(fixed_10)` `33/48` (`68.75%`, `111,137개 block`), `고정 30회 반복 정책(fixed_30)` `37/48` (`77.08%`, `309,631개 block`), 그리고 `14.4%` 확률로 무작위 연장하는 `동일 예측량 무작위 연장 대조 정책(random_matched)` `36/48` (`75.00%`, `137,758개 block`)이었다.

본 연구는 가설 설정 → 개발셋 `48개` 실험 → 실패 원인 분석 → 다음 가설 설계 루프를 수행하며, 단순 반복 횟수 게이팅(H1~H3b)부터 최적화기 내부 개선(H4), 다중 앵커·다중 지평선·후퇴 지평선(H5~H7)까지 체계적으로 검증했다.

| 가설 ID | 정책 이름(코드명) | 개발셋 성공 (`n=48`) | `고정 30회` 대비 | 평균 예측 `block` (절감률) | 판정 및 핵심 원인 |
|---|---|---:|---:|---:|---|
| **H1** | `행동 이동 거리 기반 반복 연장 정책(gate_mean_shift_5_to_10)` | `31/48` (`64.58%`) | `-12.50%p` | `146,513개` (`52.7%`) | **기각** — 불안정 고이동 구간에 `30회` 집중 시 대리 목표 과최적화 악화 (`random` 대비 `-10.42%p`) |
| **H2a** | `신뢰·안정 구간 반전 연장 정책(gate_trust_stable)` | `33/48` (`68.75%`) | `-8.33%p` | `158,262개` (`48.9%`) | **기각** — 반전으로 H1 대비 `+4.17%p` 회복했으나 기준(`36/48`) 미달 |
| **H2b** | `저이동 상위 25% 구간 반전 연장 정책(gate_low_shift_q25)` | `34/48` (`70.83%`) | `-6.25%p` | `157,010개` (`49.3%`) | **기각** — H1 대비 `+6.25%p` 방향 반전 확인, 기준 미달 |
| **H3a** | `목표 근접 시간창 연장 정책(gate_goal_window)` | `32/48` (`66.67%`) | `-10.42%p` | `168,699개` (`45.5%`) | **기각** — 후반부(`0.7H~1.2H`) 집중 연장만으로 초반 접촉 이탈 복구 불가 |
| **H3b** | `주기적 4회 중 1회 연장 정책(periodic_1in4)` | `35/48` (`72.92%`) | `-4.17%p` | `159,633개` (`48.4%`) | **기각** — 비선택적 주기 연장이 모든 조건부 게이팅을 상회했으나 여전히 기준 미달 |
| **H4a** | `색잡음·엘리트보존·MPPI 10회 정책(icem_mppi_10)` | `36/48` (`75.00%`) | `-2.08%p` | `105,383개` (`66.0%`) | **유형 B 통과** — `fixed_10` 대비 `+6.25%p`, `66.0%` 절감 |
| **H4b** | `색잡음·엘리트보존·MPPI 15회 정책(icem_mppi_15)` | `32/48` (`66.67%`) | `-10.42%p` | `165,542개` (`46.5%`) | **기각** — 빠른 수렴 최적화기의 `15회` 연장이 대리 목표 과최적화 유발 (`-8.33%p`) |
| **H4-최적** | **`시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)`** | **`37/48` (`77.08%`)** | **`0.00%p`** | **`101,568개` (`67.2%`)** | **채택 (최우수)** — `fixed_30`과 완전 동률, `fixed_10` 대비 `+8.33%p`, `67.2%` 계산 절감 |
| **H5** | `상위 4개 다중 앵커 합의 10회 정책(multi_anchor_icem_10)` | `33/48` (`68.75%`) | `-8.33%p` | `108,635개` (`64.9%`) | **기각** — 서로 다른 4개 궤적의 잠재 벡터 평균이 비물리적 중간점으로 흐려짐 |
| **H6a–c** | `다중 지평선 검색(adaptive_horizon)` 및 `색잡음 20회(colored_cem_20)` | `27~30/48` (`56.3~62.5%`) | `-14.6~-20.8%p` | `115,702~229,702개` | **기각** — `colored_cem_20`(`30/48`)에서 순수 색잡음의 역-U자 과최적화 재입증 |
| **H7a–c** | `후퇴 지평선 3-step(receding3)` 및 `최종 목표 정규화(goal_reg)` | `31~33/48` (`64.6~68.8%`) | `-8.3~-12.5%p` | `110,324~185,811개` | **기각** — `5-step` 앵커 정렬 붕괴 및 장거리 장애물 직선 끌림 발생 |

### 3. 제안 방법: `시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)`

기존 `AP-CEM`(`gaussian_cem.py`)은 `5 step` 행동 블록(`BLOCK=5`)의 각 시점마다 서로 독립인 백색 가우시안 잡음(`sigma = 1/3`)을 샘플링한다. 그러나 연속 제어 과제에서 `5`개의 독립 잡음을 합산하면 방향이 서로 상쇄되어 누적 변위의 표준편차가 $\sqrt{5} \cdot (1/3) \approx 0.745$에 불과하다. 이로 인해 `고정 10회 반복 정책(fixed_10)`은 일관된 밀기·이동 궤적을 충분히 탐색하지 못하고 정체된다.

반면, 엘리트 보존(`keep_elites`)과 MPPI 지수 가중치를 함께 넣은 `icem_mppi_15`(`32/48`)나 반복을 `20회`로 늘린 `colored_cem_20`(`30/48`)이 급락한 결과는 **단일 검색 앵커에 지나치게 공격적으로 수렴하면 대리 목표 과최적화가 폭발한다**는 사실을 보여준다.

따라서 본 연구는 `encoder`·`predictor`·관측 목표 잠재 상태·비중 없는 엘리트 평균 업데이트를 `100%` 그대로 보존하면서, 오직 후보 행동의 표본 잡음만 **1차 자기회귀(AR(1)) 시간 상관 색잡음(`rho = 0.75`, 초기 표준편차 `init_sigma = 0.5`)**으로 교체하고 반복 횟수를 **`10회`**로 고정하는 단일 요인 개입 **`시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)`**을 제안한다.

$$\epsilon_0 \sim \mathcal{N}(0, I), \qquad \epsilon_t = \rho \cdot \epsilon_{t-1} + \sqrt{1 - \rho^2} \cdot \eta_t \quad (\eta_t \sim \mathcal{N}(0, I),\; t = 1, \dots, 4,\; \rho = 0.75)$$

이 단일 변경은 각 시점의 주변 분산($\text{Var}(\epsilon_t) = 1$)을 유지하면서 `5 step` 누적 변위 표준편차를 백색잡음 대비 약 **`2.7배`($0.745 \rightarrow 2.02$)** 확대한다. 결과적으로 `10회 반복`만으로 물리적으로 일관된 접촉·이동 궤적을 탐색하면서도, 비중 없는 엘리트 평균과 `10회` 절단이 자연스러운 정규화 역할을 해 대리 목표 과최적화를 차단한다.

---

## Ⅲ. 실험 및 결과

### 1. 사전등록 프로토콜, 고속 검색 엔진 및 하드웨어 환경

개발셋 과적합을 원천 차단하기 위해, `colored_cem_10`을 단일 최종 정책으로 확정한 직후 단 한 건의 평가도 실행하기 전에 `preregistration/final_eval_protocol.json`을 작성·고정했다. `Push-T` 주 평가는 개발셋과 완전히 분리된 예비 풀(`402개`)에서 `seed=20261202`로 추출한 **`128개` 미사용 held-out episode**(`horizon=140 step`, `action block=5 step`, `replan=5 step`, `budget=280 step`, `25%` 중첩 기억 은행 `4,172개 episode = 520,071 프레임`)를 대상으로 했다. 모든 실험은 **Apple M5 Pro (48 GB RAM, Metal MPS, `torch 2.7.1`, `torch.set_num_threads(4)`)**에서 수행했으며, 대수적 인수분해 기반 `FastObservationBank` (`scripts/fast_bank.py`)를 구현해 공식 `ObservationBank.nearest_topk` 대비 **`top-8` 인덱스 `100%` 일치(`max_val_diff = 3.05e-05`)**를 유지하면서 검색 속도를 **`300배`**(에피소드 종단 속도 `12배`) 가속했다.

### 2. 주 평가: `Push-T` 미사용 독립 `128개 episode` 짝지은 결과

사전등록된 `128개 episode`에서 4개 정책을 동일한 초기 상태·목표·에피소드 난수 시드로 짝지어 평가한 결과는 다음과 같다(`results/final_eval_pusht/final_eval_summary.json`, 그림 2).

| 정책 이름(코드명) | 성공률 (`n=128`) | 평균 예측 `action block` | 중앙값 예측 `block` | 계산 절감 (vs 30회) | 평균 실행 시간 | 평균 소요 `step` |
|---|---:|---:|---:|---:|---:|---:|
| `고정 10회 반복 기준 정책(fixed_10)` | `71/128` (`55.47%`) | `122,401.9개` | `90,060개` | `63.17%` | `6.69초` | `203.01 step` |
| `동일 예측량 무작위 연장 대조 정책(random_matched)` | `78/128` (`60.94%`) | `152,210.8개` | `120,056개` | `54.19%` | `7.73초` | `193.96 step` |
| `고정 30회 반복 기준 정책(fixed_30)` | `87/128` (`67.97%`) | `332,300.4개` | `252,056개` | `0.00%` | `14.26초` | `183.60 step` |
| **`시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)`** | **`87/128` (`67.97%`)** | **`110,604.9개`** | **`84,056개`** | **`66.72%` (`3.00배`)** | **`6.29초` (`2.27배`)** | **`183.16 step`** |

| 짝지은 비교 (`n=128`) | 성공률 차이 | 95% Bootstrap CI (`10,000회`) | 동시 성공 / 제안만 성공 / 비교만 성공 / 동시 실패 | 정확 McNemar `p` |
|---|---:|---:|:---:|---:|
| **`colored_cem_10` vs `fixed_10`** | **`+12.50%p`** | **`[+4.69%p, +20.31%p]`** | `65 / 22 / 6 / 35` | **`0.0037`** |
| **`colored_cem_10` vs `fixed_30`** | **`0.00%p`** | `[-7.81%p, +7.03%p]` | `75 / 12 / 12 / 29` | `1.0000` |
| **`colored_cem_10` vs `random_matched`** | **`+7.03%p`** | `[-1.56%p, +15.62%p]` | `67 / 20 / 11 / 30` | `0.1496` |
| `fixed_30` vs `fixed_10` | `+12.50%p` | `[+3.91%p, +21.09%p]` | `62 / 25 / 9 / 32` | `0.0090` |

![그림 2: Push-T 독립 128개 episode 성공률 및 계산량-성공률 파레토 전선](figures/fig2_pusht_128_main.png)

- **핵심 관찰:** `colored_cem_10`은 동일한 `10회 반복` 계산 예산의 `fixed_10` 대비 **`+12.50%p` (`22승 6패`, `p = 0.0037`)**의 통계적으로 유의한 성공률 향상을 달성하면서, 에피소드를 더 빨리 완료하기 때문에 평균 예측 `action block` 수도 `9.6%` 더 적었다(`110,605개` vs `122,402개`). 동시에 `fixed_30`과 **`67.97%` 완전 동률(`0.00%p`)**을 유지하면서 예측 계산량을 **`66.72%` (`3.00배`)** 절감하고 실제 실행 시간을 **`2.27배`** 단축했다(`6.29초` vs `14.26초`).

### 3. 교차 과제 범위·한계 검증: `TwoRoom` 공식 held-out `64개 episode`

`Push-T`에서 확정한 `colored_cem_10` (`rho=0.75, init_sigma=0.5, 10회`)의 하이퍼파라미터를 **단 하나도 수정하지 않고**, 공식 `quentinll/lewm-tworooms` 가중치(`weights.pt`, SHA256 검증 일치)와 `tworoom.h5`(`25%` 기억 은행 `2,000개 episode = 184,502 프레임`) 기반의 공식 held-out `confirm` **`64개 episode`**(`horizon=100 step`, `budget=200 step`, 성공 기준 `distance_to_target < 16.0`)에 그대로 적용했다(`results/final_eval_tworoom/tworoom_scope_summary.json`, 그림 3).

| 정책 이름(코드명) (`TwoRoom`, `n=64`) | 성공률 | `fixed_30` 대비 차이 (95% CI) | 승/패 (`colored` vs 대조) | 정확 McNemar `p` | 평균 예측 `block` (절감률) | 평균 실행 시간 |
|---|---:|---:|:---:|---:|---:|---:|
| `고정 10회 반복 기준 정책(fixed_10)` | `27/64` (`42.19%`) | `+1.56%p` | — | — | `90,435개` (`67.10%`) | `4.85초` |
| `고정 30회 반복 기준 정책(fixed_30)` | `26/64` (`40.62%`) | `0.00%p` | — | — | `274,842개` (`0.00%`) | `11.75초` |
| **`시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)`** | **`58/64` (`90.62%`)** | **`+50.00%p` (`[+37.50, +62.50]`)** | **`32승 0패`** (`fixed_10` 대비 `31승 0패`) | **`< 10^-9`** | **`57,789개` (`78.97%`, `4.76배`)** | **`3.36초` (`3.50배`)** |

![그림 3: Push-T 및 TwoRoom 과제 간 성공률 일반화 및 계산량 절감 비교](figures/fig3_tworoom_scope.png)

- **왜 `TwoRoom`에서 `+50.00%p` (`32승 0패`)의 극적 향상이 나타났는가:** `TwoRoom`은 초기 거리 약 `125 px` 떨어진 두 방을 문을 통과해 연속 이동하는 과제다. 백색잡음(`SIGMA=1/3`)에서는 `5 step` 이동 방향이 상쇄되어 반복을 `10회 → 30회`로 늘려도 성공률이 `42.19% → 40.62%` (`-1.56%p`)로 전혀 개선되지 않았다. 반면 `colored_cem_10`은 `5 step` 동안 일관된 방향의 변위를 생성해 방 통과 정체를 근본적으로 해소했고, 그 결과 **성공률을 `2.23배`(`40.62% → 90.62%`) 끌어올리면서 예측 계산량은 `78.97%` (`4.76배`) 절감**했다.

### 4. 대표 짝지은 궤적 정성 분석 (`Push-T` 실제 시뮬레이터 렌더링)

그림 4는 독립 `128개 episode` 평가 중 두 가지 대표 사례를 실제 `Push-T` 시뮬레이터 프레임으로 비교한 결과다.

- **사례 A (복구·우위 사례, `Ep #17864`, `Ordinal 105`):** 동일한 시작 상태에서 `colored_cem_10`은 `t=50`까지 T-블록을 부드럽게 회전·정렬한 뒤 **`103 step` 만에 목표 이미지와 정확히 일치시키며 성공**했다. 반면 `fixed_10`과 `fixed_30`은 백색잡음의 불연속적 접촉으로 블록에서 이탈해 `280 step`까지 정체·실패했다.
- **사례 B (공통 한계 사례, `Ep #10282`, `Ordinal 1`):** `colored_cem_10`, `fixed_10`, `fixed_30` 세 정책 모두 `t=140` 이후 목표 근처에서 T-블록 옆에 멈춘 채 `280 step`까지 복구하지 못했다. 이는 최적화기 문제가 아니라 고정된 세계모델의 미세 접촉 표현 오차 및 `t ≥ 135` 이후 `rem = 5`로 고정되는 단일 앵커 검색 한계를 보여준다.

![그림 4: Push-T 독립 128개 평가 대표 짝지은 궤적 비교](figures/fig4_pusht_trajectories.png)

### 5. 관찰 사실과 해석의 엄격한 분리

| 구분 | 내용 |
|---|---|
| **직접 관찰된 사실 (Observed Facts)** | ① `Part A` (`n=72`)에서 `10→30회` 연장은 모델 예측 비용을 `72/72` 감소시켰으나 닫힌 루프 성공률을 `75.0% → 65.3%`로 낮췄으며 `7/7` 손실 모두 대리 하위목표 오차는 감소했다. ② `Push-T` 독립 `128개`에서 `colored_cem_10`은 `fixed_10` 대비 `+12.50%p` (`p=0.0037`), `fixed_30` 대비 `0.00%p` 및 `-66.72%` 예측량을 기록했다. ③ `TwoRoom` `64개`에서 `colored_cem_10`은 `fixed_30` 대비 `+50.00%p` (`32승 0패`, `p<10^-9`) 및 `-78.97%` 예측량을 기록했다. |
| **메커니즘 해석 (Interpretations)** | ① `fixed_10`의 저성능은 백색잡음의 `5 step` 방향 상쇄 때문이며, `icem_mppi_15` (`32/48`)와 `colored_cem_20` (`30/48`)의 하락은 단일 앵커 대리 목표 과최적화 때문이다. ② `colored_cem_10`은 시간 상관 탐색으로 `10회` 내 유효 궤적을 확보하고, 비중 없는 평균과 `10회` 절단으로 과최적화를 피하는 최적 균형점이다. |

---

## Ⅳ. 결론 및 향후 연구 방향

### 1. 효과가 성립하는 범위와 한계

본 연구는 고정 `LeWorldModel(LeWM)` 장거리 시각 계획에서 **왜 반복 횟수 증가가 역효과를 내는지(대리 목표 과최적화)**를 인과적으로 규명하고, 모델 가중치를 전혀 수정하지 않는 단일 최적화기 개입 **`시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)`**으로 두 가지 벤치마크에서 뚜렷한 개선을 입증했다.

- **효과가 강하게 성립하는 범위:** `Push-T`(비파지 접촉 밀기)와 `TwoRoom`(연속 2D 방 통과 내비게이션)처럼 `5 step` 행동 블록 내에서 **방향 일관성이 중요한 연속 제어 과제**에서는 하이퍼파라미터 재조정 없이도 `66.7%~79.0%`의 계산량 절감(`3.0~4.8배`)과 `fixed_10` 대비 `+12.5%p ~ +48.4%p`의 대폭적인 성공률 향상이 성립한다.
- **명확한 한계 및 향후 연구:**
  1. **이산적 전환 채널이 섞인 과제(`OGBench-Cube` 등):** 로봇팔 끝점 이동(`x, y, z`)에는 시간 상관 색잡음이 유리하지만, **그리퍼 개폐(open/close)**처럼 `1~2 step` 내 급격한 전환이 필요한 채널에 동일한 `rho=0.75`를 적용하면 반응이 둔해질 수 있으므로 채널별 상관계수 분리가 필요하다.
  2. **고정 세계모델·단일 앵커의 성능 상한:** `Push-T` 독립 평가에서 `colored_cem_10`과 `fixed_30` 모두 실패한 `29/128` (`22.7%`) 사례는 최적화기 개입만으로는 돌파하기 어렵다(가설 H5~H7 기각으로 확인). 향후에는 고정 모델 위에서 검색 지평선 정규화 보정 및 저비용 역동역학(IDM) 결합을 탐구할 필요가 있다.

### 2. 논문에 바로 활용 가능한 Results / Discussion 요약 문단

> **Results (바로 인용 가능):** 사전등록된 미사용 `Push-T` `128개 episode` 독립 평가에서, 제안한 `시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)`은 `67.97%` (`87/128`)의 성공률을 기록해 `고정 30회 반복 기준 정책(fixed_30)`(`67.97%`, `87/128`)과 완전히 동일한 성능을 유지하면서 평균 예측 `action block` 수를 `66.72%` (`332,300개 → 110,605개`, `3.00배`) 절감하고 실행 시간을 `2.27배` 단축했다(`14.26초 → 6.29초`). 동일 `10회 반복` 기준선인 `fixed_10`(`55.47%`, `71/128`) 대비로는 `+12.50%p` (`95% CI: [+4.69%p, +20.31%p]`, `22승 6패`, 정확 McNemar `p = 0.0037`)의 통계적으로 유의한 향상을 달성했다. 나아가 하이퍼파라미터 재조정 없이 전이한 `TwoRoom` 공식 held-out `64개 episode` 평가에서는 성공률을 `40.62%` (`fixed_30`)에서 `90.62%` (`58/64`, `+50.00%p`, `32승 0패`, `p < 10^-9`)로 끌어올리며 예측 계산량을 `78.97%` (`4.76배`) 절감했다.

> **Discussion (바로 인용 가능):** 개발셋 단일 블록 반사실 분기(`n=72`)와 반복 횟수 절제 실험(`colored_cem_10` `77.08%` → `icem_mppi_15` `66.67%` → `colored_cem_20` `62.50%`)은 고정 `LeWM` 계획의 핵심 병목이 '최적화기 수렴 부족'이 아니라 **'백색잡음의 단기 변위 상쇄'와 '단일 앵커 대리 목표 과최적화' 사이의 균형**임을 보여준다. 따라서 반복 횟수를 늘리거나 공격적 엘리트 보존을 추가하는 대신, 표본 잡음의 시간 상관성만을 높여 `10회` 내에 일관된 물리 궤적을 확보하는 단일 개입이 계산 효율과 일반화 성능 모두에서 가장 견고한 해법으로 작용한다.

### 3. 재현성 명령어 및 핵심 산출물 목록

- **코드·가중치 무결성:** `repos/le-wm` (`8edfeb336732b5f3ce7b8b210d0ba370a09e2cac`), `repos/Aim-Short-to-Reach-Far` (`984327424ca7a2e52c75a8279197750d9d0b7c8e`), `Push-T weights.pt` (SHA256 `48938400...47fb15b607`), `TwoRoom weights.pt` (SHA256 `566f2236...cafca810f7dd`).
- **핵심 재현 명령어:**
  - `Push-T` 독립 `128개 episode` 본 평가: `.venv/bin/python scripts/step7_final_eval_pusht.py --proposed-policy colored_cem_10 --n-eval 128 --policies fixed_10 proposed random_matched fixed_30`
  - `TwoRoom` 교차 과제 `64개 episode` 평가: `.venv/bin/python scripts/step8_tworoom_scope_eval.py --n-eval 64 --policies fixed_10 colored_cem_10 fixed_30`
  - 논문 그림 및 대표 궤적 생성: `MPLCONFIGDIR=/tmp/mpl .venv/bin/python scripts/step9_make_figures.py && MPLCONFIGDIR=/tmp/mpl .venv/bin/python scripts/step9b_render_trajectories.py`

---

## 참고문헌

1. Maes, L., Lempereur, Q., et al. (2026). *LeWorldModel: Stable End-to-End Joint-Embedding Predictive Architecture from Pixels*. arXiv:2603.19312.
2. Anchored Planning Authors (2026). *Aim Short to Reach Far: Observation-Only Anchored Planning for Frozen Visual World Models*. arXiv:2609.30036v4.
3. Metro-WM Authors (2026). *Metro-WM: Metropolis-Hastings Planning in Latent World Models*. arXiv:2609.31868.
4. Pinneri, C., Sawant, S., Blaes, S., Achterhold, J., Stueckler, J., Rolinek, M., & Martius, G. (2020). *Sample-efficient Cross-Entropy Method for Real-time Planning (iCEM)*. Conference on Robot Learning (CoRL 2020).
5. Hansen, N., Su, H., & Wang, X. (2024). *TD-MPC2: Scalable, Robust World Models for Continuous Control*. International Conference on Learning Representations (ICLR 2024).
6. Zhou, G., Pan, H., LeCun, Y., & Pinto, L. (2024). *DINO-WM: World Models on Pre-trained Visual Features enable Zero-shot Planning*. arXiv:2411.04983.
7. Chi, C., Feng, S., Du, Y., Xu, Z., Cousineau, E., Burchfiel, B., & Song, S. (2023). *Diffusion Policy: Visuomotor Policy Learning via Action Diffusion (Push-T Benchmark)*. Robotics: Science and Systems (RSS 2023).
