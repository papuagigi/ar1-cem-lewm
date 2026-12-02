#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build standalone reports/thesis_argon.html from reports/thesis_argon.md
Embeds all 5 PNG figures + 3 official demo photos as base64 data URIs,
and injects 2 rich inline SVG diagrams for [도식 1] and [도식 2].
Includes Kyung Hee University final report styling and A4 2-column print CSS.
"""

import base64
import html
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MD_PATH = ROOT / "reports" / "thesis_argon.md"
HTML_PATH = ROOT / "reports" / "thesis_argon.html"


def encode_image_base64(rel_path: str) -> str:
    """Resolve image path relative to reports/ and return data URI."""
    reports_dir = ROOT / "reports"
    img_path = (reports_dir / rel_path).resolve()
    if not img_path.exists():
        img_path = (ROOT / rel_path).resolve()
    if not img_path.exists():
        raise FileNotFoundError(f"Missing image file: {rel_path} (resolved: {img_path})")
    ext = img_path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


SVG_DIAGRAM_1 = """
<figure class="svg-figure full-span">
  <div class="svg-caption-top"><strong>[인라인 SVG 다이어그램 1]</strong> 무엇을 보면 되는가: 고정된 <code>LeWM</code> 세계모델(왼쪽 파란 영역)과 관측 전용 기억 은행 <code>ObservationBank</code>(중앙 초록 영역)는 100% 그대로 유지하고, 오른쪽 아래 <strong>CEM 행동 최적화기</strong> 내부의 표본 잡음만 백색잡음(ρ=0)에서 <strong>AR(1) 시간 상관 색잡음(ρ=0.75) + 10회 반복 절단</strong>으로 교체하는 단일 요인 개입 구조다.</div>
  <svg viewBox="0 0 1060 470" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="LeWM + AP-CEM 구조 및 백색잡음 vs AR(1) 색잡음 비교">
    <defs>
      <marker id="arrow-blue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#1e40af"/>
      </marker>
      <marker id="arrow-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#047857"/>
      </marker>
      <marker id="arrow-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#b91c1c"/>
      </marker>
      <marker id="arrow-indigo" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#1d4ed8"/>
      </marker>
    </defs>

    <!-- Background Frame -->
    <rect x="4" y="4" width="1052" height="462" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
    <text x="24" y="32" font-size="16" font-weight="700" fill="#0f172a">고정 잠재 세계모델(Frozen LeWM) + 기억 기반 단기 앵커 계획(AP-CEM) 파이프라인 및 단일 개입 위치</text>

    <!-- Module Group 1: Frozen LeWM -->
    <rect x="20" y="50" width="318" height="400" rx="10" fill="#eff6ff" stroke="#3b82f6" stroke-width="2" stroke-dasharray="6,4"/>
    <text x="34" y="76" font-size="14" font-weight="700" fill="#1e3a8a">① 고정 세계모델 (Frozen LeWM, 수정 없음)</text>

    <!-- Current Image & Encoder -->
    <rect x="36" y="94" width="286" height="72" rx="8" fill="#ffffff" stroke="#2563eb" stroke-width="1.8"/>
    <text x="48" y="118" font-size="12.8" font-weight="700" fill="#1e40af">[모듈 1] 시각 인코더 (ViT-Tiny Encoder)</text>
    <text x="48" y="138" font-size="11.5" fill="#334155">• 입력: 현재/목표 RGB 화면 (224×224×3 픽셀)</text>
    <text x="48" y="155" font-size="11.5" fill="#334155">• 출력: 현재 잠재 상태 z_t, 목표 z_goal (각 192차원)</text>

    <!-- Latent State Value Box -->
    <rect x="54" y="186" width="250" height="44" rx="6" fill="#dbeafe" stroke="#1d4ed8" stroke-width="1.5" stroke-dasharray="4,3"/>
    <text x="179" y="206" font-size="12.2" font-weight="700" fill="#1e3a8a" text-anchor="middle">현재 잠재 상태 z_t (192차원 실수 벡터)</text>
    <text x="179" y="223" font-size="11.2" fill="#1e40af" text-anchor="middle">+ 최종 목표 잠재 상태 z_goal (192차원)</text>
    <line x1="179" y1="166" x2="179" y2="184" stroke="#1e40af" stroke-width="2" marker-end="url(#arrow-blue)"/>

    <!-- Predictor -->
    <rect x="36" y="254" width="286" height="92" rx="8" fill="#ffffff" stroke="#2563eb" stroke-width="1.8"/>
    <text x="48" y="278" font-size="12.8" font-weight="700" fill="#1e40af">[모듈 2] 행동 임베딩 + 잠재 예측기 (Predictor)</text>
    <text x="48" y="298" font-size="11.5" fill="#334155">• 입력: 현재 z_t (192차원) + 후보 행동 블록 300개</text>
    <text x="58" y="315" font-size="11" fill="#475569">(1개 action block = 5 step × 2차원 = 10차원 벡터)</text>
    <text x="48" y="333" font-size="11.5" fill="#334155">• 출력: 5 step 뒤 예측 상태 z_hat_{t+5} (192차원)</text>
    <line x1="179" y1="230" x2="179" y2="252" stroke="#1e40af" stroke-width="2" marker-end="url(#arrow-blue)"/>

    <!-- Cost Computation -->
    <rect x="36" y="366" width="286" height="68" rx="8" fill="#fefce8" stroke="#ca8a04" stroke-width="1.8"/>
    <text x="48" y="389" font-size="12.5" font-weight="700" fill="#854d0e">[비용 평가] 단기 대리 목표 잠재 오차 계산</text>
    <text x="48" y="408" font-size="11.2" fill="#713f12">Cost = || 예측 상태 z_hat_{t+5} - 대리 목표 z_{s*+5} ||²</text>
    <text x="48" y="425" font-size="11.2" fill="#854d0e">→ 비용이 가장 낮은 상위 30개(Elites) 후보 행동 선택</text>
    <line x1="179" y1="346" x2="179" y2="364" stroke="#1e40af" stroke-width="2" marker-end="url(#arrow-blue)"/>

    <!-- Module Group 2: ObservationBank Retriever -->
    <rect x="364" y="50" width="306" height="190" rx="10" fill="#ecfdf5" stroke="#10b981" stroke-width="2" stroke-dasharray="6,4"/>
    <text x="378" y="76" font-size="13.8" font-weight="700" fill="#065f46">② 관측 전용 기억 은행 (ObservationBank)</text>

    <rect x="378" y="92" width="278" height="76" rx="8" fill="#ffffff" stroke="#059669" stroke-width="1.8"/>
    <text x="390" y="114" font-size="12.2" font-weight="700" fill="#047857">[모듈 3] 과거 시연 구간 검색기 (Retriever)</text>
    <text x="390" y="133" font-size="11.2" fill="#334155">• Push-T: 4,172개 episode (520,071개 프레임)</text>
    <text x="390" y="149" font-size="11.2" fill="#334155">• TwoRoom: 2,000개 episode (184,502개 프레임)</text>
    <text x="390" y="163" font-size="11.2" fill="#065f46">• 현재 z_t 및 Δ step 뒤 최종 목표 z_goal 동시 매칭</text>

    <rect x="378" y="180" width="278" height="48" rx="6" fill="#d1fae5" stroke="#059669" stroke-width="1.5" stroke-dasharray="4,3"/>
    <text x="517" y="200" font-size="12.2" font-weight="700" fill="#065f46" text-anchor="middle">단기 대리 하위목표 z_{s* + 5 step} (192차원)</text>
    <text x="517" y="218" font-size="10.8" fill="#047857" text-anchor="middle">(주의: 실제 최적 경로의 근사치 → 과최적화 시 위험!)</text>

    <line x1="304" y1="204" x2="376" y2="132" stroke="#047857" stroke-width="2" marker-end="url(#arrow-green)"/>
    <path d="M 378 206 L 348 206 L 348 400 L 324 400" fill="none" stroke="#047857" stroke-width="2" marker-end="url(#arrow-green)"/>

    <!-- Module Group 3: CEM Optimizer (Our Single Intervention) -->
    <rect x="364" y="252" width="676" height="198" rx="10" fill="#eff6ff" stroke="#1d4ed8" stroke-width="2.5"/>
    <text x="380" y="278" font-size="14" font-weight="700" fill="#1e3a8a">③ 교차 엔트로피 행동 최적화기 (CEM Optimizer) — 본 연구의 단일 개입 위치</text>

    <!-- Box A: White Noise 10 iter -->
    <rect x="378" y="292" width="206" height="142" rx="8" fill="#fff1f2" stroke="#e11d48" stroke-width="1.6"/>
    <text x="388" y="314" font-size="12.2" font-weight="700" fill="#9f1239">[기존 1] 고정 10회 (fixed_10)</text>
    <text x="388" y="334" font-size="11.2" fill="#881337">• 표본 잡음: 독립 백색잡음 (ρ = 0)</text>
    <text x="388" y="351" font-size="11.2" fill="#881337">• 초기 표준편차: σ_init = 0.333</text>
    <text x="388" y="368" font-size="11.2" fill="#881337">• 5 step 누적 변위 SD: 0.745 (1.0배)</text>
    <text x="388" y="388" font-size="11.2" font-weight="700" fill="#be123c">[X] 병목 1: 5 step 방향 상쇄 발생</text>
    <text x="388" y="405" font-size="10.8" fill="#9f1239">→ 제자리 진동·탐색 부족으로 저성능</text>
    <text x="388" y="422" font-size="10.8" font-weight="700" fill="#881337">(Push-T 55.47% | TwoRoom 42.19%)</text>

    <!-- Box B: White Noise 30 iter -->
    <rect x="596" y="292" width="206" height="142" rx="8" fill="#fff7ed" stroke="#ea580c" stroke-width="1.6"/>
    <text x="606" y="314" font-size="12.2" font-weight="700" fill="#9a3412">[기존 2] 고정 30회 (fixed_30)</text>
    <text x="606" y="334" font-size="11.2" fill="#7c2d12">• 표본 잡음: 독립 백색잡음 (ρ = 0)</text>
    <text x="606" y="351" font-size="11.2" fill="#7c2d12">• 반복 예산: 30회 반복 (계산량 3배)</text>
    <text x="606" y="368" font-size="11.2" fill="#7c2d12">• 예측 비용: 72/72개(100%) 감소</text>
    <text x="606" y="388" font-size="11.2" font-weight="700" fill="#c2410c">[X] 병목 2: 대리 목표 과최적화</text>
    <text x="606" y="405" font-size="10.8" fill="#9a3412">→ 1-block 분기 시 7개 손실 vs 0개 복구</text>
    <text x="606" y="422" font-size="10.8" font-weight="700" fill="#7c2d12">(Push-T 67.97% | TwoRoom 40.62%)</text>

    <!-- Box C: Proposed Colored CEM 10 -->
    <rect x="814" y="292" width="212" height="142" rx="8" fill="#dbeafe" stroke="#1d4ed8" stroke-width="2.4"/>
    <text x="824" y="314" font-size="12.2" font-weight="700" fill="#1e3a8a">[제안] 색잡음 10회 (colored_cem_10)</text>
    <text x="824" y="334" font-size="11.2" font-weight="700" fill="#1d4ed8">• 표본 잡음: AR(1) 색잡음 (ρ = 0.75)</text>
    <text x="824" y="351" font-size="11.2" fill="#1e3a8a">• 초기 표준편차: σ_init = 0.500</text>
    <text x="824" y="368" font-size="11.2" font-weight="700" fill="#1d4ed8">• 5 step 변위 SD: 2.02 (2.71배 증폭!)</text>
    <text x="824" y="388" font-size="11.2" font-weight="700" fill="#047857">[O] 10회 내 일관된 접촉·문 통과 발견</text>
    <text x="824" y="405" font-size="11.2" font-weight="700" fill="#047857">[O] 10회 절단으로 과최적화 원천 차단</text>
    <text x="824" y="422" font-size="10.8" font-weight="700" fill="#1e3a8a">(Push-T 67.97% | TwoRoom 90.62%)</text>

    <!-- Upper right box: Action Execution -->
    <rect x="688" y="50" width="352" height="186" rx="10" fill="#f1f5f9" stroke="#475569" stroke-width="1.8"/>
    <text x="702" y="76" font-size="13.5" font-weight="700" fill="#0f172a">④ 환경 실행 및 닫힌 루프 재계획 (Replan = 5 step)</text>
    <text x="702" y="102" font-size="11.4" fill="#334155">1. 매 계획 시점 t마다 후보 300개 × 10회 반복 = 3,000개 블록 상상</text>
    <text x="702" y="124" font-size="11.4" fill="#334155">2. 최적화된 1개 action block (5 step × 2차원 = 10차원)을</text>
    <text x="714" y="142" font-size="11.4" fill="#334155">실제 물리 환경(Push-T / TwoRoom)에서 5 step 연속 실행</text>
    <text x="702" y="164" font-size="11.4" fill="#334155">3. 5 step 뒤 새 카메라 화면 관측 → 목표 도달 시 즉시 종료,</text>
    <text x="714" y="182" font-size="11.4" fill="#334155">미도달 시 ①번 인코더로 돌아가 다음 5 step 재계획</text>
    <text x="702" y="212" font-size="11.2" font-weight="700" fill="#1d4ed8">★ 계산 절감: Push-T -66.72% (3.00배) | TwoRoom -78.97% (4.76배)</text>

    <!-- Connecting Arrows between CEM and Predictor -->
    <path d="M 364 310 L 324 310" fill="none" stroke="#1d4ed8" stroke-width="2.2" marker-end="url(#arrow-indigo)"/>
    <line x1="918" y1="292" x2="918" y2="238" stroke="#1d4ed8" stroke-width="2.2" marker-end="url(#arrow-indigo)"/>
  </svg>
  <figcaption><strong>도식 1 (인라인 SVG).</strong> 고정 잠재 세계모델(<code>LeWM</code>)과 기억 기반 단기 앵커 계획(<code>AP-CEM</code>)의 모듈별 입출력 구조 및 본 연구의 단일 개입(<code>시간 상관 색잡음 단독 10회 CEM 정책(colored_cem_10)</code>) 위치. 출처: 본 연구 직접 작성.</figcaption>
</figure>
"""

SVG_DIAGRAM_2 = """
<figure class="svg-figure full-span">
  <div class="svg-caption-top"><strong>[인라인 SVG 다이어그램 2]</strong> 무엇을 보면 되는가: 왼쪽(A)은 기존 백색잡음(ρ=0)이 <code>5 step</code> 동안 방향을 무작위로 바꾸어 제자리에서 상쇄되는 현상(원인 1)이고, 가운데(B)는 제안하는 <code>AR(1)</code> 시간 상관 색잡음(ρ=0.75)이 이전 걸음 방향을 75% 이어받아 누적 변위를 <strong>2.71배</strong> 확장하는 원리이며, 오른쪽(C)은 <code>10회 반복</code> 절단이 부정확한 대리 하위목표 과최적화(원인 2)를 차단하는 기하학적 원리다.</div>
  <svg viewBox="0 0 1060 410" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="5 step 방향 상쇄 vs AR(1) 시간 상관 이동 및 대리 목표 과최적화 차단 원리">
    <defs>
      <marker id="vec-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#dc2626"/>
      </marker>
      <marker id="vec-blue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb"/>
      </marker>
      <marker id="vec-orange" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#d97706"/>
      </marker>
    </defs>

    <rect x="4" y="4" width="1052" height="402" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>

    <!-- Panel A: White Noise Cancellation -->
    <rect x="18" y="20" width="326" height="370" rx="10" fill="#ffffff" stroke="#fca5a5" stroke-width="2"/>
    <text x="32" y="48" font-size="13.5" font-weight="700" fill="#991b1b">(A) 백색잡음 (ρ = 0, σ_init = 1/3): 5 step 방향 상쇄</text>
    <text x="32" y="68" font-size="11.2" fill="#475569">매 step 독립 샘플링 → 앞뒤·좌우가 상쇄되어 제자리 진동</text>

    <!-- Coordinate grid & radius circle -->
    <circle cx="170" cy="195" r="36" fill="#fee2e2" fill-opacity="0.55" stroke="#ef4444" stroke-width="1.5" stroke-dasharray="4,3"/>
    <line x1="65" y1="195" x2="285" y2="195" stroke="#cbd5e1" stroke-width="1"/>
    <line x1="170" y1="100" x2="170" y2="285" stroke="#cbd5e1" stroke-width="1"/>
    <circle cx="170" cy="195" r="5" fill="#0f172a"/>
    <text x="112" y="214" font-size="11" font-weight="700" fill="#0f172a">출발 (t=0)</text>

    <!-- 5 step zig-zag vectors cancelling out -->
    <line x1="170" y1="195" x2="202" y2="172" stroke="#dc2626" stroke-width="2.2" marker-end="url(#vec-red)"/>
    <line x1="202" y1="172" x2="160" y2="154" stroke="#dc2626" stroke-width="2.2" marker-end="url(#vec-red)"/>
    <line x1="160" y1="154" x2="188" y2="190" stroke="#dc2626" stroke-width="2.2" marker-end="url(#vec-red)"/>
    <line x1="188" y1="190" x2="152" y2="204" stroke="#dc2626" stroke-width="2.2" marker-end="url(#vec-red)"/>
    <line x1="152" y1="204" x2="186" y2="176" stroke="#dc2626" stroke-width="2.2" marker-end="url(#vec-red)"/>
    <circle cx="186" cy="176" r="4.5" fill="#dc2626"/>
    <text x="208" y="180" font-size="11.2" font-weight="700" fill="#b91c1c">5 step 후 도착점</text>

    <text x="32" y="322" font-size="11.5" font-weight="700" fill="#991b1b">• 단위 분산 합: Var(Σ ε_t) = 5 (SD = √5 ≈ 2.236)</text>
    <text x="32" y="342" font-size="11.5" font-weight="700" fill="#991b1b">• 실제 5 step 누적 변위 SD = √5 × (1/3) = 0.745</text>
    <text x="32" y="364" font-size="11.2" fill="#7f1d1d">→ 10회 반복 안에 물체를 일관되게 미는 궤적 발견 실패!</text>

    <!-- Panel B: AR(1) Colored Noise Coherent Displacement -->
    <rect x="358" y="20" width="344" height="370" rx="10" fill="#ffffff" stroke="#60a5fa" stroke-width="2.2"/>
    <text x="372" y="48" font-size="13.5" font-weight="700" fill="#1e3a8a">(B) AR(1) 시간 상관 색잡음 (ρ = 0.75, σ_init = 0.5)</text>
    <text x="372" y="68" font-size="11.2" fill="#475569">ε_t = 0.75 ε_{t-1} + √(1-0.75²) η_t → 5 step 방향 일관성 유지</text>

    <!-- Large reach circle (2.71x) vs small white noise circle -->
    <circle cx="465" cy="195" r="82" fill="#dbeafe" fill-opacity="0.45" stroke="#2563eb" stroke-width="2" stroke-dasharray="6,3"/>
    <circle cx="465" cy="195" r="30" fill="#fee2e2" fill-opacity="0.45" stroke="#ef4444" stroke-width="1.3" stroke-dasharray="3,3"/>
    <circle cx="465" cy="195" r="5" fill="#0f172a"/>
    <text x="408" y="212" font-size="11" font-weight="700" fill="#0f172a">출발 (t=0)</text>

    <!-- Coherent 5 step arrows -->
    <line x1="465" y1="195" x2="492" y2="180" stroke="#2563eb" stroke-width="2.5" marker-end="url(#vec-blue)"/>
    <line x1="492" y1="180" x2="522" y2="164" stroke="#2563eb" stroke-width="2.5" marker-end="url(#vec-blue)"/>
    <line x1="522" y1="164" x2="554" y2="148" stroke="#2563eb" stroke-width="2.5" marker-end="url(#vec-blue)"/>
    <line x1="554" y1="148" x2="585" y2="133" stroke="#2563eb" stroke-width="2.5" marker-end="url(#vec-blue)"/>
    <line x1="585" y1="133" x2="616" y2="118" stroke="#2563eb" stroke-width="2.5" marker-end="url(#vec-blue)"/>
    <circle cx="616" cy="118" r="5.5" fill="#1d4ed8"/>
    <text x="534" y="104" font-size="11.5" font-weight="700" fill="#1e3a8a">5 step 일관 이동 도착점!</text>
    <text x="502" y="232" font-size="11.2" font-weight="700" fill="#1d4ed8">탐색 반경 2.71배 확장</text>

    <text x="372" y="322" font-size="11.5" font-weight="700" fill="#1e3a8a">• 닫힌꼴 분산: 5 + 8ρ + 6ρ² + 4ρ³ + 2ρ⁴ = 16.6953</text>
    <text x="372" y="342" font-size="11.5" font-weight="700" fill="#1d4ed8">• 실제 5 step 누적 변위 SD = 2.02 (0.745 대비 2.71배!)</text>
    <text x="372" y="364" font-size="11.2" font-weight="700" fill="#047857">→ 단 10회 반복만으로 물체 밀기·방 통과 궤적 즉시 포착!</text>

    <!-- Panel C: Why Stop at 10 Iterations (Avoiding Proxy Over-Optimization) -->
    <rect x="716" y="20" width="326" height="370" rx="10" fill="#ffffff" stroke="#fcd34d" stroke-width="2"/>
    <text x="730" y="48" font-size="13.5" font-weight="700" fill="#92400e">(C) 왜 10회 반복에서 멈추는가? (과최적화 회피)</text>
    <text x="730" y="68" font-size="11.2" fill="#475569">검색된 대리 하위목표(z_{s*+5})는 진짜 목표 방향의 근사치</text>

    <!-- Start state -->
    <circle cx="755" cy="260" r="5.5" fill="#0f172a"/>
    <text x="732" y="282" font-size="11" font-weight="700" fill="#0f172a">현재 상태 z_t</text>

    <!-- True optimal final goal direction -->
    <circle cx="985" cy="118" r="7.5" fill="#10b981"/>
    <text x="898" y="100" font-size="11.5" font-weight="700" fill="#047857">실제 최종 물리 목표 방향</text>
    <line x1="755" y1="260" x2="975" y2="124" stroke="#10b981" stroke-width="1.8" stroke-dasharray="5,4"/>

    <!-- Noisy retrieved proxy subgoal -->
    <circle cx="965" cy="245" r="7" fill="#dc2626"/>
    <text x="838" y="272" font-size="11.2" font-weight="700" fill="#b91c1c">검색된 대리 하위목표 (z_{s*+5})</text>
    <text x="838" y="288" font-size="10.5" fill="#991b1b">(과거 기억 오차 포함)</text>

    <!-- 10-iteration trajectory (Regularized, moves toward true goal) -->
    <path d="M 755 260 Q 815 198 872 184" fill="none" stroke="#2563eb" stroke-width="3" marker-end="url(#vec-blue)"/>
    <circle cx="872" cy="184" r="5.5" fill="#2563eb"/>
    <text x="742" y="142" font-size="11.2" font-weight="700" fill="#1d4ed8">[O] 색잡음 10회 절단 + 단순 엘리트 평균</text>
    <text x="748" y="158" font-size="10.8" fill="#1e40af">(적절한 방향 전진 후 다음 화면 재검색)</text>

    <!-- 30-iteration over-optimized trajectory (Curves sharply into noisy proxy) -->
    <path d="M 872 184 Q 922 215 955 240" fill="none" stroke="#d97706" stroke-width="2.5" stroke-dasharray="4,2" marker-end="url(#vec-orange)"/>
    <text x="888" y="206" font-size="11" font-weight="700" fill="#b45309">[X] 15~30회 과최적화</text>

    <text x="730" y="322" font-size="11.2" font-weight="700" fill="#92400e">• Part A 증거: 30회 연장 시 예측 비용은 72/72(100%) 감소</text>
    <text x="730" y="342" font-size="11.2" font-weight="700" fill="#b91c1c">• 그러나 닫힌 루프는 75.0% → 65.3% 하락 (7손실 0복구)</text>
    <text x="730" y="364" font-size="11.2" font-weight="700" fill="#047857">→ 10회 반복 절단과 단순 평균이 과최적화를 구조적으로 차단!</text>
  </svg>
  <figcaption><strong>도식 2 (인라인 SVG).</strong> (A) 백색잡음의 <code>5 step</code> 단기 방향 상쇄 메커니즘, (B) <code>AR(1)</code> 시간 상관 색잡음(ρ=0.75)에 의한 <code>5 step</code> 누적 변위 <code>2.71배</code> 확장 원리, (C) <code>10회 반복</code> 절단이 단일 앵커 대리 목표 과최적화를 방지하는 메커니즘. 출처: 본 연구 직접 작성.</figcaption>
</figure>
"""


def format_inline_math_and_markdown(text: str) -> str:
    """Convert inline markdown, code, bold, and LaTeX math snippets to clean HTML."""
    # Protect inline code first
    code_spans = []

    def save_code(m):
        idx = len(code_spans)
        code_spans.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"@@CODE_{idx}@@"

    text = re.sub(r"`([^`]+)`", save_code, text)

    # Convert inline math $...$
    def convert_math(m):
        expr = m.group(1)
        expr = expr.replace(r"\sqrt{5}", "√5")
        expr = expr.replace(r"\sqrt{16.6953125}", "√16.6953125")
        expr = expr.replace(r"\sqrt{1 - \rho^2}", "√(1 − ρ²)")
        expr = expr.replace(r"\rho^2", "ρ²").replace(r"\rho^3", "ρ³").replace(r"\rho^4", "ρ⁴").replace(r"\rho^k", "ρᵏ")
        expr = expr.replace(r"\rho", "ρ")
        expr = expr.replace(r"\sigma_{\text{init}}", "σ<sub>init</sub>")
        expr = expr.replace(r"\sigma_0", "σ<sub>0</sub>")
        expr = expr.replace(r"\sigma_t", "σ<sub>t</sub>")
        expr = expr.replace(r"\sigma", "σ")
        expr = expr.replace(r"\mu_{0:4}", "μ<sub>0:4</sub>").replace(r"\sigma_{0:4}", "σ<sub>0:4</sub>")
        expr = expr.replace(r"\epsilon_{0:4}", "ε<sub>0:4</sub>")
        expr = expr.replace(r"\mu_0", "μ<sub>0</sub>").replace(r"\mu_t", "μ<sub>t</sub>").replace(r"\mu", "μ")
        expr = expr.replace(r"\epsilon_{t-1}", "ε<sub>t−1</sub>").replace(r"\epsilon_t", "ε<sub>t</sub>").replace(r"\epsilon_0", "ε<sub>0</sub>").replace(r"\epsilon_i", "ε<sub>i</sub>").replace(r"\epsilon_j", "ε<sub>j</sub>")
        expr = expr.replace(r"\eta_t", "η<sub>t</sub>")
        expr = expr.replace(r"\Delta x", "Δx").replace(r"\Delta y", "Δy").replace(r"\Delta z", "Δz").replace(r"\Delta", "Δ")
        expr = expr.replace(r"\text{Var}_{\text{white}}", "Var<sub>white</sub>")
        expr = expr.replace(r"\text{Var}_{\text{colored}}", "Var<sub>colored</sub>")
        expr = expr.replace(r"\text{SD}_{\text{white}}", "SD<sub>white</sub>")
        expr = expr.replace(r"\text{SD}_{\text{colored}}", "SD<sub>colored</sub>")
        expr = expr.replace(r"\text{Var}", "Var").replace(r"\text{Cov}", "Cov").replace(r"\text{ step}", " step").replace(r"\text{배}", "배").replace(r"\text{회 반복}", "회 반복").replace(r"\text{차원}", "차원")
        expr = expr.replace(r"\text{goal}", "goal").replace(r"\text{pos}", "pos").replace(r"\text{grip}", "grip")
        expr = expr.replace(r"z_{s^* + 5}", "z<sub>s*+5</sub>").replace(r"z_{s^*+5}", "z<sub>s*+5</sub>").replace(r"z_{s+\Delta}", "z<sub>s+Δ</sub>").replace(r"z_{\text{goal}}", "z<sub>goal</sub>").replace(r"z_{s+5}", "z<sub>s+5</sub>").replace(r"z_t", "z<sub>t</sub>").replace(r"z_s", "z<sub>s</sub>")
        expr = expr.replace(r"a_t", "a<sub>t</sub>").replace(r"d_a", "d<sub>a</sub>").replace(r"D_B", "D<sub>B</sub>").replace(r"r_s", "r<sub>s</sub>")
        expr = expr.replace(r"10^{-9}", "10<sup>−9</sup>")
        expr = expr.replace(r"\|x - y\|_2^2 = \|x\|_2^2 + \|y\|_2^2 - 2x^\top y", "‖x − y‖₂² = ‖x‖₂² + ‖y‖₂² − 2xᵀy")
        expr = expr.replace(r"\|z_t - z_{goal}\|_2", "‖z<sub>t</sub> − z<sub>goal</sub>‖₂")
        expr = expr.replace(r"\in", "∈").replace(r"\ge", "≥").replace(r"\le", "≤").replace(r"\approx", "≈").replace(r"\times", "×").replace(r"\cdot", "·").replace(r"\odot", "⊙").replace(r"\rightarrow", "→").replace(r"\sim", "∼").replace(r"\dots", "…")
        expr = expr.replace(r"\mathcal{N}(0, I_{d_a})", "𝒩(0, I)").replace(r"\mathcal{N}(0, I)", "𝒩(0, I)")
        expr = expr.replace(r"\mathbb{R}^{d_a}", "ℝ²")
        expr = expr.replace(r"\boldsymbol{\rho}", "<b>ρ</b>")
        expr = re.sub(r"\\mathbf\{([^}]+)\}", r"<strong>\1</strong>", expr)
        expr = re.sub(r"\\frac\{([^}]+)\}\{([^}]+)\}", r"(\1)/(\2)", expr)
        expr = expr.replace(r"\left", "").replace(r"\right", "").replace("{", "").replace("}", "")
        return f'<span class="math-inline">{expr}</span>'

    text = re.sub(r"\$([^$]+)\$", convert_math, text)

    # Bold and italic
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)

    # Restore code spans
    for idx, span in enumerate(code_spans):
        text = text.replace(f"@@CODE_{idx}@@", span)

    return text


def format_display_math(expr: str) -> str:
    """Format display math blocks $$...$$ into clean academic equation boxes."""
    inner = format_inline_math_and_markdown(f"${expr.strip()}$")
    return f'<div class="math-display">{inner}</div>'


def build_html(md_text: str) -> str:
    lines = md_text.splitlines()
    html_parts = []
    in_table = False
    in_list = None
    in_code = False
    code_lines = []
    in_blockquote = False
    bq_lines = []

    def close_open_blocks():
        nonlocal in_table, in_list, in_blockquote, bq_lines
        if in_table:
            html_parts.append("</tbody></table></div>")
            in_table = False
        if in_list:
            html_parts.append(f"</{in_list}>")
            in_list = None
        if in_blockquote:
            joined = "<br>".join(format_inline_math_and_markdown(x) for x in bq_lines)
            html_parts.append(f'<blockquote class="meta-quote">{joined}</blockquote>')
            in_blockquote = False
            bq_lines = []

    i = 0
    while i < len(lines):
        line = lines[i]

        # Code block handling (replace ASCII diagrams [도식 1] and [도식 2] with inline SVGs!)
        if line.strip().startswith("```"):
            close_open_blocks()
            if not in_code:
                in_code = True
                code_lines = []
            else:
                in_code = False
                block_text = "\n".join(code_lines)
                if "도식 1:" in block_text:
                    html_parts.append(SVG_DIAGRAM_1)
                elif "도식 2:" in block_text:
                    html_parts.append(SVG_DIAGRAM_2)
                else:
                    html_parts.append(f"<pre><code>{html.escape(block_text)}</code></pre>")
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        # Display math $$...$$
        if line.strip().startswith("$$") and line.strip().endswith("$$") and len(line.strip()) > 4:
            close_open_blocks()
            expr = line.strip()[2:-2]
            html_parts.append(format_display_math(expr))
            i += 1
            continue

        # Horizontal rule
        if line.strip() == "---":
            close_open_blocks()
            html_parts.append('<hr class="section-divider">')
            i += 1
            continue

        # Blank line
        if not line.strip():
            close_open_blocks()
            i += 1
            continue

        # Blockquote
        if line.strip().startswith(">"):
            if in_table or in_list:
                close_open_blocks()
            in_blockquote = True
            bq_lines.append(line.strip().lstrip(">").strip())
            i += 1
            continue
        elif in_blockquote:
            close_open_blocks()

        # Headings
        if line.startswith("# "):
            close_open_blocks()
            html_parts.append(f'<h1 class="thesis-title">{format_inline_math_and_markdown(line[2:].strip())}</h1>')
            i += 1
            continue
        if line.startswith("## "):
            close_open_blocks()
            html_parts.append(f'<h2 class="section-heading">{format_inline_math_and_markdown(line[3:].strip())}</h2>')
            i += 1
            continue
        if line.startswith("### "):
            close_open_blocks()
            html_parts.append(f'<h3 class="subsection-heading">{format_inline_math_and_markdown(line[4:].strip())}</h3>')
            i += 1
            continue
        if line.startswith("#### "):
            close_open_blocks()
            html_parts.append(f'<h4 class="subsubsection-heading">{format_inline_math_and_markdown(line[5:].strip())}</h4>')
            i += 1
            continue

        # Image with optional caption on next line
        img_match = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", line.strip())
        if img_match:
            close_open_blocks()
            alt_text = img_match.group(1)
            rel_path = img_match.group(2)
            data_uri = encode_image_base64(rel_path)
            caption_html = html.escape(alt_text)
            if i + 1 < len(lines) and lines[i + 1].strip().startswith("*") and lines[i + 1].strip().endswith("*"):
                raw_cap = lines[i + 1].strip()[1:-1]
                caption_html = format_inline_math_and_markdown(raw_cap)
                i += 1
            is_demo = "poster.jpg" in rel_path
            fig_cls = "thesis-figure demo-figure" if is_demo else "thesis-figure full-span"
            html_parts.append(
                f'<figure class="{fig_cls}">'
                f'<img src="{data_uri}" alt="{html.escape(alt_text)}" loading="eager">'
                f'<figcaption>{caption_html}</figcaption>'
                f'</figure>'
            )
            i += 1
            continue

        # Table rows
        if line.strip().startswith("|") and line.strip().endswith("|"):
            if in_list or in_blockquote:
                close_open_blocks()
            cells = [c.strip() for c in line.strip()[1:-1].split("|")]
            # Check if next line is separator
            if not in_table:
                html_parts.append('<div class="table-wrap full-span"><table class="thesis-table"><thead><tr>')
                for c in cells:
                    html_parts.append(f"<th>{format_inline_math_and_markdown(c)}</th>")
                html_parts.append("</tr></thead><tbody>")
                in_table = True
                if i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
                    i += 2
                    continue
            else:
                if re.match(r"^\|[\s:\-|]+\|$", line.strip()):
                    i += 1
                    continue
                row_cls = ' class="highlight-row"' if ("colored_cem_10" in line or "[제안]" in line or "1위" in line) else ""
                html_parts.append(f"<tr{row_cls}>")
                for c in cells:
                    html_parts.append(f"<td>{format_inline_math_and_markdown(c)}</td>")
                html_parts.append("</tr>")
            i += 1
            continue
        elif in_table:
            close_open_blocks()

        # Lists
        ul_match = re.match(r"^\s*-\s+(.*)$", line)
        ol_match = re.match(r"^\s*\d+\.\s+(.*)$", line)
        if ul_match:
            if in_list != "ul":
                close_open_blocks()
                html_parts.append('<ul class="thesis-list">')
                in_list = "ul"
            html_parts.append(f"<li>{format_inline_math_and_markdown(ul_match.group(1))}</li>")
            i += 1
            continue
        if ol_match:
            if in_list != "ol":
                close_open_blocks()
                html_parts.append('<ol class="thesis-list">')
                in_list = "ol"
            html_parts.append(f"<li>{format_inline_math_and_markdown(ol_match.group(1))}</li>")
            i += 1
            continue

        # Normal paragraph
        close_open_blocks()
        p_cls = ' class="table-title full-span"' if line.strip().startswith("**[표 ") else ""
        html_parts.append(f"<p{p_cls}>{format_inline_math_and_markdown(line.strip())}</p>")
        i += 1

    close_open_blocks()
    body_html = "\n".join(html_parts)

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>경희대학교 소프트웨어융합대학 컴퓨터공학부 졸업논문 — 시간 상관 색잡음 CEM 기반 고정 잠재 세계모델 장거리 시각 계획</title>
  <style>
    :root {{
      --ink: #0f172a;
      --ink-secondary: #334155;
      --accent: #1e3a8a;
      --accent-bright: #1d4ed8;
      --accent-soft: #eff6ff;
      --border: #cbd5e1;
      --bg: #f8fafc;
      --paper: #ffffff;
    }}
    * {{
      box-sizing: border-box;
    }}
    body {{
      margin: 0;
      padding: 28px 16px 60px;
      background: var(--bg);
      color: var(--ink);
      font-family: "Pretendard", "Noto Serif KR", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif;
      font-size: 15px;
      line-height: 1.72;
      word-break: keep-all;
    }}
    .paper-container {{
      max-width: 1120px;
      margin: 0 auto;
      background: var(--paper);
      padding: 48px 54px;
      border-radius: 12px;
      box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
      border: 1px solid #e2e8f0;
    }}
    .khu-header-banner {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 3px double #1e3a8a;
      padding-bottom: 12px;
      margin-bottom: 22px;
      font-size: 13px;
      font-weight: 700;
      color: #1e3a8a;
      letter-spacing: 0.02em;
    }}
    h1.thesis-title {{
      font-size: 25px;
      line-height: 1.38;
      color: #0f172a;
      margin: 0 0 10px 0;
      font-weight: 800;
      column-span: all;
    }}
    h2.section-heading {{
      font-size: 20px;
      color: #1e3a8a;
      border-bottom: 2px solid #1e3a8a;
      padding-bottom: 6px;
      margin-top: 34px;
      margin-bottom: 14px;
      font-weight: 800;
      column-span: all;
    }}
    h3.subsection-heading {{
      font-size: 16.5px;
      color: #0f172a;
      margin-top: 24px;
      margin-bottom: 10px;
      font-weight: 700;
      border-left: 4px solid #1d4ed8;
      padding-left: 10px;
    }}
    h4.subsubsection-heading {{
      font-size: 15px;
      color: #1e40af;
      margin-top: 18px;
      margin-bottom: 8px;
      font-weight: 700;
    }}
    p {{
      margin: 0 0 12px 0;
      text-align: justify;
    }}
    p.table-title {{
      margin-top: 20px;
      margin-bottom: 6px;
      font-size: 14.5px;
      color: #1e3a8a;
      column-span: all;
    }}
    blockquote.meta-quote {{
      margin: 14px 0 20px;
      padding: 12px 18px;
      background: var(--accent-soft);
      border-left: 4px solid var(--accent-bright);
      border-radius: 6px;
      color: #1e293b;
      font-size: 14px;
      column-span: all;
    }}
    hr.section-divider {{
      border: none;
      border-top: 1px solid #e2e8f0;
      margin: 26px 0;
      column-span: all;
    }}
    code {{
      font-family: "JetBrains Mono", "SFMono-Regular", Consolas, monospace;
      font-size: 0.9em;
      background: #f1f5f9;
      color: #0f172a;
      padding: 2px 5px;
      border-radius: 4px;
      border: 1px solid #e2e8f0;
    }}
    .math-inline {{
      font-family: "Cambria Math", "Times New Roman", serif;
      font-size: 1.02em;
      color: #0f172a;
    }}
    .math-display {{
      margin: 14px 0;
      padding: 12px 16px;
      background: #f8fafc;
      border: 1px solid #cbd5e1;
      border-left: 4px solid #2563eb;
      border-radius: 6px;
      text-align: center;
      font-size: 15.5px;
      overflow-x: auto;
    }}
    .table-wrap {{
      width: 100%;
      overflow-x: auto;
      margin: 8px 0 22px;
      column-span: all;
    }}
    table.thesis-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13.2px;
      line-height: 1.48;
      background: #ffffff;
    }}
    table.thesis-table th {{
      background: #1e3a8a;
      color: #ffffff;
      font-weight: 700;
      text-align: left;
      padding: 9px 10px;
      border: 1px solid #1e3a8a;
    }}
    table.thesis-table td {{
      padding: 8px 10px;
      border: 1px solid #cbd5e1;
      vertical-align: top;
    }}
    table.thesis-table tbody tr:nth-child(even) {{
      background: #f8fafc;
    }}
    table.thesis-table tbody tr.highlight-row {{
      background: #eff6ff;
      font-weight: 600;
    }}
    figure.thesis-figure, figure.svg-figure {{
      margin: 18px 0 24px;
      padding: 14px;
      background: #ffffff;
      border: 1px solid #cbd5e1;
      border-radius: 10px;
      text-align: center;
    }}
    figure.full-span {{
      column-span: all;
    }}
    figure.demo-figure {{
      max-width: 760px;
      margin-left: auto;
      margin-right: auto;
    }}
    figure.thesis-figure img {{
      max-width: 100%;
      height: auto;
      border-radius: 6px;
    }}
    .svg-caption-top {{
      text-align: left;
      font-size: 13.2px;
      color: #1e3a8a;
      background: #eff6ff;
      padding: 8px 12px;
      border-radius: 6px;
      margin-bottom: 10px;
      border-left: 3px solid #2563eb;
    }}
    figcaption {{
      margin-top: 10px;
      font-size: 13px;
      color: #334155;
      text-align: left;
      line-height: 1.55;
      background: #f8fafc;
      padding: 8px 12px;
      border-radius: 6px;
    }}
    ul.thesis-list, ol.thesis-list {{
      margin: 6px 0 14px 0;
      padding-left: 22px;
    }}
    ul.thesis-list li, ol.thesis-list li {{
      margin-bottom: 6px;
    }}

    /* A4 Two-Column Academic Print Layout */
    @page {{
      size: A4 portrait;
      margin: 14mm 12mm;
    }}
    @media print {{
      body {{
        background: #ffffff;
        padding: 0;
        font-size: 9.2pt;
        line-height: 1.48;
      }}
      .paper-container {{
        max-width: 100%;
        padding: 0;
        border: none;
        box-shadow: none;
        column-count: 2;
        column-gap: 7mm;
        column-fill: balance;
      }}
      .khu-header-banner,
      h1.thesis-title,
      h2.section-heading,
      blockquote.meta-quote,
      hr.section-divider,
      p.table-title,
      .table-wrap,
      figure.full-span {{
        column-span: all;
      }}
      figure.thesis-figure, figure.svg-figure, .table-wrap {{
        break-inside: avoid;
        page-break-inside: avoid;
      }}
      table.thesis-table {{
        font-size: 7.8pt;
      }}
      table.thesis-table th, table.thesis-table td {{
        padding: 4px 6px;
      }}
    }}
  </style>
</head>
<body>
  <main class="paper-container">
    <div class="khu-header-banner">
      <span>경희대학교 소프트웨어융합대학 컴퓨터공학부 졸업논문 최종보고서 (2026학년도)</span>
      <span>Kyung Hee University · Dept. of Computer Science &amp; Engineering · B.S. Thesis</span>
    </div>
    {body_html}
  </main>
</body>
</html>
"""


def main():
    md_text = MD_PATH.read_text(encoding="utf-8")
    html_text = build_html(md_text)
    HTML_PATH.write_text(html_text, encoding="utf-8")
    print(f"[OK] Built {HTML_PATH} ({HTML_PATH.stat().st_size:,} bytes) from {MD_PATH} ({MD_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
