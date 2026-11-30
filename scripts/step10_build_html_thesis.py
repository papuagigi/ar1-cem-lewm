"""Step 10: Build self-contained Kyung Hee Univ graduation thesis HTML (reports/final_thesis_report.html)
with base64-embedded PNG figures, inline SVG mechanism diagram, and print-ready A4 styling.
"""
import base64
from pathlib import Path

FIG_DIR = Path("reports/figures")
OUT_HTML = Path("reports/final_thesis_report.html")


def img_b64(name: str) -> str:
    data = (FIG_DIR / name).read_bytes()
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def main():
    f1 = img_b64("fig1_causal_and_signals.png")
    f2 = img_b64("fig2_pusht_128_main.png")
    f3 = img_b64("fig3_tworoom_scope.png")
    f4 = img_b64("fig4_pusht_trajectories.png")

    svg_diagram = """
    <svg viewBox="0 0 880 265" width="100%" xmlns="http://www.w3.org/2000/svg" style="background:#f8fafc;border:1px solid #cbd5e1;border-radius:8px;margin:10px 0;">
      <defs>
        <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#334155"/>
        </marker>
        <marker id="arrb" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#1d4ed8"/>
        </marker>
      </defs>
      <text x="440" y="24" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">고정 LeWM 추론 파이프라인과 단일 요인 개입(colored_cem_10) 메커니즘 비교</text>

      <!-- Frozen modules row -->
      <rect x="20" y="42" width="155" height="62" rx="7" fill="#e2e8f0" stroke="#475569" stroke-width="1.3"/>
      <text x="97" y="66" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">관측 입력 (RGB)</text>
      <text x="97" y="84" text-anchor="middle" font-size="10" fill="#334155">현재 관측 + 최종 목표</text>
      <text x="97" y="97" text-anchor="middle" font-size="9.5" fill="#475569">(Frozen Encoder, 192-D)</text>

      <line x1="175" y1="73" x2="215" y2="73" stroke="#334155" stroke-width="1.6" marker-end="url(#arr)"/>

      <rect x="218" y="42" width="190" height="62" rx="7" fill="#e2e8f0" stroke="#475569" stroke-width="1.3"/>
      <text x="313" y="64" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">관측 기억 은행 검색</text>
      <text x="313" y="81" text-anchor="middle" font-size="10" fill="#334155">FastObservationBank (25%)</text>
      <text x="313" y="96" text-anchor="middle" font-size="9.5" fill="#475569">단기 잠재 하위목표 s1+5 (불변)</text>

      <line x1="408" y1="73" x2="452" y2="73" stroke="#334155" stroke-width="1.6" marker-end="url(#arr)"/>

      <!-- Baseline box -->
      <rect x="455" y="38" width="405" height="82" rx="7" fill="#fef2f2" stroke="#dc2626" stroke-width="1.3" stroke-dasharray="4,2"/>
      <text x="657" y="56" text-anchor="middle" font-size="11.5" font-weight="700" fill="#991b1b">기존 AP-CEM (백색잡음, sigma=1/3)</text>
      <text x="657" y="74" text-anchor="middle" font-size="10" fill="#7f1d1d">5 step 독립 백색잡음 → 누적 변위 상쇄 (Std ≈ 0.75)</text>
      <text x="657" y="91" text-anchor="middle" font-size="10" fill="#7f1d1d">• 10회: 탐색 부족 (Push-T 55.5%, TwoRoom 42.2%)</text>
      <text x="657" y="108" text-anchor="middle" font-size="10" fill="#7f1d1d">• 30회: 계산 3배 (332k blocks) + 대리 목표 과최적화 위험</text>

      <!-- Proposed box -->
      <path d="M 313 104 L 313 185 L 452 185" fill="none" stroke="#1d4ed8" stroke-width="1.8" marker-end="url(#arrb)"/>
      <rect x="455" y="135" width="405" height="112" rx="8" fill="#eff6ff" stroke="#2563eb" stroke-width="2"/>
      <text x="657" y="156" text-anchor="middle" font-size="12" font-weight="700" fill="#1e3a8a">제안 개입: 시간 상관 색잡음 단독 10회 CEM (colored_cem_10)</text>
      <text x="657" y="175" text-anchor="middle" font-size="10.2" fill="#1e40af">단일 변경: AR(1) 색잡음 (rho=0.75, init_sigma=0.5) → 5 step 누적 변위 2.7배 확대</text>
      <text x="657" y="193" text-anchor="middle" font-size="10.2" fill="#1e40af">유지 항목: Frozen Predictor + 비중 없는 엘리트 평균 + 10회 절단 (과최적화 차단)</text>
      <text x="657" y="214" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1d4ed8">Push-T (n=128): 67.97% (30회 동률, 10회 대비 +12.50%p, 계산 -66.7%)</text>
      <text x="657" y="233" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1d4ed8">TwoRoom (n=64): 90.62% (30회 대비 +50.00%p, 32승 0패, 계산 -79.0%)</text>

      <!-- Frozen predictor badge -->
      <rect x="20" y="142" width="255" height="98" rx="7" fill="#f1f5f9" stroke="#64748b" stroke-width="1.2"/>
      <text x="147" y="164" text-anchor="middle" font-size="11.2" font-weight="700" fill="#0f172a">엄격한 제약 조건 (Zero-Retraining)</text>
      <text x="147" y="184" text-anchor="middle" font-size="10" fill="#334155">• Encoder / Predictor 가중치 100% 고정</text>
      <text x="147" y="201" text-anchor="middle" font-size="10" fill="#334155">• 관측 전용 기억 은행 (행동 라벨 미사용)</text>
      <text x="147" y="218" text-anchor="middle" font-size="10" fill="#334155">• 추가 신경망·보조 학습 비용 0%</text>
      <text x="147" y="234" text-anchor="middle" font-size="9.5" fill="#475569">• 과제 간 하이퍼파라미터 무재조정 전이</text>
    </svg>
    """

    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>고정 잠재 세계모델(Frozen LeWorldModel) 장거리 시각 계획에서 시간 상관 색잡음 CEM을 통한 대리 목표 과최적화 회피 및 계산 효율화 연구</title>
<style>
  :root {{
    --ink: #0f172a;
    --muted: #475569;
    --accent: #1d4ed8;
    --bg-soft: #f8fafc;
    --border: #cbd5e1;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Apple SD Gothic Neo", "Pretendard", "Noto Sans KR", -apple-system, BlinkMacSystemFont, sans-serif;
    color: var(--ink);
    background: #f1f5f9;
    line-height: 1.65;
    margin: 0;
    padding: 24px 16px;
    font-size: 14.5px;
  }}
  .paper {{
    max-width: 1020px;
    margin: 0 auto;
    background: #ffffff;
    padding: 44px 52px;
    box-shadow: 0 8px 30px rgba(15, 23, 42, 0.08);
    border-radius: 10px;
  }}
  .header-block {{
    text-align: center;
    border-bottom: 2px solid #0f172a;
    padding-bottom: 20px;
    margin-bottom: 24px;
  }}
  .uni-tag {{
    font-size: 12px;
    letter-spacing: 0.08em;
    color: var(--muted);
    font-weight: 700;
    margin-bottom: 8px;
  }}
  h1.ko-title {{
    font-size: 22px;
    line-height: 1.38;
    margin: 6px 0 8px;
    color: #0f172a;
    word-break: keep-all;
  }}
  .en-title {{
    font-size: 14.5px;
    color: #334155;
    font-weight: 600;
    margin: 0 0 12px;
  }}
  .meta-line {{
    font-size: 12.5px;
    color: var(--muted);
  }}
  .abstract-box {{
    background: #f8fafc;
    border: 1px solid var(--border);
    border-left: 4px solid #0f172a;
    padding: 16px 20px;
    margin: 18px 0 22px;
    font-size: 13px;
    line-height: 1.6;
  }}
  .abstract-box h2 {{
    font-size: 13.5px;
    margin: 0 0 8px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }}
  .exec-card {{
    background: #eff6ff;
    border: 1.5px solid #93c5fd;
    border-radius: 8px;
    padding: 16px 20px;
    margin: 20px 0 26px;
  }}
  .exec-card h2 {{
    font-size: 15px;
    color: #1e3a8a;
    margin: 0 0 10px;
  }}
  .badge {{
    display: inline-block;
    background: #1d4ed8;
    color: #fff;
    font-weight: 700;
    font-size: 12px;
    padding: 2px 10px;
    border-radius: 999px;
    vertical-align: middle;
  }}
  h2.sec-title {{
    font-size: 18px;
    color: #0f172a;
    border-bottom: 1.5px solid #e2e8f0;
    padding-bottom: 6px;
    margin: 30px 0 14px;
  }}
  h3.sub-title {{
    font-size: 15px;
    color: #1e293b;
    margin: 20px 0 8px;
  }}
  p {{ margin: 0 0 11px; text-align: justify; word-break: keep-all; }}
  ul, ol {{ margin: 6px 0 14px 20px; padding: 0; }}
  li {{ margin-bottom: 6px; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 14px 0 18px;
    font-size: 12.6px;
  }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 7px 9px;
    text-align: left;
  }}
  th {{
    background: #f1f5f9;
    font-weight: 700;
    color: #0f172a;
  }}
  td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  td.ctr, th.ctr {{ text-align: center; }}
  tr.highlight {{ background: #eff6ff; font-weight: 700; }}
  figure {{
    margin: 18px 0 22px;
    text-align: center;
  }}
  figure img {{
    max-width: 100%;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
  }}
  figcaption {{
    font-size: 12.2px;
    color: var(--muted);
    margin-top: 7px;
    text-align: left;
    line-height: 1.5;
  }}
  .eq-box {{
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 10px 16px;
    margin: 12px 0;
    font-family: "Times New Roman", Georgia, serif;
    font-size: 14.5px;
    text-align: center;
  }}
  .quote-box {{
    background: #f8fafc;
    border-left: 4px solid #2563eb;
    padding: 12px 16px;
    margin: 12px 0;
    font-size: 13.4px;
  }}
  code {{
    background: #f1f5f9;
    padding: 1px 5px;
    border-radius: 4px;
    font-size: 12.5px;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }}
  .ref-list {{ font-size: 12.8px; line-height: 1.55; }}
  @media print {{
    body {{ background: #fff; padding: 0; font-size: 10pt; line-height: 1.5; }}
    .paper {{ box-shadow: none; padding: 12mm 14mm; max-width: none; border-radius: 0; }}
    .two-col {{ column-count: 2; column-gap: 18px; }}
    .span-all {{ column-span: all; }}
    figure, table, .exec-card, .abstract-box {{ break-inside: avoid; }}
  }}
</style>
</head>
<body>
<article class="paper">

  <header class="header-block">
    <div class="uni-tag">경희대학교 소프트웨어융합대학 컴퓨터공학부 졸업논문 최종보고서</div>
    <h1 class="ko-title">고정 잠재 세계모델(Frozen LeWorldModel) 장거리 시각 계획에서 시간 상관 색잡음 CEM을 통한 대리 목표 과최적화 회피 및 계산 효율화 연구</h1>
    <p class="en-title">Avoiding Proxy-Target Over-Optimization and Accelerating Long-Horizon Visual Planning in Frozen LeWorldModel via Temporally Correlated Colored-Noise CEM</p>
    <div class="meta-line">작성일: 2026년 12월 1일 &nbsp;|&nbsp; 실험 환경: Apple M5 Pro (48 GB RAM, Metal MPS, PyTorch 2.7.1) &nbsp;|&nbsp; 검증 규모: Push-T 독립 128개 + TwoRoom 64개 episode</div>
  </header>

  <section class="abstract-box">
    <h2>Abstract</h2>
    <p>Frozen visual world models such as LeWorldModel (LeWM) paired with observation-only retrieval (Anchored Planning, AP-CEM) enable long-horizon visual manipulation and navigation without policy retraining. However, our paired reanalysis of released AP-CEM trajectories reveals a striking puzzle: tripling Cross-Entropy Method (CEM) iterations from 10 to 30 fails to improve clean success rates on Push-T (69.53% tie via 5 losses vs. 5 recoveries) and reduces perturbed success by &minus;3.12%p, with statistically repeatable query-level directionality (Push-T <i>p</i> = 0.00116, TwoRoom <i>p</i> = 0.00002). Through single-block counterfactual branching (<i>n</i> = 72 held-out states), we demonstrate that additional white-noise CEM iterations reduce predicted latent cost in 72/72 (100%) cases yet worsen closed-loop success (75.0% &rarr; 65.3%, 7 losses, 0 recoveries) because all 7/7 loss branches move closer to the noisy retrieved proxy subgoal while diverging from the physical final goal&mdash;a mechanism we identify as <b>Proxy-Target Over-Optimization</b>. Moreover, iteration-10 online signals exhibit a <b>double dissociation</b>: standardized retrieval distance (<code>retrieval_dist</code>) predicts state hardness (AUROC 0.924) but not 1-block gain (0.482), whereas optimization-progress signals (<code>rel_cost_drop_5_to_10</code>, <code>mean_shift_5_to_10</code>, <code>elite_std_mean_10</code>) predict 1-block shift (AUROC 0.764&ndash;0.801) but not state hardness (0.515&ndash;0.599). Guided by this diagnosis, we propose a single-factor, zero-retraining intervention&mdash;<b>Temporally Correlated Colored-Noise 10-Iteration CEM (<code>colored_cem_10</code>)</b>&mdash;replacing uncorrelated white sampling noise with AR(1) temporally correlated noise (&rho; = 0.75, &sigma;<sub>0</sub> = 0.5) across each 5-step action block while preserving unweighted elite averaging. On a preregistered, untouched 128-episode Push-T evaluation, <code>colored_cem_10</code> matches <code>fixed_30</code> exactly at 67.97% (87/128, 0.00%p), significantly outperforms compute-matched <code>fixed_10</code> (55.47%) by +12.50%p (95% CI: [+4.69%p, +20.31%p], exact McNemar <i>p</i> = 0.0037), and reduces predicted action blocks by 66.72% (3.00&times;, 2.27&times; wall-clock speedup). Transferred without any hyperparameter retuning to 64 official held-out TwoRoom navigation episodes, <code>colored_cem_10</code> boosts success from 40.62% (<code>fixed_30</code>) and 42.19% (<code>fixed_10</code>) to 90.62% (58/64, +50.00%p, 32 wins vs. 0 losses, <i>p</i> &lt; 10<sup>&minus;9</sup>) while cutting predicted action blocks by 78.97% (4.76&times;).</p>
    <p style="margin-bottom:0;"><b>Keywords:</b> Visual World Model, LeWorldModel (LeWM), Anchored Planning, Cross-Entropy Method (CEM), Colored Noise, Proxy-Target Over-Optimization</p>
  </section>

  <section class="exec-card">
    <h2>핵심 요약 (Executive Summary) &nbsp;<span class="badge">가설 판정: 지지 (Supported)</span></h2>
    <p><b>핵심 연구 질문:</b> 고정된 <code>LeWorldModel(LeWM)</code> 장거리 시각 계획(<code>Anchored Planning</code>)에서 반복 횟수 증가가 왜 대리 목표 과최적화를 유발하며, <code>encoder</code>&middot;<code>predictor</code> 가중치를 전혀 수정하지 않는 단일 최적화기 개입만으로 계산량을 대폭 줄이면서 성능을 보존 또는 향상할 수 있는가?</p>
    <table>
      <thead>
        <tr>
          <th>평가 과제 및 규모</th>
          <th>정책 이름(코드명)</th>
          <th class="num">성공률</th>
          <th class="num">고정 10회 대비</th>
          <th class="num">고정 30회 대비</th>
          <th class="num">평균 예측 block</th>
          <th class="num">계산 절감 (vs 30회)</th>
          <th class="num">실행 시간</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>Push-T 독립 본 평가 (n=128)</td>
          <td>고정 10회 반복 기준 정책(<code>fixed_10</code>)</td>
          <td class="num">71/128 (55.47%)</td>
          <td class="num">0.00%p</td>
          <td class="num">&minus;12.50%p</td>
          <td class="num">122,402개</td>
          <td class="num">63.17%</td>
          <td class="num">6.69초</td>
        </tr>
        <tr>
          <td>Push-T 독립 본 평가 (n=128)</td>
          <td>동일 예측량 무작위 연장 대조 정책(<code>random_matched</code>)</td>
          <td class="num">78/128 (60.94%)</td>
          <td class="num">+5.47%p</td>
          <td class="num">&minus;7.03%p</td>
          <td class="num">152,211개</td>
          <td class="num">54.19%</td>
          <td class="num">7.73초</td>
        </tr>
        <tr>
          <td>Push-T 독립 본 평가 (n=128)</td>
          <td>고정 30회 반복 기준 정책(<code>fixed_30</code>)</td>
          <td class="num">87/128 (67.97%)</td>
          <td class="num">+12.50%p</td>
          <td class="num">0.00%p</td>
          <td class="num">332,300개</td>
          <td class="num">0.00%</td>
          <td class="num">14.26초</td>
        </tr>
        <tr class="highlight">
          <td>Push-T 독립 본 평가 (n=128)</td>
          <td>시간 상관 색잡음 단독 10회 CEM 정책(<code>colored_cem_10</code>)</td>
          <td class="num">87/128 (67.97%)</td>
          <td class="num">+12.50%p (p=0.0037)</td>
          <td class="num">0.00%p (동률)</td>
          <td class="num">110,605개</td>
          <td class="num">66.72% (3.00&times;)</td>
          <td class="num">6.29초 (2.27&times;)</td>
        </tr>
        <tr>
          <td>TwoRoom 범위 검증 (n=64)</td>
          <td>고정 10회 반복 기준 정책(<code>fixed_10</code>)</td>
          <td class="num">27/64 (42.19%)</td>
          <td class="num">0.00%p</td>
          <td class="num">+1.56%p</td>
          <td class="num">90,435개</td>
          <td class="num">67.10%</td>
          <td class="num">4.85초</td>
        </tr>
        <tr>
          <td>TwoRoom 범위 검증 (n=64)</td>
          <td>고정 30회 반복 기준 정책(<code>fixed_30</code>)</td>
          <td class="num">26/64 (40.62%)</td>
          <td class="num">&minus;1.56%p</td>
          <td class="num">0.00%p</td>
          <td class="num">274,842개</td>
          <td class="num">0.00%</td>
          <td class="num">11.75초</td>
        </tr>
        <tr class="highlight">
          <td>TwoRoom 범위 검증 (n=64)</td>
          <td>시간 상관 색잡음 단독 10회 CEM 정책(<code>colored_cem_10</code>)</td>
          <td class="num">58/64 (90.62%)</td>
          <td class="num">+48.44%p (p&lt;10<sup>&minus;9</sup>)</td>
          <td class="num">+50.00%p (p&lt;10<sup>&minus;9</sup>)</td>
          <td class="num">57,789개</td>
          <td class="num">78.97% (4.76&times;)</td>
          <td class="num">3.36초 (3.50&times;)</td>
        </tr>
      </tbody>
    </table>
  </section>

  <div class="two-col">

  <h2 class="sec-title span-all">Ⅰ. 서론</h2>

  <h3 class="sub-title">1. 연구 배경 및 공개 연구가 보여준 사실</h3>
  <p>픽셀 관측만으로 환경의 동역학을 잠재 공간에서 예측하는 시각 세계모델(Visual World Model)은 정책 재학습 없이 추론 시점 계획만으로 장거리 제어 과제를 수행할 수 있다. <b>LeWorldModel (<code>LeWM</code>, Maes et al., 2026)</b>은 JEPA 기반의 경량 잠재 세계모델로, 224&times;224 RGB 관측과 5 step 행동 블록(<code>BLOCK=5</code>)을 입력받아 192차원 잠재 상태를 예측한다. 장거리 과제에서 최종 목표 이미지까지의 비용 신호 약화를 극복하기 위해 <b>Anchored Planning (<code>AP-CEM</code>, 2026)</b>은 행동 라벨이 없는 관측 전용 기억 은행(<code>ObservationBank</code>)에서 현재 상태와 목표에 유사한 과거 시연 구간을 검색하고, 5 step 뒤 관측 프레임(<code>s1+5</code>)을 단기 하위목표로 삼아 가우시안 CEM으로 행동 블록을 최적화한다. 본 연구는 먼저 공개 저장소의 공식 검증 스크립트(<code>reproduce_table1.py</code>)를 실행해 공개 Table 1의 128/128 셀이 100% 일치함을 확인했다.</p>

  <h3 class="sub-title">2. 아직 설명되지 않는 관찰: 예산 증가 시 역전과 쿼리 반복성</h3>
  <p>공개 CSV 궤적을 에피소드 단위 짝지은 비교(<code>step1_public_reanalysis.py</code>)로 재분석한 결과 두 가지 비직관적 현상이 드러났다. 첫째, Push-T <code>clean</code> 조건(128개 episode)에서 CEM 반복을 10회에서 30회로 3배(예측 <code>action block</code> 2.96배) 늘려도 성공률은 69.53%로 동률이었고, 이는 10회만 성공한 5개 손실(<code>10_only</code>)과 30회만 성공한 5개 복구(<code>30_only</code>)가 상쇄된 결과였다. 외란이 있는 <code>perturbed</code> 조건(256개 episode)에서는 30회 반복이 3.04배의 계산을 쓰면서도 성공률이 오히려 <b>&minus;3.12%p</b> 하락했다(22개 손실 vs 14개 복구). 둘째, 조건 간 동일 쿼리에서 10회와 30회의 승패 방향이 반복되는지 순열 검정한 결과 <b>Push-T <i>p</i> = 0.00116</b>, <b>TwoRoom <i>p</i> = 0.00002</b>로 구조적 반복성이 입증되었다.</p>

  <h3 class="sub-title">3. 연구 질문과 핵심 기여</h3>
  <p>본 연구는 <code>encoder</code>와 <code>predictor</code> 가중치를 100% 고정하고 관측 전용 기억 은행 전제를 유지한 상태에서 (1) 10회&rarr;30회 반복 연장이 왜 손실을 유발하는지 인과적으로 분해하고, (2) 온라인 신호 기반 반복 횟수 게이팅(H1&ndash;H3b)의 구조적 한계를 검증한 뒤, (3) 5 step 행동 블록의 표본 잡음만 시간 상관 AR(1) 색잡음으로 바꾸는 단일 개입(<code>colored_cem_10</code>)을 제안해 Push-T 독립 128개 episode와 TwoRoom 64개 episode에서 효율과 성능을 동시 입증한다.</p>

  <h2 class="sec-title span-all">Ⅱ. 본론: 원인 분해 실험과 제안 방법</h2>

  <h3 class="sub-title">1. 경쟁 설명을 가르는 3단계 인과 분해 실험 (Part A/B)</h3>
  <p>기억 은행 학습 데이터(16,688개) 및 공개 <code>confirm</code>(128개)과 완전히 분리된 미사용 Push-T held-out 시연 풀(450개)에서 48개 개발셋과 402개 평가 예비 풀을 분리했다(<code>seed=20261201</code>). 개발셋 24개 episode &times; 3개 시점(t=0, 35, 70) = 72개 분기 상태에서 동일한 물리 상태와 1&ndash;10회 난수 접두사로부터 해당 블록만 10회 vs 30회로 분기하는 반사실 실험을 수행했다.</p>
  <p>결과는 3개 계층에서 극명하게 갈렸다. 30회 반복은 <b>1단계 모델 예측 비용을 72/72 (100%) 감소</b>(평균 &minus;1.6235)시켰지만, <b>2단계 실제 시뮬레이터 1-block 하위목표 오차는 24/72 (33.3%)에서 악화</b>되었고, <b>3단계 닫힌 루프 최종 성공률은 75.0% (54/72)에서 65.3% (47/72, &minus;9.72%p)로 하락</b>했다(7개 손실, 0개 복구). 결정적으로 <b>7/7 손실 사례 모두에서 30회 반복은 검색된 대리 하위목표(<code>s1+5</code>)에는 더 가까워졌으나(중앙값 &minus;1.45), 물리적 최종 목표 오차는 증가(+1.41, +1.76 등)</b>했다. 즉, 실패의 핵심 원인은 노이즈가 섞인 단일 검색 앵커를 과도하게 추종하는 <b>대리 목표 과최적화(Proxy-Target Over-Optimization)</b>이다.</p>
  <p>아울러 10회 시점 온라인 신호의 AUROC 분석(그림 1(b))에서 <b>이중 해리(Double Dissociation)</b>가 확인되었다. <code>가장 가까운 과거 기억 구간과의 표준화 잠재 거리(retrieval_dist)</code>는 상태 난이도(<code>both_fail</code>)를 <b>AUROC 0.924</b>로 예측하지만 1-block 개선은 예측하지 못했고(<b>0.482</b>), 반대로 최적화 진행 신호(<code>rel_cost_drop_5_to_10</code> 0.801, <code>mean_shift_5_to_10</code> 0.785, <code>elite_std_mean_10</code> 0.764)는 1-block 이동은 잘 예측하나 상태 난이도(0.515&ndash;0.599)와는 무관했다.</p>

  <figure class="span-all">
    <img src="{f1}" alt="개발셋 가설 탐색 역-U자 곡선 및 온라인 신호 이중 해리">
    <figcaption><b>그림 1.</b> (a) Push-T 개발셋(n=48)에서 조건부 게이팅(H1&ndash;H2b)의 한계와 빠른 수렴 최적화기(<code>icem_mppi_15</code>, <code>colored_cem_20</code>)의 대리 목표 과최적화 역-U자(inverted-U) 곡선. (b) 72개 반사실 분기 상태에서 관찰된 10회 시점 온라인 신호의 이중 해리(Double Dissociation).</figcaption>
  </figure>

  <h3 class="sub-title">2. 개발셋(n=48) 가설 검증 및 기각 과정</h3>
  <p>개발셋 48개 episode의 기준선은 <code>fixed_10</code> 33/48 (68.75%), <code>fixed_30</code> 37/48 (77.08%), <code>random_matched</code> 36/48 (75.00%)이었다. 총 7단계 가설 탐색을 수행한 결과, 기존 백색잡음 CEM의 반복 횟수만 조절하는 모든 게이팅 정책(H1: 31/48, H2a: 33/48, H2b: 34/48, H3a: 32/48, H3b <code>periodic_1in4</code>: 35/48)은 무작위 대조(36/48)에 미달했다. 특히 행동 이동이 큰 불안정 구간에 30회를 집중한 H1은 31/48로 무작위 대조 대비 &minus;10.42%p 급락했고, 반전 게이팅(H2b)으로 방향이 +6.25%p 뒤집혔으나 구조적 상한을 넘지 못했다.</p>
  <p>반면 최적화기 표본 잡음을 AR(1) 색잡음으로 바꾼 H4에서 돌파구가 열렸다. 엘리트 보존과 MPPI를 함께 쓴 <code>icem_mppi_10</code>이 36/48 (75.00%, &minus;66.0% blocks)로 유형 B 기준을 처음 통과했고, 구성 요소 절제 실험에서 엘리트 보존&middot;MPPI를 제거한 순수 단일 개입 <b><code>시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)</code>이 37/48 (77.08%, <code>fixed_30</code>과 완전 동률, <code>fixed_10</code> 대비 +8.33%p, 계산량 &minus;67.2%)</b>으로 최고 성능을 달성했다. 반면 반복을 15회(<code>icem_mppi_15</code> 32/48) 또는 20회(<code>colored_cem_20</code> 30/48)로 늘리거나, 다중 앵커 평균(H5 33/48), 다중 지평선 검색(H6a&ndash;b 27&ndash;29/48), 후퇴 지평선&middot;최종 목표 정규화(H7a&ndash;c 31&ndash;33/48)를 추가하면 오히려 성능이 하락해 <code>colored_cem_10</code>이 최적 균형점임을 확인했다.</p>

  <h3 class="sub-title">3. 제안 방법: 시간 상관 색잡음 단독 10회 CEM 정책(<code>colored_cem_10</code>)</h3>
  <p>기존 <code>AP-CEM</code>은 5 step 행동 블록의 각 step마다 독립 백색잡음(&sigma;=1/3)을 샘플링하므로 5 step 누적 변위 표준편차가 &radic;5&middot;(1/3) &approx; 0.745로 상쇄된다. 제안 정책 <code>colored_cem_10</code>은 <code>encoder</code>, <code>predictor</code>, 관측 목표, 비중 없는 엘리트 평균을 모두 유지하고, 표본 잡음만 1차 자기회귀 AR(1) 색잡음(&rho;=0.75, 초기 표준편차 &sigma;<sub>0</sub>=0.5)으로 교체해 10회만 반복한다.</p>
  <div class="eq-box">&epsilon;<sub>0</sub> ~ N(0, I), &nbsp;&nbsp; &epsilon;<sub>t</sub> = &rho;&middot;&epsilon;<sub>t&minus;1</sub> + &radic;(1 &minus; &rho;&sup2;)&middot;&eta;<sub>t</sub> &nbsp;&nbsp; (&rho; = 0.75, &nbsp; t = 1, &hellip;, 4)</div>
  <p>이 변경은 각 시점의 주변 분산을 유지하면서도 5 step 누적 변위 표준편차를 2.7배(0.745 &rarr; 2.02) 확대해 10회 반복만으로 일관된 밀기&middot;이동 궤적을 탐색하며, 비중 없는 평균과 10회 절단으로 대리 목표 과최적화를 자연스럽게 억제한다.</p>

  <figure class="span-all">
    {svg_diagram}
    <figcaption><b>그림 2 (메커니즘 도식).</b> 고정 LeWM + 관측 기억 은행 파이프라인에서 기존 백색잡음 AP-CEM과 제안 단일 개입(<code>colored_cem_10</code>)의 구조 비교.</figcaption>
  </figure>

  <h2 class="sec-title span-all">Ⅲ. 실험 및 결과</h2>

  <h3 class="sub-title">1. 사전등록 독립 평가 프로토콜 및 고속 검색 검증</h3>
  <p><code>colored_cem_10</code>을 확정한 직후 <code>preregistration/final_eval_protocol.json</code>에 미사용 Push-T 예비 풀(402개)에서 추출한 128개 episode(<code>seed=20261202</code>, <code>horizon=140</code>, <code>budget=280</code>, 25% 기억 은행 4,172개 episode)와 판정 기준을 사전 고정했다. 또한 대수적 인수분해 기반 <code>FastObservationBank</code>을 구현해 공식 <code>ObservationBank.nearest_topk</code>와 top-8 인덱스 100% 일치(<code>max_val_diff = 3.05e-05</code>)를 검증하면서 검색 속도를 300배 가속했다.</p>

  <h3 class="sub-title">2. 주 평가: Push-T 미사용 독립 128개 episode 결과</h3>
  <p>독립 128개 episode에서 <code>colored_cem_10</code>은 <b>87/128 (67.97%)</b>을 달성해 <code>fixed_30</code>(87/128, 67.97%)과 정확히 동률(0.00%p, 12승 12패, <i>p</i>=1.00)을 이루면서 평균 예측 <code>action block</code> 수를 <b>332,300개에서 110,605개로 66.72% (3.00배) 절감</b>하고 평균 실행 시간을 14.26초에서 6.29초로 <b>2.27배 단축</b>했다. 동일 10회 반복 기준선인 <code>fixed_10</code>(71/128, 55.47%) 대비로는 <b>+12.50%p (95% CI: [+4.69%p, +20.31%p], 22승 6패, 정확 McNemar <i>p</i> = 0.0037)</b>의 통계적으로 유의한 향상을 보였으며, <code>random_matched</code>(78/128, 60.94%)보다도 +7.03%p 높고 예측량은 27.3% 더 적었다(그림 3).</p>

  <figure class="span-all">
    <img src="{f2}" alt="Push-T 독립 128개 episode 성공률 및 파레토 전선">
    <figcaption><b>그림 3.</b> (a) Push-T 미사용 독립 128개 episode의 정책별 성공률과 95% Wilson 신뢰구간. <code>colored_cem_10</code>은 <code>fixed_10</code> 대비 +12.50%p (<i>p</i>=0.0037) 유의하게 높고 <code>fixed_30</code>과 동률이다. (b) 계산량&ndash;성공률 파레토 전선에서 <code>colored_cem_10</code>은 모든 기준선을 지배하며 계산량을 66.7% 절감한다.</figcaption>
  </figure>

  <h3 class="sub-title">3. 교차 과제 범위&middot;한계 검증: TwoRoom 공식 held-out 64개 episode</h3>
  <p>Push-T에서 고정한 <code>colored_cem_10</code>(&rho;=0.75, &sigma;<sub>0</sub>=0.5, 10회)을 하이퍼파라미터 재조정 없이 공식 <code>quentinll/lewm-tworooms</code> 가중치와 25% 기억 은행(2,000개 episode) 기반 <code>TwoRoom</code> 공식 held-out 64개 episode(<code>horizon=100</code>, <code>budget=200</code>)에 적용했다. 그 결과 백색잡음 기준선은 <code>fixed_10</code> 27/64 (42.19%), <code>fixed_30</code> 26/64 (40.62%, &minus;1.56%p)로 반복을 3배 늘려도 정체된 반면, <b><code>colored_cem_10</code>은 58/64 (90.62%)로 <code>fixed_30</code> 대비 +50.00%p (95% CI: [+37.50%p, +62.50%p], 32승 0패, <i>p</i> &lt; 10<sup>&minus;9</sup>), <code>fixed_10</code> 대비 +48.44%p (31승 0패)</b>의 압도적 향상을 기록하며 예측 계산량을 <b>78.97% (4.76배)</b> 절감하고 실행 시간을 <b>3.50배</b> 단축했다(3.36초 vs 11.75초, 그림 4).</p>

  <figure class="span-all">
    <img src="{f3}" alt="Push-T 및 TwoRoom 과제 간 성공률 및 계산량 비교">
    <figcaption><b>그림 4.</b> Push-T (n=128) 및 TwoRoom (n=64, 무재조정 전이)에서 <code>colored_cem_10</code>의 과제 간 성공률 일반화(a)와 예측 <code>action block</code> 절감(b) 비교.</figcaption>
  </figure>

  <h3 class="sub-title">4. 대표 짝지은 궤적 정성 분석 (Push-T 실제 렌더링)</h3>
  <p>그림 5는 독립 128개 평가 중 대표 짝지은 궤적을 실제 Push-T 시뮬레이터 프레임으로 시각화한 것이다. 사례 A(<code>Ep #17864, Ord 105</code>)에서 <code>colored_cem_10</code>은 시간 상관 밀기 궤적으로 103 step 만에 T-블록을 정확히 정렬한 반면, 동일 조건의 <code>fixed_10</code>과 <code>fixed_30</code>은 접촉 이탈 후 280 step까지 실패했다. 반면 사례 B(<code>Ep #10282, Ord 1</code>)에서는 세 정책 모두 t=140 이후 블록 옆에서 정체되어 고정 세계모델 표현 오차와 단일 앵커 검색의 공통 상한을 보여준다.</p>

  <figure class="span-all">
    <img src="{f4}" alt="Push-T 대표 짝지은 궤적 비교">
    <figcaption><b>그림 5.</b> Push-T 독립 128개 평가 대표 짝지은 궤적(실제 시뮬레이터 렌더링). 상단 2행은 <code>colored_cem_10</code>이 103 step에 성공하고 <code>fixed_10</code>이 280 step에 실패한 사례 A(Ep #17864), 하단 행은 모든 정책이 실패한 공통 한계 사례 B(Ep #10282).</figcaption>
  </figure>

  <h2 class="sec-title span-all">Ⅳ. 결론 및 향후 연구 방향</h2>

  <h3 class="sub-title">1. 효과가 성립하는 범위, 한계 및 향후 연구</h3>
  <p>본 연구는 고정 <code>LeWorldModel</code> 장거리 시각 계획에서 반복 예산 증가의 역효과가 <b>단일 앵커 대리 목표 과최적화</b>에서 비롯됨을 인과적으로 증명하고, <code>시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)</code>으로 Push-T(66.72% 계산 절감, <code>fixed_10</code> 대비 +12.50%p, <i>p</i>=0.0037)와 TwoRoom(+50.00%p, 32승 0패, 78.97% 계산 절감) 모두에서 뚜렷한 개선을 달성했다.</p>
  <ul>
    <li><b>적용 범위:</b> Push-T와 TwoRoom처럼 5 step 블록 내 연속적 방향 일관성이 중요한 조작&middot;내비게이션 과제에서 재조정 없이 강하게 성립한다.</li>
    <li><b>한계 및 향후 연구:</b> <code>OGBench-Cube</code>처럼 연속 이동 축과 이산적 그리퍼 개폐 축이 혼재된 과제에서는 모든 채널에 동일한 &rho;=0.75를 적용할 경우 그리퍼 반응이 둔해질 수 있어 <b>채널별 상관계수 분리</b>가 필요하다. 또한 Push-T의 공통 실패(29/128, 22.7%)를 돌파하려면 고정 모델 위에서 검색 지평선 스케일 보정 및 경량 역동역학(IDM) 결합 연구가 요구된다.</li>
  </ul>

  <h3 class="sub-title">2. 논문 바로 인용 문단 (Results &amp; Discussion)</h3>
  <div class="quote-box">
    <b>Results:</b> 사전등록된 미사용 Push-T 128개 episode 독립 평가에서 <code>colored_cem_10</code>은 67.97% (87/128)의 성공률로 <code>fixed_30</code>(67.97%)과 동률을 유지하면서 평균 예측 <code>action block</code> 수를 66.72% (3.00배) 절감하고 실행 시간을 2.27배 단축했다. 동일 10회 기준선 <code>fixed_10</code>(55.47%) 대비로는 +12.50%p (95% CI: [+4.69%p, +20.31%p], 정확 McNemar <i>p</i>=0.0037) 향상되었다. 무재조정 전이한 TwoRoom 64개 episode에서는 40.62%(<code>fixed_30</code>)에서 90.62%(58/64, +50.00%p, 32승 0패, <i>p</i>&lt;10<sup>&minus;9</sup>)로 도약하며 계산량을 78.97%(4.76배) 절감했다.
  </div>
  <div class="quote-box">
    <b>Discussion:</b> 단일 블록 반사실 분기(n=72)와 반복 횟수 역-U자 절제 결과(<code>colored_cem_10</code> 77.08% &rarr; <code>icem_mppi_15</code> 66.67% &rarr; <code>colored_cem_20</code> 62.50%)는 고정 LeWM 계획의 핵심 병목이 '수렴 부족'이 아니라 '백색잡음의 단기 변위 상쇄'와 '대리 목표 과최적화' 사이의 균형임을 입증한다.
  </div>

  <h2 class="sec-title span-all">참고문헌</h2>
  <ol class="ref-list span-all">
    <li>Maes, L., Lempereur, Q., et al. (2026). <i>LeWorldModel: Stable End-to-End Joint-Embedding Predictive Architecture from Pixels</i>. arXiv:2603.19312.</li>
    <li>Anchored Planning Authors (2026). <i>Aim Short to Reach Far: Observation-Only Anchored Planning for Frozen Visual World Models</i>. arXiv:2609.30036v4.</li>
    <li>Metro-WM Authors (2026). <i>Metro-WM: Metropolis-Hastings Planning in Latent World Models</i>. arXiv:2609.31868.</li>
    <li>Pinneri, C., Sawant, S., Blaes, S., Achterhold, J., Stueckler, J., Rolinek, M., &amp; Martius, G. (2020). <i>Sample-efficient Cross-Entropy Method for Real-time Planning (iCEM)</i>. CoRL 2020.</li>
    <li>Hansen, N., Su, H., &amp; Wang, X. (2024). <i>TD-MPC2: Scalable, Robust World Models for Continuous Control</i>. ICLR 2024.</li>
    <li>Zhou, G., Pan, H., LeCun, Y., &amp; Pinto, L. (2024). <i>DINO-WM: World Models on Pre-trained Visual Features enable Zero-shot Planning</i>. arXiv:2411.04983.</li>
    <li>Chi, C., Feng, S., Du, Y., Xu, Z., Cousineau, E., Burchfiel, B., &amp; Song, S. (2023). <i>Diffusion Policy: Visuomotor Policy Learning via Action Diffusion (Push-T Benchmark)</i>. RSS 2023.</li>
  </ol>

  </div>
</article>
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
