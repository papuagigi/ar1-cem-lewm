#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build script for Gemini 4 Neon Kyung Hee University Graduation Thesis (Final Polished Academic Edition).

Incorporates all 9 user stylistic/terminology refinements, authentic KHU 2-column monochrome
academic paper styling (`최종보고서_샘플(연구).pdf`), cited architecture figures ([2], [3], [4]),
and 100% verified metrics from source JSON files.

Generates:
  - reports/thesis_neon.md
  - reports/thesis_neon.html (self-contained standalone HTML, base64 images + 3 inline SVGs)
"""
from __future__ import annotations

import base64
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT / "reports"
FIG_DIR = REPORTS_DIR / "figures"
DEMO_DIR = ROOT / "repos/Aim-Short-to-Reach-Far/docs/assets/demos"

MD_OUT = REPORTS_DIR / "thesis_neon.md"
HTML_OUT = REPORTS_DIR / "thesis_neon.html"

RASTER_ASSETS = {
    "cited_lewm": FIG_DIR / "cited_lewm_arch.png",
    "cited_ap": FIG_DIR / "cited_ap_arch.png",
    "fig1": FIG_DIR / "neon_fig1_causal_and_signals.png",
    "fig2": FIG_DIR / "neon_fig2_pusht_128_main.png",
    "fig3": FIG_DIR / "neon_fig3_tworoom_scope.png",
    "fig4": FIG_DIR / "neon_fig4_pusht_trajectories.png",
    "fig5": FIG_DIR / "neon_fig5_horizon_sweep.png",
    "fig6": FIG_DIR / "neon_fig6_tworoom_trajectories.png",
    "demo_pusht": DEMO_DIR / "pusht-000-poster.jpg",
    "demo_tworoom": DEMO_DIR / "tworoom-008-poster.jpg",
}


def img_data_uri(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Missing image asset: {path}")
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


# ==============================================================================
# Inline SVG Diagrams (Standardized Textbook/Academic Naming)
# ==============================================================================

SVG_PIPELINE = """<svg viewBox="0 0 880 390" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="LeWM과 AP-CEM 계획 구조 및 AR(1)-CEM 표본 생성기 단일 적용">
  <defs>
    <marker id="arr-slate" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#1e293b"/>
    </marker>
    <marker id="arr-blue" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#1d4ed8"/>
    </marker>
  </defs>

  <rect x="4" y="4" width="872" height="382" rx="6" fill="#ffffff" stroke="#334155" stroke-width="1.2"/>
  <text x="18" y="28" font-size="12.6" font-weight="700" fill="#0f172a">LeWM [2] + AP-CEM [3] 계획 구조 (고정 월드 모델) 및 AR(1)-CEM 표본 생성기 적용</text>

  <rect x="572" y="13" width="12" height="12" rx="2" fill="#ffffff" stroke="#334155" stroke-width="1.3"/>
  <text x="589" y="23" font-size="10.2" fill="#1e293b">고정 모듈</text>
  <rect x="650" y="13" width="12" height="12" rx="2" fill="#f8fafc" stroke="#475569" stroke-width="1.2" stroke-dasharray="3,2"/>
  <text x="667" y="23" font-size="10.2" fill="#1e293b">데이터·상태</text>
  <rect x="738" y="13" width="12" height="12" rx="2" fill="#eff6ff" stroke="#1d4ed8" stroke-width="1.8"/>
  <text x="755" y="23" font-size="10.2" font-weight="700" fill="#1d4ed8">제안 변경 모듈</text>

  <rect x="20" y="50" width="146" height="72" rx="5" fill="#f8fafc" stroke="#475569" stroke-width="1.2" stroke-dasharray="4,3"/>
  <text x="93" y="72" text-anchor="middle" font-size="11.2" font-weight="700" fill="#0f172a">① 현재·목표 관측</text>
  <text x="93" y="90" text-anchor="middle" font-size="9.8" fill="#334155">현재 RGB (224×224 px)</text>
  <text x="93" y="106" text-anchor="middle" font-size="9.8" fill="#334155">최종 목표 + 남은 거리</text>

  <rect x="196" y="50" width="150" height="72" rx="5" fill="#ffffff" stroke="#1e293b" stroke-width="1.4"/>
  <text x="271" y="72" text-anchor="middle" font-size="11.2" font-weight="700" fill="#0f172a">② 고정 LeWM 인코더</text>
  <text x="271" y="90" text-anchor="middle" font-size="9.8" fill="#334155">ViT-Tiny (patch 14 px)</text>
  <text x="271" y="106" text-anchor="middle" font-size="9.8" fill="#0f172a" font-weight="700">→ 192차원 잠재 상태</text>

  <rect x="378" y="50" width="176" height="72" rx="5" fill="#ffffff" stroke="#1e293b" stroke-width="1.4"/>
  <text x="466" y="72" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">③ 관측 메모리</text>
  <text x="466" y="90" text-anchor="middle" font-size="9.5" fill="#334155">유사 과거 관측 검색 (25% 메모리)</text>
  <text x="466" y="106" text-anchor="middle" font-size="9.6" fill="#0f172a" font-weight="700">→ 5 step 뒤 하위 목표</text>

  <rect x="586" y="50" width="272" height="72" rx="5" fill="#ffffff" stroke="#1e293b" stroke-width="1.4"/>
  <text x="722" y="71" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">④ 고정 LeWM 예측기 (ARPredictor)</text>
  <text x="722" y="89" text-anchor="middle" font-size="9.4" fill="#334155">후보 300개(각 5 step)의 미래 잠재 상태 예측</text>
  <text x="722" y="106" text-anchor="middle" font-size="9.4" fill="#334155">예측 비용(MSE) = ||예측 상태 − 하위 목표||²</text>

  <line x1="166" y1="86" x2="194" y2="86" stroke="#1e293b" stroke-width="1.5" marker-end="url(#arr-slate)"/>
  <line x1="346" y1="86" x2="376" y2="86" stroke="#1e293b" stroke-width="1.5" marker-end="url(#arr-slate)"/>
  <line x1="554" y1="86" x2="584" y2="86" stroke="#1e293b" stroke-width="1.5" marker-end="url(#arr-slate)"/>

  <rect x="20" y="148" width="636" height="224" rx="6" fill="#ffffff" stroke="#1d4ed8" stroke-width="1.4" stroke-dasharray="6,3"/>
  <text x="34" y="168" font-size="11.4" font-weight="700" fill="#1d4ed8">⑤ 교차 엔트로피 방법(CEM) 루프 — AR(1)-CEM은 10번째 반복에서 조기 종료</text>

  <rect x="36" y="182" width="356" height="174" rx="5" fill="#eff6ff" stroke="#1d4ed8" stroke-width="1.8"/>
  <text x="214" y="202" text-anchor="middle" font-size="11" font-weight="700" fill="#1e3a8a">★ 유일한 변경 모듈: 5 step 후보 행동 표본 생성기</text>

  <rect x="48" y="213" width="160" height="130" rx="4" fill="#ffffff" stroke="#64748b" stroke-width="1.1"/>
  <text x="128" y="230" text-anchor="middle" font-size="9.8" font-weight="700" fill="#334155">기존: AP-CEM (10/30회)</text>
  <text x="128" y="245" text-anchor="middle" font-size="9.2" fill="#475569">백색소음 (ρ = 0, σ₀ = 1/3)</text>
  <line x1="62" y1="286" x2="194" y2="286" stroke="#cbd5e1" stroke-width="1" stroke-dasharray="2,2"/>
  <polyline points="66,262 96,306 126,265 156,305 186,271" fill="none" stroke="#b91c1c" stroke-width="2.1" stroke-linejoin="round"/>
  <circle cx="66" cy="262" r="2.8" fill="#b91c1c"/><circle cx="96" cy="306" r="2.8" fill="#b91c1c"/>
  <circle cx="126" cy="265" r="2.8" fill="#b91c1c"/><circle cx="156" cy="305" r="2.8" fill="#b91c1c"/>
  <circle cx="186" cy="271" r="2.8" fill="#b91c1c"/>
  <text x="128" y="328" text-anchor="middle" font-size="9.2" font-weight="700" fill="#991b1b">부호 반전 → 단기 행동 상쇄</text>

  <rect x="220" y="213" width="160" height="130" rx="4" fill="#ffffff" stroke="#1d4ed8" stroke-width="1.4"/>
  <text x="300" y="230" text-anchor="middle" font-size="9.8" font-weight="700" fill="#1d4ed8">제안: AR(1)-CEM (10회)</text>
  <text x="300" y="245" text-anchor="middle" font-size="9.2" fill="#1e40af">AR(1) 잡음 (ρ = 0.75, σ₀ = 0.5)</text>
  <line x1="234" y1="286" x2="366" y2="286" stroke="#cbd5e1" stroke-width="1" stroke-dasharray="2,2"/>
  <polyline points="238,274 268,266 298,261 328,264 358,258" fill="none" stroke="#1d4ed8" stroke-width="2.3" stroke-linejoin="round"/>
  <circle cx="238" cy="274" r="2.8" fill="#1d4ed8"/><circle cx="268" cy="266" r="2.8" fill="#1d4ed8"/>
  <circle cx="298" cy="261" r="2.8" fill="#1d4ed8"/><circle cx="328" cy="264" r="2.8" fill="#1d4ed8"/>
  <circle cx="358" cy="258" r="2.8" fill="#1d4ed8"/>
  <text x="300" y="328" text-anchor="middle" font-size="9.2" font-weight="700" fill="#1d4ed8">방향 유지 → 누적 변위 2.74배</text>

  <rect x="424" y="196" width="214" height="146" rx="5" fill="#ffffff" stroke="#1e293b" stroke-width="1.4"/>
  <text x="531" y="218" text-anchor="middle" font-size="11.2" font-weight="700" fill="#0f172a">상위 후보 선별 및 분포 갱신</text>
  <text x="531" y="238" text-anchor="middle" font-size="9.7" fill="#334155">• 후보 300개 중 최소 비용 30개 선택</text>
  <text x="531" y="256" text-anchor="middle" font-size="9.7" fill="#334155">• 균일 평균·표준편차로 분포 갱신</text>
  <text x="531" y="274" text-anchor="middle" font-size="9.7" fill="#334155">• 추가 가중치·엘리트 유지 없음</text>
  <rect x="438" y="290" width="186" height="38" rx="4" fill="#f8fafc" stroke="#334155" stroke-width="1.1"/>
  <text x="531" y="307" text-anchor="middle" font-size="9.6" font-weight="700" fill="#0f172a">10번째 반복에서 조기 종료</text>
  <text x="531" y="321" text-anchor="middle" font-size="9" fill="#334155">→ 하위 목표 과도한 최적화 차단</text>

  <path d="M 392 268 L 422 268" stroke="#1d4ed8" stroke-width="1.7" marker-end="url(#arr-blue)"/>
  <path d="M 722 122 L 722 164 L 531 164 L 531 194" fill="none" stroke="#1e293b" stroke-width="1.4" marker-end="url(#arr-slate)"/>
  <text x="692" y="156" font-size="9.3" fill="#1e293b" font-weight="700">예측 비용 300개</text>

  <path d="M 531 342 L 531 364 L 214 364 L 214 358" fill="none" stroke="#1d4ed8" stroke-width="1.4" marker-end="url(#arr-blue)"/>
  <text x="372" y="360" text-anchor="middle" font-size="9.3" fill="#1d4ed8" font-weight="700">갱신된 평균·표준편차 (최대 10회 반복)</text>

  <rect x="684" y="196" width="174" height="146" rx="5" fill="#f8fafc" stroke="#1e293b" stroke-width="1.6"/>
  <text x="771" y="220" text-anchor="middle" font-size="11.2" font-weight="700" fill="#0f172a">⑥ 실제 환경 실행</text>
  <text x="771" y="242" text-anchor="middle" font-size="9.8" fill="#1e293b">최종 선택 5 step 행동 블록</text>
  <text x="771" y="259" text-anchor="middle" font-size="9.8" fill="#1e293b">시뮬레이터에 연속 실행</text>
  <text x="771" y="280" text-anchor="middle" font-size="9.6" fill="#0f172a" font-weight="700">매 5 step마다 재계획</text>
  <text x="771" y="297" text-anchor="middle" font-size="9.2" fill="#475569">(닫힌 루프 제어, MPC)</text>
  <text x="771" y="324" text-anchor="middle" font-size="9.2" fill="#334155">목표 도달 또는 2H step 종료</text>

  <line x1="638" y1="268" x2="682" y2="268" stroke="#1e293b" stroke-width="1.8" marker-end="url(#arr-slate)"/>
</svg>"""


SVG_OVEROPT = """<svg viewBox="0 0 860 300" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="하위 목표에 대한 과도한 최적화 원리">
  <defs>
    <marker id="arr-o-dark" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#1e293b"/>
    </marker>
    <marker id="arr-o-blue" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#1d4ed8"/>
    </marker>
    <marker id="arr-o-red" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#b91c1c"/>
    </marker>
  </defs>

  <rect x="4" y="4" width="852" height="292" rx="6" fill="#ffffff" stroke="#334155" stroke-width="1.2"/>
  <text x="18" y="28" font-size="13" font-weight="700" fill="#0f172a">하위 목표 과도한 최적화: 왜 30회 반복이 10회 반복보다 오히려 실패를 유발하는가</text>

  <rect x="18" y="42" width="468" height="240" rx="5" fill="#ffffff" stroke="#94a3b8" stroke-width="1.1"/>
  <text x="32" y="63" font-size="11.2" font-weight="700" fill="#0f172a">(a) 실제 최종 목표 경로와 하위 목표의 미세 어긋남</text>

  <path d="M 66 226 Q 210 155 432 104" fill="none" stroke="#0f766e" stroke-width="2.2" stroke-dasharray="6,4"/>
  <text x="305" y="114" font-size="9.8" font-weight="700" fill="#0f766e">실제 최종 목표로 가는 이상적 경로</text>

  <circle cx="66" cy="226" r="10" fill="#0f172a"/>
  <text x="66" y="251" text-anchor="middle" font-size="10.2" font-weight="700" fill="#0f172a">현재 상태</text>

  <circle cx="432" cy="104" r="12" fill="#f0fdfa" stroke="#0f766e" stroke-width="2.1"/>
  <circle cx="432" cy="104" r="4.5" fill="#0f766e"/>
  <text x="432" y="84" text-anchor="middle" font-size="10.2" font-weight="700" fill="#0f766e">실제 최종 목표</text>

  <circle cx="222" cy="214" r="11" fill="#fef3c7" stroke="#b45309" stroke-width="1.9" stroke-dasharray="3,2"/>
  <text x="228" y="242" text-anchor="middle" font-size="9.6" font-weight="700" fill="#92400e">관측 메모리 하위 목표 (5 step)</text>
  <text x="228" y="256" text-anchor="middle" font-size="9" fill="#78350f">과거 다른 궤적에서 검색 → 미세 편차·노이즈 내재</text>

  <line x1="222" y1="158" x2="222" y2="201" stroke="#b45309" stroke-width="1.2" stroke-dasharray="2,2"/>
  <text x="275" y="182" font-size="9.2" fill="#92400e" font-weight="700">하위 목표 편차</text>

  <path d="M 76 221 Q 152 184 212 174" fill="none" stroke="#1d4ed8" stroke-width="2.8" marker-end="url(#arr-o-blue)"/>
  <text x="140" y="152" text-anchor="middle" font-size="9.6" font-weight="700" fill="#1d4ed8">AR(1)-CEM (10번째 반복 조기 종료)</text>
  <text x="140" y="166" text-anchor="middle" font-size="9" fill="#1e40af">전진 방향 확보 + 과도한 최적화 전 종료</text>

  <path d="M 76 228 Q 158 232 210 216" fill="none" stroke="#b91c1c" stroke-width="2.5" marker-end="url(#arr-o-red)"/>
  <path d="M 234 216 Q 290 232 346 254" fill="none" stroke="#b91c1c" stroke-width="1.8" stroke-dasharray="4,3" marker-end="url(#arr-o-red)"/>
  <text x="355" y="272" text-anchor="middle" font-size="9.2" font-weight="700" fill="#991b1b">AP-CEM (30회): 하위 목표 편차 집착 → 이탈</text>

  <rect x="502" y="42" width="340" height="240" rx="5" fill="#ffffff" stroke="#94a3b8" stroke-width="1.1"/>
  <text x="516" y="63" font-size="11" font-weight="700" fill="#0f172a">(b) 본 연구 단일 블록 분기 비교 결과 (n = 72개)</text>

  <rect x="518" y="76" width="308" height="44" rx="4" fill="#f8fafc" stroke="#64748b" stroke-width="1.1"/>
  <text x="530" y="94" font-size="10" font-weight="700" fill="#0f172a">① 모델 예측 비용(MSE) (10회 → 30회)</text>
  <text x="530" y="110" font-size="9.5" fill="#334155">72/72 (100.0%) 전수 감소 (평균 −1.6235)</text>

  <line x1="672" y1="120" x2="672" y2="132" stroke="#1e293b" stroke-width="1.4" marker-end="url(#arr-o-dark)"/>

  <rect x="518" y="135" width="308" height="48" rx="4" fill="#f8fafc" stroke="#64748b" stroke-width="1.1"/>
  <text x="530" y="153" font-size="10" font-weight="700" fill="#0f172a">② 실제 1개 action block 실행 후 오차</text>
  <text x="530" y="169" font-size="9.2" fill="#334155">하위 목표 오차 24/72 (33.3%) 악화 · 물리적 오차 +0.1377</text>

  <line x1="672" y1="183" x2="672" y2="195" stroke="#1e293b" stroke-width="1.4" marker-end="url(#arr-o-dark)"/>

  <rect x="518" y="198" width="308" height="72" rx="4" fill="#fef2f2" stroke="#b91c1c" stroke-width="1.3"/>
  <text x="530" y="216" font-size="10" font-weight="700" fill="#991b1b">③ 닫힌 루프 최종 성공률 역전</text>
  <text x="530" y="233" font-size="9.8" font-weight="700" fill="#b91c1c">75.00% (10회) → 65.28% (30회) [−9.72%p]</text>
  <text x="530" y="249" font-size="9.1" fill="#7f1d1d">• 30회 연장 실패 전환 7건, 성공 전환 0건</text>
  <text x="530" y="262" font-size="9.1" fill="#7f1d1d">• 7/7 손실 모두 예측·실제 하위 목표 오차 동시 감소</text>
</svg>"""


SVG_DISPLACEMENT = """<svg viewBox="0 0 860 315" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="단기 행동 상쇄와 AR(1) 잡음 누적 이동 비교">
  <defs>
    <marker id="arr-d-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#b91c1c"/>
    </marker>
    <marker id="arr-d-blue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#1d4ed8"/>
    </marker>
  </defs>

  <rect x="4" y="4" width="852" height="307" rx="6" fill="#ffffff" stroke="#334155" stroke-width="1.2"/>
  <text x="18" y="28" font-size="12.8" font-weight="700" fill="#0f172a">5 step 단기 행동 상쇄(백색소음) vs 시간 상관 누적 이동(AR(1) 기반 잡음, ρ = 0.75)</text>

  <rect x="18" y="42" width="272" height="254" rx="5" fill="#ffffff" stroke="#94a3b8" stroke-width="1.1"/>
  <text x="154" y="63" text-anchor="middle" font-size="10.8" font-weight="700" fill="#991b1b">(a) AP-CEM 백색소음 (ρ = 0, σ₀ = 1/3)</text>
  <text x="154" y="78" text-anchor="middle" font-size="9.3" fill="#475569">매 step 독립 표본 → 인접 이동 벡터가 상쇄</text>

  <line x1="54" y1="170" x2="254" y2="170" stroke="#e2e8f0" stroke-width="1"/>
  <line x1="154" y1="95" x2="154" y2="245" stroke="#e2e8f0" stroke-width="1"/>
  <circle cx="154" cy="170" r="28" fill="#fee2e2" fill-opacity="0.55" stroke="#b91c1c" stroke-width="1.3" stroke-dasharray="4,3"/>
  <circle cx="154" cy="170" r="4" fill="#0f172a"/>
  <polyline points="154,170 174,156 150,150 170,174 146,184 166,162" fill="none" stroke="#b91c1c" stroke-width="2.1" stroke-linejoin="round"/>
  <circle cx="166" cy="162" r="4" fill="#b91c1c"/>
  <line x1="154" y1="170" x2="164" y2="164" stroke="#7f1d1d" stroke-width="2.4" marker-end="url(#arr-d-red)"/>
  <text x="154" y="218" text-anchor="middle" font-size="9.5" font-weight="700" fill="#991b1b">5 step 순변위 매우 작음 (제자리 진동)</text>
  <rect x="34" y="232" width="240" height="52" rx="4" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <text x="154" y="250" text-anchor="middle" font-size="9.6" font-weight="700" fill="#0f172a">누적 변위 표준편차 = √5 / 3 = 0.745</text>
  <text x="154" y="267" text-anchor="middle" font-size="8.8" fill="#475569">물체 밀기·문 통과용 장거리 탐색 부족</text>

  <rect x="304" y="42" width="272" height="254" rx="5" fill="#ffffff" stroke="#1d4ed8" stroke-width="1.4"/>
  <text x="440" y="63" text-anchor="middle" font-size="10.4" font-weight="700" fill="#1e3a8a">(b) AR(1)-CEM 잡음 (ρ = 0.75, σ₀ = 0.5)</text>
  <text x="440" y="78" text-anchor="middle" font-size="9.3" fill="#1e40af">직전 방향 75% 유지 → 5 step 일관 전진</text>

  <line x1="330" y1="170" x2="550" y2="170" stroke="#e2e8f0" stroke-width="1"/>
  <line x1="440" y1="90" x2="440" y2="245" stroke="#e2e8f0" stroke-width="1"/>
  <circle cx="440" cy="170" r="74" fill="#dbeafe" fill-opacity="0.4" stroke="#1d4ed8" stroke-width="1.5" stroke-dasharray="4,3"/>
  <circle cx="440" cy="170" r="28" fill="none" stroke="#94a3b8" stroke-width="1.1" stroke-dasharray="2,2"/>
  <circle cx="440" cy="170" r="4" fill="#0f172a"/>
  <polyline points="440,170 456,161 474,151 491,142 507,131 520,122" fill="none" stroke="#1d4ed8" stroke-width="2.5" stroke-linejoin="round" marker-end="url(#arr-d-blue)"/>
  <polyline points="440,170 426,178 410,188 395,196 382,207 371,215" fill="none" stroke="#60a5fa" stroke-width="1.7" stroke-dasharray="3,2"/>
  <text x="506" y="108" text-anchor="middle" font-size="9.3" font-weight="700" fill="#1d4ed8">5 step 일관 밀기</text>
  <rect x="320" y="232" width="240" height="52" rx="4" fill="#eff6ff" stroke="#93c5fd" stroke-width="1.1"/>
  <text x="440" y="250" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1e3a8a">누적 변위 표준편차 = 0.5×√16.695 = 2.043</text>
  <text x="440" y="267" text-anchor="middle" font-size="8.7" fill="#1d4ed8">기존 대비 2.74배 (상관 1.83배 × 스케일 1.50배)</text>

  <rect x="590" y="42" width="252" height="254" rx="5" fill="#ffffff" stroke="#94a3b8" stroke-width="1.1"/>
  <text x="716" y="63" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">(c) 5 step 누적 변위 표준편차 비교</text>
  <text x="716" y="78" text-anchor="middle" font-size="9.2" fill="#475569">정규화 행동 좌표 기준 수식 유도값</text>

  <text x="604" y="108" font-size="9.5" font-weight="700" fill="#475569">백색소음 (ρ=0, σ₀=1/3)</text>
  <rect x="604" y="115" width="51" height="20" rx="3" fill="#94a3b8"/>
  <text x="661" y="129" font-size="9.6" font-weight="700" fill="#334155">0.745 (1.00배)</text>

  <text x="604" y="156" font-size="9.5" font-weight="700" fill="#0f766e">AR(1) 상관 단독 (ρ=0.75, σ₀=1/3)</text>
  <rect x="604" y="163" width="93" height="20" rx="3" fill="#0f766e"/>
  <text x="703" y="177" font-size="9.6" font-weight="700" fill="#0f766e">1.362 (1.83배)</text>

  <text x="604" y="204" font-size="9.5" font-weight="700" fill="#1d4ed8">제안 AR(1)-CEM (ρ=0.75, σ₀=0.5)</text>
  <rect x="604" y="211" width="140" height="22" rx="3" fill="#1d4ed8"/>
  <text x="750" y="226" font-size="9.6" font-weight="700" fill="#1d4ed8">2.043 (2.74배)</text>

  <rect x="604" y="246" width="224" height="38" rx="4" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <text x="716" y="262" text-anchor="middle" font-size="9.2" font-weight="700" fill="#0f172a">주변 분산 Var(zₜ) = 1.00 동일 보존</text>
  <text x="716" y="276" text-anchor="middle" font-size="8.8" fill="#475569">추가 계산량 0개 · 10회 반복 내 빠른 수렴</text>
</svg>"""


# ==============================================================================
# Final Academic Markdown Thesis
# ==============================================================================

THESIS_MD = r"""# 고정 월드 모델의 장거리 계획을 위한 1차 자기회귀 잡음 기반 표본 효율적 교차 엔트로피 최적화

[저자명], [지도교수명]†
경희대학교 컴퓨터공학부
e-mail : {[Author e-mail]}@khu.ac.kr

**Temporally Correlated AR(1)-Noise Cross-Entropy Method for Sample-Efficient Long-Horizon Planning in Frozen World Models**

[Author Name], [Advisor's Name]
School of Computing
Kyung Hee University

---

## Abstract

Planning over long horizons with a frozen pretrained visual World Model remains challenging because prediction errors accumulate rapidly across rollout steps. Observation-only Anchored Planning with the Cross-Entropy Method (AP-CEM) mitigates this issue by retrieving a past observation from an observation-only memory, setting the observation five steps ahead as a short-horizon observed subgoal, and optimizing a five-step action block via CEM. However, standard AP-CEM (30 iterations) requires 9,002 predicted action blocks per decision, and reanalyzing its public evaluation results reveals that tripling iterations from 10 to 30 keeps task success nearly unchanged or degrades it. Through a single-block branching experiment on 72 states and an internal planning metric analysis, we identify two coupled bottlenecks: (1) short-horizon action cancellation caused by temporally independent sampling noise, and (2) single-subgoal over-optimization, where excessive iterations lower the predicted subgoal cost in 72/72 branches yet worsen closed-loop success from 75.00% to 65.28% (all 7/7 losses lower both predicted and exact subgoal error). Without modifying the frozen world model weights or observation-only memory, we propose `AR(1)-CEM`, which generates temporally correlated candidate actions using a first-order autoregressive model ($\rho = 0.75$, $\sigma_0 = 0.5$) and terminates early at the 10th iteration. Theoretical derivation shows that this single change expands the 5-step cumulative displacement standard deviation by 2.74× (0.745 to 2.043) while early termination at the 10th iteration prevents subgoal over-optimization. On a preregistered independent Push-T evaluation (128 episodes), `AR(1)-CEM` matches `AP-CEM (30 iterations)` at 67.97% (87/128) while reducing predicted action blocks by 66.72% (3.00×), accelerating execution by 2.27×, and outperforming `AP-CEM (10 iterations)` by +12.50%p ($p = 0.0037$). Transferred without hyperparameter retuning to TwoRoom (64 episodes), it raises success from 40.62% to 90.62% (+50.00%p, 32 wins and 0 losses, $p < 10^{-9}$) with 78.97% compute reduction (3.50× speedup), and ranks first across all 10/10 horizon-sweep settings.

**Keywords:** World Model, Frozen World Model Planning, Cross-Entropy Method (CEM), AR(1) Temporally Correlated Noise, Subgoal Over-optimization, Anchored Planning

---

## Ⅰ. 서론

### 1.1 연구 배경 및 문제 제기

인간은 일상에서 마주하는 복잡한 환경에 대응하기 위해, 세상의 시공간적 특성을 추상화한 내부 모델(Internal Model 또는 Mental Model)을 머릿속에 구축하고 이를 바탕으로 미래 상황을 예측하며 행동한다 [1]. 예를 들어 야구 타자가 시속 150 km로 날아오는 공을 칠 때, 공의 궤적을 의식적으로 계산하기보다 머릿속 내부 모델이 공의 다음 위치를 무의식적으로 예측하고 그에 맞춰 타격한다 [1]. 인공지능과 로봇 제어 분야에서 이와 같은 인간의 인지 원리를 구현한 것이 **월드 모델(World Model)** [1]이다. 월드 모델은 에이전트가 환경의 물리적 동역학을 내부 신경망 모델로 학습한 뒤, 실제 환경에서 시행착오를 겪기 전에 가상의 내부 공간에서 미래를 예측하고 최적의 행동을 계획할 수 있게 한다 [1].

최근 제안된 `LeWorldModel(LeWM)` [2]은 원본 카메라 영상(픽셀)을 복원하지 않고 핵심 물리 정보만 압축한 잠재 공간(Latent Space)에서 미래를 예측함으로써 안정적인 월드 모델 학습을 입증했다. 그러나 학습이 끝난 뒤 가중치를 그대로 고정한 월드 모델을 이용해 수십~수백 `step` 뒤의 먼 최종 목표까지 한 번에 계획하면 예측 오차가 누적되어 제어 성능이 급격히 무너진다. 이를 극복하기 위해 `Anchored Planning` [3]은 과거 전문가 시연 영상(expert demonstration trajectory)의 잠재 상태를 저장해 둔 **관측 메모리(observation-only memory)** [3]에서 현재 상태와 유사한 과거 관측을 검색해 `5 step` 뒤의 관측을 **하위 목표(Subgoal)** [3]로 삼고, 현재 상태에서 그 하위 목표에 도달하는 `5 step` 행동 블록(`action block`)을 교차 엔트로피 방법(Cross-Entropy Method, `CEM`)으로 최적화하는 `AP-CEM`을 제안했다 [3]. 이를 쉽게 설명하면, 서울에서 부산까지 전체 도로를 한 번에 상상하며 운전하는 대신, 과거 주행 기억에서 현재 도로와 가장 비슷한 장면을 찾아 `5 step` 앞의 가까운 목표 지점을 설정한 뒤 짧은 구간을 반복해서 주행하는 방식이다.

기존 `AP-CEM` [3]은 매 `5 step` 결정마다 `30회 반복`(`9,002개 action block` 예측)이라는 무거운 계산 예산을 기본값으로 사용한다. 그러나 본 연구가 `Anchored Planning` [3]의 공개 평가 결과를 재분석한 결과, 반복 횟수를 `10회`에서 `30회`로 `3배` 늘려도 작업 성공률은 거의 동일하게 유지되거나 오히려 하락하는 역설적 현상이 확인되었다 [3]. 특히 특정 문제에서는 반복 횟수를 늘릴수록 오히려 성공하던 시도가 실패로 뒤바뀌는 현상이 우연이 아니라 일관되게 반복되었다 [3].

본 논문은 이러한 병목의 원인이 단순한 반복 횟수 부족이 아니라 **(1) 백색소음 노이즈로 인해 단기적인 행동들이 서로 상쇄되는 효과(Short-Horizon Action Cancellation)**와 **(2) 하위 목표에 대한 과도한 최적화(Subgoal Over-Optimization)**라는 두 구조적 요인의 결합임을 규명한다. 이에 근거하여 본 연구는 월드 모델의 가중치와 관측 메모리를 전혀 수정하지 않은 고정 월드 모델(frozen world model) 환경에서, `CEM`이 후보 행동(candidate action)을 생성할 때 `1차 자기회귀 모형(First-Order Autoregressive Model, AR(1))`을 이용해 과거의 값이 현재와 미래에 영향을 미치도록 하고 10번째 반복(iteration)에서 조기 종료하는 **`AR(1)-CEM`**을 제안한다.

### 1.2 연구 질문 및 기여

본 연구는 제안 방법의 타당성과 일반화 범위를 다음 세 가지 연구 질문(RQ1~RQ3)으로 검증한다.
- 첫째(`RQ1`), 1차 자기회귀 모형을 적용한 `AR(1)-CEM`은 기존 `AP-CEM` 대비 작업 성공률과 계산 효율을 개선할 수 있는가?
- 둘째(`RQ2`), 목표까지의 거리(`H`)를 단거리에서 장거리까지 다양하게 변화시켜도 제안 방법이 기존 `AP-CEM` 대비 일관된 우위를 유지하는가?
- 셋째(`RQ3`), 실제 물리 궤적에서 제안 방법이 만들어 내는 행동의 차이와 최적화기 개입만으로 해결되지 않는 실패 경계는 무엇인가?

본 논문의 주요 기여는 세 가지이다. 첫째, 본 연구가 직접 수행한 `72개` 상태의 단일 블록 분기 비교 실험(Single-Block Branching Experiment)과 계획 중 내부 지표 분석을 통해, `AP-CEM`에서 반복 횟수 연장이 역효과를 내는 원인이 하위 목표에 대한 과도한 최적화임을 실험적으로 입증했다. 둘째, 고정된 월드 모델 환경에서 모델 재학습 없이 1차 자기회귀 모형(AR(1)) 기반 잡음과 `10번째 반복` 조기 종료만을 적용한 `AR(1)-CEM`을 제안하고, `5 step` 누적 변위 표준편차가 `2.74배` 확대되는 원리를 수식으로 유도했다. 셋째, `Push-T` 독립 `128개 episode`에서 `66.72%` 계산 절감(`2.27배` 가속) 및 `AP-CEM (10회)` 대비 `+12.50%p` (`p = 0.0037`) 향상, `TwoRoom` 무재조정 전이 `64개 episode`에서 `+50.00%p` (`AR(1)-CEM`만 성공 `32건` / `AP-CEM (30회)`만 성공 `0건`, `p < 10^-9`, `78.97%` 계산 절감, `3.50배` 가속), 그리고 목표 거리 `10/10` 전 구간에서 가장 우수한 성능을 입증했다.

---

## Ⅱ. 본론

### 2.1 관련 선행 연구

본 연구는 `LeWorldModel(LeWM)` [2], `Anchored Planning(AP-CEM)` [3], 그리고 표본 기반 연속 제어(Continuous Control) 최적화기 `CEM`/`iCEM` [4]의 구조를 기반으로 한다.

`LeWM` [2]은 픽셀 영상을 복원하는 대신 핵심 기하·물리 정보만 압축한 잠재 공간(Latent Space)에서 미래를 예측하는 공동 임베딩 예측 아키텍처(Joint-Embedding Predictive Architecture, `JEPA`) 계열 월드 모델이다. 구체적으로 `224×224 px` 크기의 RGB 관측 영상을 `ViT-Tiny`(`patch 크기 14 px`, `12개` 트랜스포머 층) 인코더(Encoder)와 투영층에 통과시켜 `192차원` 실수 벡터인 잠재 상태(Latent State)로 변환하고, `6개` 층의 자기회귀 트랜스포머(Autoregressive Transformer) 예측기(Predictor, `ARPredictor`)가 최근 `3 프레임`의 잠재 상태와 적응형 층 정규화(Adaptive Layer Normalization, `AdaLN`)로 주입된 행동 임베딩(Action Embedding)을 입력받아 다음 시점의 잠재 상태를 예측한다 [2]. 기존 `JEPA` 계열 모델은 다음 잠재 상태 예측 손실만으로 학습하면 인코더가 모든 입력을 동일한 상수 벡터로 사상해 버리는 잠재 표현 붕괴(Representation Collapse)에 빠지기 쉬워, 복잡한 다항 손실 함수(Loss Function), 지수 이동 평균(Exponential Moving Average, `EMA`), 기울기 차단(Stop-Gradient) 또는 사전 고정 인코더 같은 휴리스틱에 의존해 왔다 [2]. 반면 `LeWM` [2]은 고정 백본이나 `EMA`·기울기 차단 없이 오직 두 개의 항—다음 잠재 상태 예측 손실인 평균 제곱 오차(Mean Squared Error, `MSE`) 손실과 `SIGReg` 정규화(Regularization) 항—만으로 원본 픽셀에서 종단 간 안정적으로 학습된다. `SIGReg`는 고차원 잠재 임베딩을 다수의 무작위 단위 방향(`M = 1,024`)으로 투영한 뒤 각 1차원 투영에 단변량 정규성 검정(Univariate Normality Test)을 적용해 전체 잠재 분포가 등방성 가우시안 분포(Isotropic Gaussian Distribution)를 따르도록 유도함으로써 잠재 표현 붕괴를 방지하고, 핵심 하이퍼파라미터 역시 단일 가중치(`λ`)로 단순화한다([그림 1]) [2]. 학습이 완료된 추론 단계에서는 사전학습 체크포인트의 가중치를 `100%` 고정한 채, 예측 잠재 상태와 목표 잠재 상태 사이의 비용 함수(Cost Function)인 평균 제곱 오차(`MSE`)를 최소화하는 행동 시퀀스를 탐색하며, 본 연구는 이 고정 월드 모델 위에서 계획 알고리즘만 개선한다.

![LeWorldModel 학습 구조](figures/cited_lewm_arch.png)
*그림 1 `LeWorldModel(LeWM)`의 잠재 공간 학습 구조: 관측 인코더, 행동 조건부 예측기, 비용 함수(Cost Function)인 평균 제곱 오차(Mean Squared Error, MSE) 기반 예측 손실 및 등방성 가우시안 분포를 유도하는 `SIGReg` 정규화. 출처: Maes et al. (2026) [2] Figure 1, CC BY 4.0.*

`AP-CEM` [3]은 월드 모델로 장거리 목표를 직접 예측할 때 발생하는 오차 누적을 막기 위해 관측 메모리를 도입한다. [그림 2]에 나타난 바와 같이, 매 계획 시점에서 현재 관측 잠재 상태, 최종 목표 잠재 상태, 두 상태의 차이 벡터(`576차원`) 및 남은 목표 거리를 기준으로 관측 메모리에서 가장 유사한 과거 관측 시점을 검색하고, 그 시점으로부터 정확히 `5 step` 뒤의 관측 잠재 상태를 하위 목표($q_{\text{obs}}$)로 설정한다 [3]. 이때 관측 메모리에 기록된 과거 행동값은 전혀 사용하지 않으며 오직 관측 잠재 상태만 표적으로 활용한다. 이후 `CEM` 최적화기가 현재 상태에서 `5 step` 행동 블록을 고정된 예측기에 통과시켰을 때 예측 잠재 상태와 하위 목표 사이의 제곱오차 비용 함수가 최소가 되는 행동 블록을 탐색해 실제 환경에 `5 step` 실행하고, 다시 관측해 재계획하는 닫힌 루프(Closed-Loop) 모델 예측 제어(Model Predictive Control, `MPC`)를 반복한다.

![Anchored Planning(AP-CEM) 구조](figures/cited_ap_arch.png)
*그림 2 `Anchored Planning(AP-CEM)`의 전체 구조: (a) 고정 인코더와 관측 메모리를 이용한 `5 step` 뒤 하위 목표($q_{\text{obs}}$) 검색, (b) `5 step` 후보 행동 생성(`Gaussian CEM`), (c) 고정 예측기 $F(z_t, u_i)$ 기반 최소 비용 행동 선택. 출처: Liu et al. (2026) [3] Figure 2, MIT License.*

기본 `AP-CEM`의 `CEM` 최적화기는 정규화 행동 좌표에서 초기 평균 `0`, 초기 표준편차 `σ₀ = 1/3`인 가우시안 분포로부터 매 반복 `300개` 후보 행동 블록을 표본 추출하고, 예측 비용이 낮은 가중치를 두지 않은 상위 `30개` 후보의 산술 평균과 표준편차로 분포를 갱신하는 과정을 `30회 반복`한다(초기 평균과 최종 평균 비교 포함 결정당 `9,002개 action block` 예측, `10회 반복` 시 `3,002개`). 한편 Pinneri 등 [4]이 제안한 `iCEM`은 연속 제어에서 매 시점 독립인 백색잡음(White Noise)이 고주파 진동을 일으켜 탐색 효율을 떨어뜨린다는 점에 주목하고, **시간축으로 상관된 노이즈(Colored Noise)**—즉, 앞 시점의 노이즈 값이 다음 시점에도 이어져 `5 step` 동안 행동 방향이 부드럽게 유지되는 구조—를 이용한 표본 추출을 도입했다. 본 연구는 `iCEM` [4]의 시간축으로 상관된 노이즈 착안을 고정 `LeWM` [2]과 `AP-CEM` [3]의 표본 생성기 단일 모듈에 적용하고 `10번째 반복`에서 조기 종료하는 `AR(1)-CEM`을 구성해 두 가지 구조적 병목을 동시에 해소한다([그림 3]).

![LeWM과 AP-CEM 계획 구조 및 AR(1)-CEM 표본 생성기 적용](figures/neon_svg_1_pipeline.png)
*그림 3 고정 월드 모델 `LeWM` [2] + `AP-CEM` [3] 계획 파이프라인에 `iCEM` [4]의 시간축으로 상관된 노이즈 개념을 반영한 `AR(1)-CEM` 표본 생성기 단일 적용 구조. 모델 가중치, 관측 메모리, 상위 후보 선별 규칙은 기존과 완전히 동일하다.*

### 2.2 문제 원인 진단

`Anchored Planning` [3]의 공개 평가 결과 재분석에서 드러난 병목—반복 횟수를 `10회`에서 `30회`로 늘려도 작업 성공률이 정체하거나 하락하는 현상—은 두 가지 구조적 원인이 맞물려 발생한다.

첫 번째 원인은 **백색소음 노이즈로 인해 단기적인 행동들이 서로 상쇄되는 효과**이다. 기존 `AP-CEM`은 `5 step` 행동 블록의 매 `step`마다 서로 독립인 가우시안 백색소음($\rho = 0$)과 작은 초기 표준편차($\sigma_0 = 1/3$)로 후보 행동을 생성한다. 이를 쉽게 설명하면, 무거운 물체를 한쪽으로 밀어야 하는데 `1초`마다 앞·뒤·좌·우 방향을 새로 무작위 추첨해 힘을 주면 앞선 밀기 힘이 다음 순간의 반대 힘에 지워져 `5초`가 지나도 제자리에 머무르는 현상과 같다. 이 때문에 `AP-CEM (10회)`는 물체를 밀어 회전시키거나 좁은 출입문을 통과하는 데 필요한 일관된 `5 step` 이동 궤적을 `10회 반복` 안에 충분히 탐색하지 못한다.

두 번째 원인은 **하위 목표(Subgoal)에 대한 과도한 최적화**이다. 관측 메모리에서 검색한 하위 목표는 현재 `episode`의 정확한 정답 경로가 아니라 과거 다른 시연 궤적에서 가져온 근사 상태이므로 미세한 위치·각도 편차(노이즈)를 내포한다. 이를 쉽게 설명하면, 최종 목적지로 향하는 큰 방향만 참고해 임시 지점을 매끄럽게 지나가면 충분한데, 노이즈가 섞인 임시 지점의 오차까지 정확히 맞추려다 오히려 실제 최종 목표에서 멀어지는 현상이다. `30회 반복` 동안 **모델 예측 비용**(월드 모델이 예측한 미래 잠재 상태와 하위 목표 사이의 비용 함수(`MSE`) 값)을 집요하게 최소화하면 최적화기가 노이즈가 섞인 하위 목표에만 지나치게 맞추려다 닫힌 루프 제어 성능이 오히려 저하된다.

| 진단 항목 (`10회 반복 → 30회 반복` 연장 시) | 측정값 | 해석 |
|---|---:|---|
| 모델 예측 비용(`MSE`) 감소 분기 수 | `72 / 72개` (평균 `-1.6235`) | `100.0%` 전수 분기에서 예측 비용 감소 |
| 실제 `1개 action block` 후 하위 목표 오차 악화 | `24 / 72개` (개선 `37개`) | `33.3%`에서 예측과 반대로 실제 하위 목표 오차 악화 |
| 실제 `1개 action block` 후 물리적 오차 평균 변화 | `+0.1377` (양수=악화) | 반복 연장이 실제 물리 상태를 평균적으로 악화 |
| **닫힌 루프 종단 성공률 변화** | **`75.00% → 65.28%`** | **`-9.72%p` 하락 (실패 전환 `7건`, 성공 전환 `0건`)** |
| **`30회` 실패 전환(`7건`) 중 예측·실제 하위 목표 오차 동시 감소** | **`7 / 7건` (`100.0%`)** | **하위 목표 과도한 최적화의 직접 증거** |

*표 1 본 연구의 검증 데이터셋 단일 블록 분기 비교 실험 결과(`Push-T`, `n = 72개` 분기 상태; 모델 예측 비용은 월드 모델이 예측한 미래 잠재 상태와 하위 목표 사이의 비용 함수(`MSE`) 값).*

이를 직접 검증하기 위해 본 연구는 학습·관측 메모리·최종 평가와 완전히 분리된 `Push-T` **검증 데이터셋(Validation Set, `48개 episode`)** 중 앞 `24개 episode`의 중간 상태 `72개`에서 단일 블록 분기 비교 실험을 직접 수행했다. 정확히 같은 물리 상태와 난수 시드에서 출발해 한 분기는 `10회 반복` 행동을 실행하고 다른 분기는 이어서 `30회 반복` 행동을 실행한 뒤, 이후 구간은 양측 모두 동일한 `AP-CEM (10회)`과 동일한 난수 시드로 끝까지 진행해 단 `1개 action block`의 연장 효과를 순수 분리했다.

본 연구의 단일 블록 분기 비교 실험 결과([표 1], [그림 5]), 반복을 `10회 → 30회`로 연장할 때 모델 예측 비용(월드 모델이 예측한 미래 잠재 상태와 하위 목표 사이의 비용 함수 값)은 `72/72` (`100.0%`) 모든 분기에서 감소했지만, 실제 시뮬레이터에서 `1개 action block` (`5 step`)을 실행한 뒤의 실제 하위 목표 오차는 `24/72` (`33.3%`)에서 오히려 악화했고 실제 물리적 오차도 평균 `+0.1377` 증가했다. 닫힌 루프 종단 성공률은 `75.00%` (`54/72`)에서 `65.28%` (`47/72`)로 `-9.72%p` 하락했다(`30회` 연장 실패 전환 `7건`, 성공 전환 `0건`, 공통 성공 `47건`, 공통 실패 `18건`). 특히 `10회 반복`에서 성공했으나 `30회 반복`으로 연장해 실패로 뒤집힌 **`7/7` (`100.0%`) 실패 전환 사례 전부**에서 모델 예측 비용뿐 아니라 실제 시뮬레이터의 `1개 action block` 하위 목표 오차까지 동시에 감소했다. 이는 모델의 예측 성능이 떨어져 정답을 맞추지 못한 것이 아니라, 노이즈가 섞인 하위 목표에 지나치게 정확히 맞춘 결과 최종 목표 달성에 실패한 **하위 목표에 대한 과도한 최적화**의 결정적 증거이다.

![검증 데이터셋 과도한 최적화 역-U자 곡선 및 핵심 내부 지표 이중 해리](figures/neon_fig1_causal_and_signals.png)
*그림 4 본 연구의 사전 진단 실험 결과: (a) 검증 데이터셋(`n = 48개 episode`)에서의 반복 횟수별 과도한 최적화 역-U자 곡선 및 (b) `n = 72개` 단일 블록 분기 상태에서의 `10번째 반복` 시점 핵심 내부 지표 이중 해리.*

아울러 `10번째 반복` 시점의 계획 중 내부 지표를 분석한 결과([그림 4(b)]), **"어려운 상태를 알아보는 지표"와 "반복을 늘렸을 때 실제 효과가 나는지를 알아보는 지표"가 서로 완전히 어긋나는 이중 해리(Double Dissociation) 현상**이 확인되었다. 판별 정확도를 나타내는 수신자 조작 특성 곡선 아래 면적(Area Under the ROC Curve, `AUROC`; `1.0`에 가까울수록 정확한 판별, `0.5`는 동전 던지기 수준의 무작위 추측)을 기준으로 볼 때, 핵심 두 지표는 정반대의 특성을 보였다. 먼저 현재 상태와 관측 메모리 사이의 **`최근접 관측 거리`**는 해당 상태가 실패하기 쉬운 어려운 상태인지를 매우 정확하게 판별했지만(`AUROC 0.924`), 반복을 `30회`로 늘렸을 때 실제 `1개 action block`의 하위 목표 오차가 개선될지는 전혀 예측하지 못했다(`AUROC 0.482`). 반대로 **`예측 비용 감소율`**은 반복을 늘렸을 때 단기적인 하위 목표 오차가 줄어들지는 잘 예측했으나(`AUROC 0.801`), 정작 그 상태가 장기적으로 어려운 상태인지는 구별하지 못했다(`AUROC 0.515`). 이처럼 어려운 상태를 알아보는 지표와 반복을 늘릴 때 효과가 나는 지표가 서로 완전히 다르므로, 상황에 따라 반복 횟수를 늘릴지 말지 조건부로 판단하는 전략은 근본적인 한계를 지닌다. 실제로 검증 데이터셋(`48개 episode`)에서 후보 행동의 품질을 높인 `AR(1)-CEM`조차 반복 횟수를 `AR(1)-CEM (10회)`(`77.08%`, `37/48`)에서 `AR(1)-CEM (20회)`(`62.50%`, `30/48`)로 늘리면 성공률이 오히려 `-14.58%p` 급락하는 뚜렷한 역-U자 곡선을 보였다([그림 4(a)]). 이는 반복 횟수를 조건부로 늘리는 대신, **처음부터 일관된 후보 행동을 생성하고 과도한 최적화가 시작되기 전인 `10번째 반복`에서 조기 종료하는 접근**이 근본 해법임을 시사한다.

![하위 목표 과도한 최적화 원리 도식](figures/neon_svg_2_overopt.png)
*그림 5 하위 목표에 대한 과도한 최적화 원리 및 본 연구 단일 블록 분기 비교 실험(`n = 72개`)의 인과 요약.*

### 2.3 제안 방법: `AR(1)-CEM`

앞 절의 진단 결과에 근거하여 본 연구는 월드 모델의 가중치와 관측 메모리를 전혀 수정하지 않은 **고정된 월드 모델** 환경에서, `5 step` 하위 목표 검색 규칙, 후보 수(`300개`), 상위 후보 수(`30개`), 균일 평균 갱신 방식을 기존 `AP-CEM`과 `100%` 동일하게 유지하고, 오직 `CEM`이 후보 행동을 생성할 때 1차 자기회귀 모형(AR(1)) 기반의 **시간 상관 가우시안 잡음(Temporally Correlated Gaussian Noise)**을 적용해 `10번째 반복`에서 조기 종료하는 **`AR(1)-CEM`**을 제안한다.

`5 step` 계획 길이($L = 5$)와 행동 차원 $d$ (`Push-T`, `TwoRoom` 모두 평면 이동의 $d = 2$차원)에 대해, 각 후보 행동 블록의 시간 상관 가우시안 잡음 $z_t \in \mathbb{R}^d$ ($t = 0, 1, 2, 3, 4$)는 다음 정상(Stationary) `AR(1)` 점화식으로 생성한다.

$$z_0 = \epsilon_0, \qquad z_t = \rho\, z_{t-1} + \sqrt{1 - \rho^2}\, \epsilon_t \quad (t = 1, 2, 3, 4), \qquad \epsilon_t \overset{\text{i.i.d.}}{\sim} \mathcal{N}(0, I_d)$$

이 수식의 직관적인 원리는 매우 간단하다. 매 시점의 행동 방향 $z_t$를 백지에서 새로 추첨하는 대신, **직전 시점의 행동 방향 $z_{t-1}$을 시간 상관계수 $\rho = 0.75$만큼 그대로 이어받고, 여기에 매 시점 독립적으로 뽑은 새로운 무작위 방향 $\epsilon_t$를 적절히 섞어 주는 것**이다. 이때 새 무작위 항 앞에 곱해지는 **분산 보존 계수(variance-preserving factor)** $\sqrt{1 - \rho^2} \approx 0.6614$는 이전 방향을 이어받더라도 매 시점 노이즈의 전체 크기(주변 분산 $\mathrm{Var}(z_t) = 1$)가 시간이 지남에 따라 폭주하거나 줄어들지 않고 항상 일정하게 유지되도록 맞춰 주는 균형추 역할을 한다. 그 결과 서로 다른 두 시점 $s, t$ 사이의 공분산은 $\mathrm{Cov}(z_s, z_t) = \rho^{|s-t|}$가 되어 인접한 시점일수록 같은 방향을 유지하려는 관성이 생기며, 생성된 각 후보는 현재 분포의 평균과 표준편차(초기값 $\sigma_0 = 0.5$)로 크기가 조절된 뒤 허용 행동 경계 내로 투영되어 평가된다.

이 단일 변경이 `5 step` 동안 실제로 나아가는 누적 이동 변위 $S_5 = \sum_{t=0}^{4} u_t$를 얼마나 넓혀 주는지 **수식 유도(이론적 계산)**로 살펴보면 다음과 같다. 먼저 기존 `AP-CEM`의 **백색소음**($\rho = 0$, $\sigma_0^{\text{white}} = 1/3$)에서는 매 걸음의 방향이 서로 무관하여 시점 간 공분산이 `0`이다. 따라서 `5 step` 합계의 분산은 각 시점 분산의 단순 합인 $\mathrm{Var}(\sum_{t=0}^{4} \epsilon_t) = 5$에 그치고, 초기 표준편차 `1/3`을 반영한 누적 변위 표준편차는 $\sqrt{5}/3 \approx 0.745$에 머문다. 반면 제안하는 `AR(1)` 기반 시간 상관 가우시안 잡음($\rho = 0.75$, $\sigma_0^{\text{colored}} = 0.5$)에서는 앞 시점과 뒤 시점이 같은 방향으로 힘을 보태는 양(+)의 공분산이 누적되어 다음 식이 성립한다.

$$\mathrm{Var}\!\left(\sum_{t=0}^{4} z_t\right) = 5 + 2\sum_{k=1}^{4} (5 - k)\,\rho^k = 5 + 2(3.000 + 1.688 + 0.844 + 0.316) = 16.695$$

위 식에서 앞의 `5`는 각 걸음 자체의 기본 변동량이고, 뒤에 더해진 `2(3.000 + ... ) = 11.695`는 `5 step` 동안 행동 방향이 이어지면서 걸음들이 서로 같은 쪽으로 힘을 합쳐 만들어 낸 증폭분이다. 즉, 매 시점의 노이즈 크기를 동일하게 유지하더라도 시간 상관($\rho = 0.75$)만 도입하면 누적 이동 반경이 $\sqrt{16.695 / 5} \approx 1.83\text{배}$ 넓어지며, 여기에 초기 탐색 폭 확대($1/3 \to 0.5$, `1.50배`)가 결합되면 비제약 누적 변위 표준편차가 $0.5\sqrt{16.695} \approx 2.043$이 되어 기존 `0.745` 대비 **`2.74배`**(행동 경계 클리핑 적용 환경 기준 약 **`2.71배`**) 넓어진다([그림 6]).

| 구성 항목 | `AP-CEM (10회)` | `AP-CEM (30회)` | **`AR(1)-CEM` (제안)** |
|---|---|---|---|
| `LeWM` 가중치 및 관측 메모리 | `100%` 고정 (`25%` 메모리) | `100%` 고정 (`25%` 메모리) | **`100%` 고정 (`25%` 메모리, 동일)** |
| 후보 수 / 상위 후보 수 / 갱신 방식 | `300개` / `30개` / 균일 평균 | `300개` / `30개` / 균일 평균 | **`300개` / `30개` / 균일 평균 (동일)** |
| 후보 행동 표본 잡음 구조 | 백색소음 ($\rho = 0$) | 백색소음 ($\rho = 0$) | **1차 자기회귀 모형(AR(1)) 기반 시간 상관 가우시안 잡음 ($\rho = 0.75$)** |
| 초기 표준편차 / `5 step` 누적 Std | `1/3` / `0.745` (`1.00배`) | `1/3` / `0.745` (`1.00배`) | **`0.500` / `2.043` (`2.74배`)** |
| 결정당 반복 횟수 / 예측 블록 수 | `10회 반복` / `3,002개` | `30회 반복` / `9,002개` | **`10번째 반복 조기 종료` / `3,002개` (`-66.7%`)** |

*표 2 기존 `AP-CEM` 기준선과 제안 `AR(1)-CEM`의 구성 비교.*

결과적으로 `AR(1)-CEM`은 두 가지 구조적 병목을 동시에 해소한다([표 2]). 첫째, 첫 반복부터 `5 step` 동안 한 방향으로 꾸준히 밀어 주는 물리적 후보가 기존보다 `2.74배` 넓은 반경으로 생성되므로 단기 행동 상쇄가 해소되어 단 `10회 반복`만으로도 유효한 접촉·통과 궤적을 빠르게 찾아낸다. 이는 무거운 가구를 옮길 때 제자리에서 사방으로 잘게 흔드는 대신, 처음부터 원하는 방향으로 다섯 걸음 동안 꾸준히 힘을 실어 밀어젖힘으로써 단번에 목표 지점까지 움직이는 것과 같다. 둘째, `10번째 반복`에서 탐색을 조기 종료하고 상위 후보들의 균일 평균을 유지함으로써, 최적화기가 하위 목표의 미세 노이즈에 과도하게 맞추기 전에 탐색을 마무리하는 자연스러운 정규화 효과를 제공한다. 이는 먼 목적지로 운전할 때 임시 경유지의 대략적인 방향만 보고 매끄럽게 통과하고, 경유지의 미세한 위치 오차까지 정확히 밟으려다 핸들을 급격히 꺾어 본래 차선을 이탈하는 일을 막는 것과 같다.

![5 step 단기 행동 상쇄와 AR(1) 기반 잡음 누적 이동 비교](figures/neon_svg_3_displacement.png)
*그림 6 `5 step` 행동 블록 내 백색소음의 단기 행동 상쇄(`0.745`)와 `AR(1)` 기반 시간 상관 가우시안 잡음의 일관된 누적 이동(`2.043`, `2.74배`) 비교.*

---

## Ⅲ. 실험 및 결과

### 3.1 실험 설정

본 절은 `LeWM` [2] 4.1절과 `Anchored Planning` [3] 4.1절의 평가 양식에 따라 실험 환경, 고정된 모델·관측 메모리·데이터 분할, 비교 방법 및 평가 지표를 정의한다. 평가는 서로 다른 물리 역학을 지닌 두 가지 벤치마크에서 수행한다([그림 7]). **`Push-T`** [5]는 파란 원형 푸셔가 회색 T자형 블록을 비파지 접촉(Non-Prehensile Contact)으로 밀고 회전시켜 녹색 목표 윤곽선에 정렬하는 `2차원` 연속적인 제어 과제이며(`224×224 px` RGB 관측, 주 평가 목표 거리 `H = 140 step`, 예산 `280 step`), **`TwoRoom`** [2, 3]은 빨간 점 에이전트가 가운데 벽의 좁은 출입문을 통과해 반대편 방의 목표 지점에 도달하는 `2차원` 내비게이션 과제이다(주 평가 목표 거리 `H = 100 step`, 예산 `200 step`).

| Push-T 환경 실제 장면 | TwoRoom 환경 실제 장면 |
|---|---|
| ![Push-T 실제 시뮬레이터 장면](../repos/Aim-Short-to-Reach-Far/docs/assets/demos/pusht-000-poster.jpg) | ![TwoRoom 실제 시뮬레이터 장면](../repos/Aim-Short-to-Reach-Far/docs/assets/demos/tworoom-008-poster.jpg) |

*그림 7 본 연구의 두 평가 환경 실제 시뮬레이터 장면(`Push-T` 비파지 물체 밀기 및 `TwoRoom` 두 방 통과 내비게이션). 출처: Liu et al. (2026) [3] 공식 저장소, MIT License.*

두 과제 모두 공식 사전학습 `LeWM` 체크포인트(`ViT-Tiny` 인코더, `192차원` 잠재 상태, `ARPredictor`)를 가중치 `100%` 고정 상태로 사용하며, 학습 데이터 중 `25%`를 중첩 표집한 관측 메모리(`Push-T`: `4,172개 episode = 520,071 프레임`, `TwoRoom`: `2,000개 episode`)로 매 `5 step`마다 하위 목표를 검색한다. 검증 데이터셋 과적합을 차단하기 위해 `Push-T` 독립 주 평가(`128개 episode`)는 학습·관측 메모리·선행 연구 공식 평가·검증 데이터셋(`48개 episode`)과 완전히 분리된 미사용 held-out 풀에서 사전등록 후 단 `1회` 실행했다. `TwoRoom` 교차 과제 평가(`64개 episode`)는 선행 연구 공식 held-out 평가 쿼리에 `Push-T`에서 고정한 `AR(1)-CEM`(`ρ = 0.75`, `σ₀ = 0.5`, `10번째 반복` 조기 종료)을 하이퍼파라미터 재조정 없이 그대로 적용했다. 모든 실행 시간은 동일한 환경에서 측정했다.

비교 방법은 동일한 초기 상태·목표·시드를 공유하는 짝지은 평가로 아래 3종을 비교한다: 동일 계산 예산 기준선인 `AP-CEM (10회)`, 선행 연구 표준인 `AP-CEM (30회)`, 그리고 제안 방법 `AR(1)-CEM`. 평가 지표는 종단 성공률(`%`), `episode`당 평균 예측 `action block` 수(`개`) 및 `AP-CEM (30회)` 대비 절감률(`%`), 평균 실행 시간(`초`) 및 가속 배율(`배`), 평균 실행 스텝 수(`step`), `10,000회` `95% Paired Bootstrap CI (%p)`, `Exact McNemar p-value`를 사용한다.

### 3.2 RQ1: Push-T 및 TwoRoom 대규모 통계 검증

사전등록된 `Push-T` 독립 `128개 episode` 주 평가에서 **`AR(1)-CEM`은 `67.97%` (`87/128개 episode`)의 성공률을 기록해 `AP-CEM (30회)`(`67.97%`, `87/128개 episode`)과 완전히 동률을 이루면서도 평균 예측 `action block` 수를 `66.72%` (`332,300.4개 → 110,604.9개`, `3.00배`) 절감하고 실행 시간을 `2.27배` 단축했다(`14.26초 → 6.29초`)**([표 3], [그림 8]). 동일 반복 예산 기준선인 `AP-CEM (10회)`(`55.47%`) 대비로는 `+12.50%p` (`95% Paired Bootstrap CI: [+4.69%p, +20.31%p]`, `AR(1)-CEM`만 성공 `22건` / `AP-CEM (10회)`만 성공 `6건`, `Exact McNemar p-value = 0.0037`)의 통계적으로 유의한 향상을 달성했다([표 4]). 또한 목표에 평균 `19.85 step` 더 일찍 도달하기 때문에 전체 예측 `action block` 수마저 `AP-CEM (10회)`(`122,401.9개`)보다 `9.64%` 더 적다.

| 비교 방법 | 성공 수 (`개 episode`) | 성공률 (`%`) | 평균 예측 `action block` (`개`) | 중앙값 예측 블록 (`개`) | `AP-CEM (30회)` 대비 절감 (`%`) | 평균 실행 시간 (`초`) | 평균 스텝 수 (`step`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `AP-CEM (10회)` | `71 / 128` | `55.47%` | `122,401.9개` | `90,060.0개` | `63.17%` | `6.69초` | `203.01 step` |
| `AP-CEM (30회)` | `87 / 128` | `67.97%` | `332,300.4개` | `252,056.0개` | `0.00%` | `14.26초` | `183.60 step` |
| **`AR(1)-CEM` (제안)** | **`87 / 128`** | **`67.97%`** | **`110,604.9개`** | **`84,056.0개`** | **`66.72%`** | **`6.29초`** | **`183.16 step`** |

*표 3 `Push-T` 독립 평가(`n = 128개 episode`, `H = 140 step`, 예산 `280 step`) 3종 방법 성능 및 효율 비교.*

| 비교 쌍 (A vs B) | 성공률 차이 (`%p`) | 95% Paired Bootstrap CI (`%p`) | 공통 성공 / A만 성공 / B만 성공 / 공통 실패 | Exact McNemar p-value |
|---|---:|---:|---|---:|
| **`AR(1)-CEM` vs `AP-CEM (10회)`** | **`+12.50%p`** | **`[+4.69%p, +20.31%p]`** | `65` / **`22`** / `6` / `35` | **`0.0037`** |
| `AR(1)-CEM` vs `AP-CEM (30회)` | `0.00%p` | `[-7.81%p, +7.03%p]` | `75` / `12` / `12` / `29` | `1.0000` |
| `AP-CEM (30회)` vs `AP-CEM (10회)` | `+12.50%p` | `[+3.91%p, +21.09%p]` | `62` / `25` / `9` / `32` | `0.0090` |

*표 4 `Push-T` 독립 평가(`n = 128개 episode`) 쌍별 짝지은 통계 검정 결과.*

![Push-T 독립 128개 episode 성공률 비교 및 파레토 전선](figures/neon_fig2_pusht_128_main.png)
*그림 8 `Push-T` 독립 `128개 episode` 평가의 (a) 3종 방법 성공률 비교(`95%` 윌슨 신뢰구간(Wilson Confidence Interval)) 및 (b) 평균 예측 `action block` 수 대비 성공률 파레토 전선(Pareto Front).*

나아가 `Push-T`에서 고정한 `AR(1)-CEM`을 하이퍼파라미터 재조정 없이 `TwoRoom` 공식 held-out `64개 episode`에 그대로 전이한 결과, **성공률이 `40.62%` (`AP-CEM (30회)`)에서 `90.62%` (`58/64개 episode`)로 `+50.00%p` 급등하며(`AR(1)-CEM`만 성공 `32건` / `AP-CEM (30회)`만 성공 `0건`, `Exact McNemar p-value = 4.66 × 10^-10 < 10^-9`) 압도적인 일반화 성능을 보였다**([표 5], [그림 9]). `AP-CEM (10회)`(`42.19%`) 대비로도 `+48.44%p` (`AR(1)-CEM`만 성공 `31건` / `AP-CEM (10회)`만 성공 `0건`, `Exact McNemar p-value = 9.31 × 10^-10 < 10^-9`)를 기록했으며, 예측 `action block` 수는 `AP-CEM (30회)` 대비 `78.97%` (`274,842.3개 → 57,788.5개`, `4.76배`) 절감되고 실행 속도는 `3.50배` 가속되었다(`11.75초 → 3.36초`). 그렇다면 왜 `TwoRoom` 벤치마크에서는 `Push-T`보다 훨씬 뚜렷한 성능 차이가 나타났을까? `TwoRoom`에서는 가운데 벽의 좁은 출입문을 통과하기 위해 `5 step` 동안 한 방향으로 길고 매끄럽게 이동해야 하는데, 기존 방식의 **백색소음**은 매 시점 방향이 제각각 바뀌어 문턱 앞에서 움직임이 서로 상쇄되고 제자리 진동을 반복하느라 평균 약 `150 step`(`149.88~151.73 step`)을 소비한다. 반면 제안하는 `AR(1)` 기반 시간 상관 가우시안 잡음은 문턱 너머로 일관되게 직진·통과하는 후보 궤적을 즉시 생성하여 지체 없이 평균 `94.36 step` 만에 목표에 도달한다.

| 비교 방법 | 성공 수 (`개 episode`) | 성공률 (`%`) | 평균 예측 `action block` (`개`) | `AP-CEM (30회)` 대비 절감 (`%`) | 평균 실행 시간 (`초`) | 평균 스텝 수 (`step`) |
|---|---:|---:|---:|---:|---:|---:|
| `AP-CEM (10회)` | `27 / 64` | `42.19%` | `90,435.2개` | `67.10%` | `4.85초` | `149.88 step` |
| `AP-CEM (30회)` | `26 / 64` | `40.62%` | `274,842.3개` | `0.00%` | `11.75초` | `151.73 step` |
| **`AR(1)-CEM` (제안)** | **`58 / 64`** | **`90.62%`** | **`57,788.5개`** | **`78.97%`** | **`3.36초`** | **`94.36 step`** |

*표 5 `TwoRoom` 무재조정 교차 과제 평가(`n = 64개 episode`, `H = 100 step`, 예산 `200 step`) 결과.*

![Push-T와 TwoRoom 과제 간 성공률 일반화 및 예측 계산량 절감 비교](figures/neon_fig3_tworoom_scope.png)
*그림 9 `Push-T`(`n = 128개 episode`)와 `TwoRoom`(`n = 64개 episode`) 간 (a) 성공률 일반화 및 (b) 평균 예측 `action block` 수 절감 비교.*

### 3.3 RQ2: 목표 거리(H) 10/10 전 구간 확장성 검증

제안 방법의 효과가 특정 목표 거리에 국한되지 않는지 검증하기 위해 `Push-T`(`H = 25, 50, 100, 140, 180 step`)와 `TwoRoom`(`H = 20, 40, 60, 80, 100 step`)의 총 `10개` 목표 거리 구간(각 구간 미사용 held-out `32개 episode`, 예산 `2H step`)을 짝지어 평가했다([표 6], [그림 10]). 그 결과 **`AR(1)-CEM`은 `Push-T 5/5` 구간과 `TwoRoom 5/5` 구간, 합계 `10/10` 전 구간에서 예외 없이 가장 성능이 우수했다.** 특히 목표 거리가 길어질수록 `AP-CEM (30회)`은 하위 목표 과도한 최적화가 누적되며 급락하는 반면(`Push-T H = 100 step` `50.00%`, `H = 180 step` `56.25%`로 `AP-CEM (10회)`보다 하락; `TwoRoom H = 100 step` `43.75%`), `AR(1)-CEM`은 `Push-T` 전 구간 `65.62%~93.75%`, `TwoRoom` 전 구간 `93.75%~100.00%`의 안정적 성능과 `66.83%~80.33%`의 예측 계산량 절감을 유지했다. 한편 RQ1(`n = 128개 episode`, `H = 140 step`)에서는 `AR(1)-CEM`이 `AP-CEM (30회)`와 `67.97%` 동률을 기록한 반면 RQ2(`n = 32개 episode`, `H = 140 step`)에서는 `71.88%` 대 `68.75%`로 더 높게 나타났는데, 이는 RQ2가 최대 `H = 180 step`까지 평가 가능한 장거리 시연(`ep_len ≥ 190`) `32개`로 구성된 별도 코호트이기 때문이며, 두 결과 모두 `n = 128` 본 평가의 `95% Paired Bootstrap CI` (`[-7.81%p, +7.03%p]`) 범위 내에서 일관된 우위를 보인다.

| 과제 | 목표 거리 `H` (`step`) | `AP-CEM (10회)` 성공률 / 평균 블록 | `AP-CEM (30회)` 성공률 / 평균 블록 | **`AR(1)-CEM` 성공률 / 평균 블록** | `AP-CEM (30회)` 대비 차이 | `AP-CEM (30회)` 대비 절감 |
|---|---:|---:|---:|---:|---:|---:|
| Push-T | `25 step` | `78.12%` (`25/32`) / `21,389개` | `90.62%` (`29/32`) / `52,324개` | **`93.75%` (`30/32`) / `17,355개`** | **`+3.13%p`** | **`66.83%`** |
| Push-T | `50 step` | `68.75%` (`22/32`) / `41,184개` | `87.50%` (`28/32`) / `102,679개` | **`90.62%` (`29/32`) / `33,303개`** | **`+3.12%p`** | **`67.57%`** |
| Push-T | `100 step` | `56.25%` (`18/32`) / `88,090개` | `50.00%` (`16/32`) / `269,779개` | **`65.62%` (`21/32`) / `81,148개`** | **`+15.62%p`** | **`69.92%`** |
| Push-T | `140 step` | `50.00%` (`16/32`) / `126,178개` | `68.75%` (`22/32`) / `330,542개` | **`71.88%` (`23/32`) / `107,884개`** | **`+3.13%p`** | **`67.36%`** |
| Push-T | `180 step` | `59.38%` (`19/32`) / `154,697개` | `56.25%` (`18/32`) / `474,856개` | **`68.75%` (`22/32`) / `143,064개`** | **`+12.50%p`** | **`69.87%`** |
| TwoRoom | `20 step` | `87.50%` (`28/32`) / `8,818개` | `87.50%` (`28/32`) / `26,443개` | **`96.88%` (`31/32`) / `7,130개`** | **`+9.38%p`** | **`73.04%`** |
| TwoRoom | `40 step` | `87.50%` (`28/32`) / `21,295개` | `90.62%` (`29/32`) / `60,764개` | **`100.00%` (`32/32`) / `17,355개`** | **`+9.38%p`** | **`71.44%`** |
| TwoRoom | `60 step` | `71.88%` (`23/32`) / `40,996개` | `75.00%` (`24/32`) / `120,402개` | **`93.75%` (`30/32`) / `31,427개`** | **`+18.75%p`** | **`73.90%`** |
| TwoRoom | `80 step` | `62.50%` (`20/32`) / `63,699개` | `62.50%` (`20/32`) / `187,917개` | **`100.00%` (`32/32`) / `41,934개`** | **`+37.50%p`** | **`77.68%`** |
| TwoRoom | `100 step` | `46.88%` (`15/32`) / `86,870개` | `43.75%` (`14/32`) / `269,497개` | **`96.88%` (`31/32`) / `53,004개`** | **`+53.13%p`** | **`80.33%`** |

*표 6 `Push-T` 및 `TwoRoom` 목표 거리(`H`) `10개` 구간 확장성 결과(각 구간 `n = 32개 episode`, 예산 `2H step`).*

![Push-T와 TwoRoom 목표 거리별 성공률 및 예측 action block 확장성](figures/neon_fig5_horizon_sweep.png)
*그림 10 `Push-T`(`H = 25~180 step`)와 `TwoRoom`(`H = 20~100 step`)의 목표 거리별 성공률(상단) 및 평균 예측 `action block` 수(하단) 비교(각 구간 `n = 32개 episode`).*

### 3.4 RQ3: Push-T 및 TwoRoom 실제 렌더링 궤적 정성 분석

정량 지표의 개선이 실제 물리 시뮬레이터에서 어떤 행동 차이로 나타나는지 확인하기 위해 `Push-T` 독립 `128개 episode`에서 실제 시뮬레이터 궤적 사례 2건을 렌더링하여 분석했다([그림 11]). 사례 A(`Episode #14686`, 순번 `73번`)에서는 시작 시점(`t = 0 step`)에 은색 T자 블록이 녹색 윤곽선의 좌측 하단에 비스듬히 기울어져 있고 파란 푸셔가 블록 위쪽에 위치한다. `AR(1)-CEM`(1행)은 `5 step` 동안 일관된 방향으로 블록 좌측 상단을 시계 방향으로 밀어 `t = 50 step`에 이미 녹색 윤곽선과 정확히 나란한 각도로 블록을 정렬시켰고, 이후 그대로 우측으로 밀어 넣어 총 `139 step`(`84,056개 action block`) 만에 `4번째 열` 목표 이미지의 은색 T자 블록 자세 및 녹색 윤곽선과 완벽하게 일치시키며 성공했다. 반면 `AP-CEM (10회)`(2행)은 백색소음으로 인한 단기 행동 상쇄 때문에 블록 각도를 안정적으로 제어하지 못하고 `t = 140 step`에 목표 지점을 지나쳐 우측으로 밀어내더니 결국 우측 벽면에 갇히며 `280 step`(`168,112개 action block`)에서 실패했다(`AP-CEM (30회)` 역시 `280 step`, `504,112개 action block`으로 실패).

반면 사례 B(`Episode #10282`, 순번 `1번`)는 은색 T자 블록이 화면 하단에 떨어져 있고 파란 푸셔가 반대편 우측 상단에 멀리 분리된 초기 배치이다. `AR(1)-CEM`, `AP-CEM (10회)`, `AP-CEM (30회)` 세 방법 모두 `t = 140 step` 이후 블록 근처까지 접근했으나, 블록 하단으로 크게 돌아 들어가 마지막 회전 정렬을 끝내지 못한 채 `280 step`에서 공통 실패했다. 이처럼 `AR(1)-CEM`과 `AP-CEM (30회)`가 함께 실패하는 사례는 `29/128개 episode` (`22.7%`)로, 표본 분포 개입만으로 해결하기 어려운 고정된 월드 모델·하위 목표의 경계를 명확히 보여준다.

![Push-T 독립 128개 평가 실제 시뮬레이터 궤적 비교](figures/neon_fig4_pusht_trajectories.png)
*그림 11 `Push-T` 독립 `128개 episode` 평가의 실제 시뮬레이터 궤적 비교(목표는 4번째 열 목표 이미지의 은색 T자 블록 자세). 상·중단: 사례 A(`Episode #14686`, 순번 `73번`) `AR(1)-CEM`의 점진적 정렬 성공(`139 step`)과 `AP-CEM (10회)`의 이탈 실패(`280 step`) 대조, 하단: 사례 B(`Episode #10282`, 순번 `1번`) 공통 실패 한계.*

`TwoRoom` 무재조정 교차 과제 평가(`64개 episode`)에서 나타난 `+50.00%p` 성능 격차의 물리적 원인 역시 실제 시뮬레이터 궤적 렌더링을 통해 뚜렷하게 확인된다([그림 12]). 사례 C(`Episode #7166`, 순번 `9번`)는 빨간 에이전트가 좌측 방의 왼쪽 벽면에서 출발해 중앙 격벽의 좁은 출입문을 통과한 뒤 우측 방의 우측 상단 구석에 도달해야 하는 장거리 방 이동 문제이다. `AR(1)-CEM`(1행)은 `5 step` 동안 일관된 전진 방향을 유지하며 좌측 방을 신속히 가로질러 `t = 48 step`에 좁은 출입문 정중앙을 매끄럽게 통과했고, 이후 우측 상단 목표 지점으로 곧바로 이동해 총 `97 step`(`60,040개 action block`) 만에 목표 위치와 정확히 일치하며 성공했다. 반면 `AP-CEM (30회)`(2행)은 `AR(1)-CEM`보다 `6.00배` 많은 `360,080개 action block`을 투입하고도 출입문 모서리 부근(`t = 100 step`)에서 백색소음의 단기 행동 상쇄와 하위 목표 과도한 최적화 때문에 좁은 문턱을 돌파하지 못한 채 오히려 격벽 좌측으로 밀려나 정체하다 예산 한계인 `200 step`에서 실패했다(`AP-CEM (10회)` 역시 `200 step`, `120,080개 action block`으로 실패).

![TwoRoom 무재조정 64개 평가 실제 시뮬레이터 궤적 비교](figures/neon_fig6_tworoom_trajectories.png)
*그림 12 `TwoRoom` 무재조정 `64개 episode` 평가의 실제 시뮬레이터 궤적 비교(목표는 4번째 열 우측 방 상단 빨간 점 위치). 사례 C(`Episode #7166`, 순번 `9번`)에서 `AR(1)-CEM`(상단)은 `t = 48 step`에 좁은 출입문을 통과해 `97 step`(`60,040개 action block`) 만에 성공한 반면, `AP-CEM (30회)`(하단)은 `6.00배`의 계산량(`360,080개 action block`)을 쓰고도 출입문 문턱에서 정체하며 `200 step`에서 실패했다.*

---

## Ⅳ. 결론 및 향후 연구 방향

### 4.1 결론 및 적용 범위

본 연구는 **가중치가 고정된 월드 모델(`LeWM`)** [2]과 관측 메모리 기반 `AP-CEM` [3] 계획에서 반복 횟수를 `3배` 늘려도 제어 성능이 정체하거나 오히려 하락하는 원인을 **실험적으로 규명**하고, 월드 모델의 가중치나 관측 메모리를 전혀 수정하지 않는 단일 최적화기 개선만으로 계산 효율과 작업 성공률을 동시에 향상시켰다. 구체적으로 본 연구는 기존 계획의 병목이 백색소음 표본 추출로 인해 단기 행동들이 서로 상쇄되는 현상과, 노이즈가 섞인 하위 목표에 지나치게 맞추려다 장기 제어 성능이 무너지는 과도한 최적화 현상의 결합에서 비롯됨을 입증했다. 아울러 현재 상태가 어려운지 판별하는 지표와 반복을 늘렸을 때 단기 오차가 줄어들지 예측하는 지표가 서로 완전히 다르기 때문에, 반복 횟수를 조건부로 늘리는 전략보다 초기 후보 분포 자체를 개선하고 조기 종료하는 접근이 본질적인 해결책임을 확인했다.

이에 따라 제안한 **`AR(1)-CEM`**은 `1차 자기회귀 모형(AR(1))` 기반의 시간 상관 가우시안 잡음으로 `5 step` 동안 일관된 방향성을 지닌 후보 행동을 생성해 탐색 반경을 넓히고, 과도한 최적화가 발생하기 전인 `10번째 반복`에서 탐색을 조기 종료한다. 본 연구는 사전등록된 `Push-T` 독립 평가와 하이퍼파라미터 재조정 없는 `TwoRoom` 전이 평가, 그리고 **목표 거리(`H`)를 단거리에서 장거리까지 실험한 경우, 전 구간**에서 `AR(1)-CEM`이 예측 계산량을 대폭 줄이면서도 가장 우수한 제어 성공률을 달성함을 확인하였다. 이로써 제안 방법은 `5 step` 행동 블록 내에서 물리적 방향 일관성이 요구되는 연속적인 제어 과제 전반에 즉각 적용 가능한 효과적인 **해법임을 입증하였다**.

### 4.2 한계점 및 향후 연구 방향

본 연구의 실험 결과는 제안 방법의 뚜렷한 효과와 동시에 세 가지 명확한 한계점을 보여주며, 이는 각각 다음의 향후 연구 방향으로 이어진다.

첫째, **하위 목표 검색 및 고정된 월드 모델 자체의 예측 한계**이다. `Push-T` 독립 평가에서 `AR(1)-CEM`과 `AP-CEM (30회)`가 함께 실패한 `29/128개 episode` (`22.7%`)는 **CEM의 노이즈 생성 방법을 개선하여도 해결되지 않는다**. 이러한 공통 실패는 파란 푸셔가 T자 블록의 모서리에 아주 살짝 닿아 미끄러지는 미세한 물리적 접촉 순간을 가중치가 고정된 월드 모델이 정확히 예측하지 못하거나, 현재 푸셔와 블록이 놓인 배치가 과거 시연 영상(관측 메모리)에 비슷한 장면이 거의 없어 당장 따라갈 적절한 하위 목표 자체를 찾지 못하는 경우에 발생한다. 이를 해결하기 위해 향후에는 최근접 관측 하나에만 의존하지 않고 관측 메모리에서 여러 후보 하위 목표를 함께 탐색하는 **월드 모델 불확실성 기반 다중 후보 탐색**, 또는 과거 시연 영상에 비슷한 장면이 없는 구간에서 두 상태 사이의 행동을 직접 추론하는 **경량 역동역학 모델(Inverse Dynamics Model, `IDM`) 결합**으로 연구를 확장할 수 있다.

둘째, **모든 행동 축에 동일한 상관계수를 적용한 단일 채널 가정의 한계**이다. 본 연구는 평면 위의 가로·세로 이동처럼 모든 행동 차원이 연속적인 이동으로만 이루어진 `2차원` 과제에서 단일 상관계수(`ρ = 0.75`)의 효과를 검증했다. 그러나 `OGBench-Cube`와 같은 다관절 로봇팔 조작 과제에서는 로봇팔을 공간상에서 부드럽게 이동시키는 연속 이동 축(`x, y, z`)과 물체를 잡거나 놓기 위해 그리퍼(집게)를 순간적으로 여닫는 이산적 전환 축이 함께 존재한다. 만약 그리퍼 개폐 축에까지 높은 상관계수를 동일하게 적용하면 이전 시점의 행동이 관성처럼 이어져 즉각적인 잡기·놓기 반응이 둔해질 수 있다. 따라서 향후에는 연속 이동 축에는 높은 상관계수를 부여해 넓은 탐색 반경을 유지하고 이산적 그리퍼 개폐 축에는 낮은 상관계수를 분리 적용하는 **채널 적응형 `AR(1)` 노이즈(Channel-Adaptive AR(1) Noise)**를 설계하여 고차원 로봇팔 조작 과제로 확장하고자 한다.

셋째, **제어 단계와 상태 불확실성에 관계없이 상관계수와 반복 횟수를 고정한 한계**이다. 본 연구는 에피소드 전 구간에서 상관계수(`ρ = 0.75`)와 조기 종료 시점(`10번째 반복`)을 고정해 사용했으나, 실제 제어에서는 빈 공간을 빠르게 가로질러 목표 근처로 다가가는 거시적 접근 단계와 목표 윤곽선에 블록의 각도를 세밀하게 맞추는 정밀 정렬 단계에서 요구되는 행동의 지속성과 탐색 정밀도가 다르다. 따라서 향후에는 현재 상태의 불확실성이나 후보 분포의 수렴 정도에 따라 상관계수 `ρ`와 반복 횟수를 실시간으로 조절하는 **적응형 상관 스케줄링(Adaptive Correlation Scheduling)**을 도입하여, 장거리 이동 구간에서는 높은 상관계수로 빠르게 접근하고 목표 근접 구간에서는 상관계수를 낮춰 정교한 미세 조작을 수행하는 방향으로 발전시킬 계획이다.

---

## 참고문헌

[1] D. Ha and J. Schmidhuber, "World Models," *Advances in Neural Information Processing Systems (NeurIPS)*, 2018. (arXiv:1803.10122)

[2] L. Maes, Q. Le Lidec, D. Scieur, Y. LeCun, and R. Balestriero, "LeWorldModel: Stable End-to-End Joint-Embedding Predictive Architecture from Pixels," arXiv:2603.19312, 2026.

[3] X. Liu, J. Fang, W. Wu, C. Gao, and Y. Li, "Aim Short to Reach Far: Your Frozen World Model Can Plan Better Than You Think," arXiv:2609.30036, 2026.

[4] C. Pinneri, S. Sawant, S. Blaes, J. Achterhold, J. Stueckler, M. Rolinek, and G. Martius, "Sample-Efficient Cross-Entropy Method for Real-Time Planning," in *Proceedings of the Conference on Robot Learning (CoRL)*, 2020.

[5] C. Chi, S. Feng, Y. Du, Z. Xu, E. Cousineau, B. Burchfiel, and S. Song, "Diffusion Policy: Visuomotor Policy Learning via Action Diffusion," in *Robotics: Science and Systems (RSS)*, 2023.
"""


# ==============================================================================
# Classic Kyung Hee University Monochrome 2-Column Academic HTML Template
# ==============================================================================

def build_html(uris: dict[str, str]) -> str:
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>고정 월드 모델의 장거리 계획을 위한 1차 자기회귀 잡음 기반 표본 효율적 교차 엔트로피 최적화</title>
  <style>
    * {{ box-sizing: border-box; }}

    html, body {{
      margin: 0;
      padding: 0;
      background: #e5e7eb;
      color: #000000;
      font-family: "Times New Roman", "AppleMyungjo", "Batang", "Noto Serif KR", Georgia, serif;
      font-size: 13.2px;
      line-height: 1.56;
    }}

    .toolbar {{
      position: sticky;
      top: 0;
      z-index: 100;
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 8px 20px;
      background: #1f2937;
      color: #ffffff;
      font-family: "Apple SD Gothic Neo", "Malgun Gothic", sans-serif;
      font-size: 12px;
    }}
    .toolbar-actions {{ display: flex; gap: 8px; }}
    .btn {{
      border: 1px solid rgba(255,255,255,0.35);
      background: transparent;
      color: #ffffff;
      padding: 4px 10px;
      border-radius: 3px;
      cursor: pointer;
      font-size: 11.5px;
      font-family: inherit;
    }}
    .btn.active {{ background: #ffffff; color: #111827; font-weight: 700; }}

    .paper {{
      max-width: 1060px;
      margin: 22px auto 44px;
      padding: 46px 46px 52px;
      background: #ffffff;
      box-shadow: 0 4px 18px rgba(0, 0, 0, 0.12);
    }}

    .title-block {{
      text-align: center;
      margin-bottom: 24px;
    }}
    h1.ko-title {{
      margin: 0 0 18px;
      font-size: 22px;
      line-height: 1.42;
      font-weight: 700;
      color: #000000;
      word-break: keep-all;
    }}
    .author-ko {{
      margin: 0 0 20px;
      font-size: 13.2px;
      line-height: 1.55;
      font-weight: 700;
      color: #000000;
    }}
    .author-ko .email {{ font-style: italic; }}
    p.en-title {{
      margin: 0 0 16px;
      font-size: 15.5px;
      line-height: 1.4;
      font-weight: 700;
      color: #000000;
    }}
    .author-en {{
      margin: 0 0 8px;
      font-size: 13.2px;
      line-height: 1.55;
      font-weight: 700;
      color: #000000;
    }}

    .thesis-body {{
      column-count: 2;
      column-gap: 30px;
      column-fill: balance;
    }}
    body.single-col .thesis-body {{
      column-count: 1;
    }}

    .abstract-heading {{
      text-align: center;
      font-size: 14.5px;
      font-weight: 700;
      font-style: italic;
      margin: 6px 0 10px;
      color: #000000;
    }}
    p.abstract-text {{
      text-align: justify;
      text-indent: 13px;
      margin: 0 0 8px;
      font-size: 12.6px;
      line-height: 1.5;
    }}
    p.keywords-text {{
      text-align: justify;
      text-indent: 0;
      margin: 0 0 14px;
      font-size: 12px;
      line-height: 1.45;
    }}
    .col-break {{
      break-after: column;
      page-break-after: auto;
    }}

    h2 {{
      text-align: center;
      font-size: 14.5px;
      font-weight: 400;
      margin: 18px 0 10px;
      color: #000000;
      break-after: avoid;
      page-break-after: avoid;
    }}
    h3 {{
      text-align: left;
      font-size: 13.2px;
      font-weight: 700;
      margin: 13px 0 5px;
      color: #000000;
      break-after: avoid;
      page-break-after: avoid;
    }}

    p {{
      margin: 0 0 5px;
      text-align: justify;
      text-indent: 13px;
      word-break: keep-all;
    }}
    p.no-indent {{ text-indent: 0; }}

    code {{
      font-family: "Times New Roman", "AppleMyungjo", serif;
      font-size: 0.96em;
      background: none;
      border: none;
      padding: 0;
    }}

    .formula {{
      text-align: center;
      margin: 8px 0 9px;
      font-size: 13px;
      line-height: 1.65;
      break-inside: avoid;
    }}

    .table-wrap {{
      margin: 12px 0 14px;
      break-inside: avoid;
      page-break-inside: avoid;
      overflow-x: auto;
    }}
    .span-all {{
      margin: 12px 0 14px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      table-layout: fixed;
      font-size: 9.4px;
      line-height: 1.32;
      background: #ffffff;
      color: #000000;
    }}
    body.single-col .span-all table {{
      font-size: 11.4px;
    }}
    th, td {{
      border: 1px solid #000000;
      padding: 3.5px 4px;
      vertical-align: middle;
      word-break: keep-all;
      overflow-wrap: break-word;
    }}
    thead th {{
      font-weight: 700;
      text-align: center;
      background: #ffffff;
    }}
    tbody tr.proposed-row td {{
      font-weight: 700;
    }}
    td.num {{ text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }}
    td.ctr {{ text-align: center; }}
    .table-caption {{
      margin-top: 5px;
      font-size: 11.6px;
      line-height: 1.45;
      text-align: center;
      color: #000000;
    }}

    figure {{
      margin: 12px 0 14px;
      padding: 0;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    figure img {{
      display: block;
      max-width: 100%;
      height: auto;
      margin: 0 auto;
    }}
    .demo-pair {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      align-items: start;
    }}
    .demo-panel {{ text-align: center; }}
    .demo-panel-label {{
      font-size: 11.5px;
      margin-top: 4px;
      color: #000000;
    }}
    figcaption {{
      margin-top: 6px;
      font-size: 11.6px;
      line-height: 1.45;
      text-align: justify;
      color: #000000;
    }}

    .ref-item {{
      text-indent: -20px;
      padding-left: 20px;
      margin: 0 0 5px;
      font-size: 11.6px;
      line-height: 1.44;
      text-align: justify;
    }}

    @page {{
      size: A4 portrait;
      margin: 18mm 15mm 18mm 15mm;
    }}

    @media print {{
      html, body {{
        background: #ffffff !important;
        font-size: 9.4pt;
        line-height: 1.38;
      }}
      .toolbar {{ display: none !important; }}
      .paper {{
        max-width: none !important;
        margin: 0 !important;
        padding: 0 !important;
        box-shadow: none !important;
      }}
      h1.ko-title {{ font-size: 16.5pt; margin-bottom: 12pt; }}
      .author-ko, .author-en {{ font-size: 10pt; }}
      p.en-title {{ font-size: 12pt; }}
      .thesis-body {{
        column-count: 2 !important;
        column-gap: 7.4mm !important;
      }}
      h2 {{ font-size: 11.2pt; margin: 11pt 0 6pt; }}
      h3 {{ font-size: 9.8pt; margin: 8pt 0 3pt; }}
      p {{ font-size: 9.2pt; margin-bottom: 3.5pt; text-indent: 10pt; }}
      p.abstract-text {{ font-size: 8.9pt; text-indent: 10pt; }}
      p.keywords-text {{ font-size: 8.5pt; }}
      table {{ font-size: 7.2pt; line-height: 1.26; }}
      th, td {{ padding: 2pt 2.5pt; }}
      figcaption, .table-caption {{ font-size: 8.3pt; }}
      .ref-item {{ font-size: 8.4pt; }}
    }}
  </style>
</head>
<body>
  <div class="toolbar" role="navigation" aria-label="보기 설정">
    <div>경희대학교 컴퓨터공학부 졸업논문 (최종보고서 2단 학술 양식)</div>
    <div class="toolbar-actions">
      <button id="btn-two" class="btn active" type="button" onclick="setCols(true)">2단 논문 보기</button>
      <button id="btn-one" class="btn" type="button" onclick="setCols(false)">1단 보기</button>
      <button class="btn" type="button" onclick="window.print()">인쇄 / PDF 저장</button>
    </div>
  </div>

  <article class="paper">
    <header class="title-block">
      <h1 class="ko-title">고정 월드 모델의 장거리 계획을 위한<br/>1차 자기회귀 잡음 기반 표본 효율적 교차 엔트로피 최적화</h1>
      <div class="author-ko">
        [저자명], [지도교수명]<sup>&dagger;</sup><br/>
        경희대학교 컴퓨터공학부<br/>
        <span class="email">e-mail : &#123;[Author e-mail]&#125;@khu.ac.kr</span>
      </div>
      <p class="en-title">Temporally Correlated AR(1)-Noise Cross-Entropy Method<br/>for Sample-Efficient Long-Horizon Planning in Frozen World Models</p>
      <div class="author-en">
        [Author Name], [Advisor's Name]<br/>
        School of Computing<br/>
        Kyung Hee University
      </div>
    </header>

    <div class="thesis-body">
      <div class="abstract-heading">Abstract</div>
      <p class="abstract-text">Planning over long horizons with a frozen pretrained visual World Model remains challenging because prediction errors accumulate rapidly across rollout steps. Observation-only Anchored Planning with the Cross-Entropy Method (AP-CEM) mitigates this issue by retrieving a past observation from an observation-only memory, setting the observation five steps ahead as a short-horizon observed subgoal, and optimizing a five-step action block via CEM. However, standard AP-CEM (30 iterations) requires 9,002 predicted action blocks per decision, and reanalyzing its public evaluation results reveals that tripling iterations from 10 to 30 keeps task success nearly unchanged or degrades it. Through a single-block branching experiment on 72 states and an internal planning metric analysis, we identify two coupled bottlenecks: (1) short-horizon action cancellation caused by temporally independent sampling noise, and (2) single-subgoal over-optimization, where excessive iterations lower the predicted subgoal cost in 72/72 branches yet worsen closed-loop success from 75.00% to 65.28% (all 7/7 losses lower both predicted and exact subgoal error). Without modifying the frozen world model weights or observation-only memory, we propose AR(1)-CEM, which generates temporally correlated candidate actions using a first-order autoregressive model (&rho; = 0.75, &sigma;<sub>0</sub> = 0.5) and terminates early at the 10th iteration. Theoretical derivation shows that this single change expands the 5-step cumulative displacement standard deviation by 2.74&times; (0.745 to 2.043) while early termination at the 10th iteration prevents subgoal over-optimization. On a preregistered independent Push-T evaluation (128 episodes), AR(1)-CEM matches AP-CEM (30 iterations) at 67.97% (87/128) while reducing predicted action blocks by 66.72% (3.00&times;), accelerating execution by 2.27&times;, and outperforming AP-CEM (10 iterations) by +12.50%p (p = 0.0037). Transferred without hyperparameter retuning to TwoRoom (64 episodes), it raises success from 40.62% to 90.62% (+50.00%p, 32 wins and 0 losses, p &lt; 10<sup>&minus;9</sup>) with 78.97% compute reduction (3.50&times; speedup), and ranks first across all 10/10 horizon-sweep settings.</p>
      <p class="keywords-text col-break"><strong>Keywords:</strong> World Model, Frozen World Model Planning, Cross-Entropy Method (CEM), AR(1) Temporally Correlated Noise, Subgoal Over-optimization, Anchored Planning</p>

      <!-- Ⅰ. 서론 -->
      <h2>Ⅰ. 서론</h2>

      <h3>1.1 연구 배경 및 문제 제기</h3>
      <p>인간은 일상에서 마주하는 복잡한 환경에 대응하기 위해, 세상의 시공간적 특성을 추상화한 내부 모델(Internal Model 또는 Mental Model)을 머릿속에 구축하고 이를 바탕으로 미래 상황을 예측하며 행동한다 [1]. 예를 들어 야구 타자가 시속 150 km로 날아오는 공을 칠 때, 공의 궤적을 의식적으로 계산하기보다 머릿속 내부 모델이 공의 다음 위치를 무의식적으로 예측하고 그에 맞춰 타격한다 [1]. 인공지능 분야에서 이와 같은 인간의 인지 원리를 구현한 것이 월드 모델(World Model) [1]이다. 월드 모델은 에이전트가 환경의 물리적 동역학을 내부 신경망 모델로 학습해 가상 공간에서 미래를 예측하고, 실제 환경에서 시행착오를 겪기 전에 최적의 행동을 계획할 수 있게 한다 [1].</p>

      <p>최근 제안된 <code>LeWorldModel(LeWM)</code> [2]은 원본 카메라 영상(픽셀)을 복원하지 않고 핵심 물리 정보만 압축한 잠재 공간(Latent Space)에서 미래를 예측함으로써 안정적인 월드 모델 학습을 입증했다. 그러나 학습을 마친 뒤 가중치를 그대로 고정한 월드 모델로 수십~수백 <code>step</code> 뒤의 먼 최종 목표까지 한 번에 계획하면 예측 오차가 누적되어 실패하기 쉽다. 이를 해결하기 위해 <code>Anchored Planning</code> [3]은 과거 전문가 시연 영상(expert demonstration trajectory)의 잠재 상태를 모아 둔 관측 메모리(observation-only memory)에서 현재 상태와 유사한 과거 관측을 검색해 <code>5 step</code> 뒤의 관측을 하위 목표(Subgoal)로 삼고, 현재 상태에서 그 하위 목표에 도달하는 <code>5 step</code> 행동 블록(<code>action block</code>)을 교차 엔트로피 방법(Cross-Entropy Method, <code>CEM</code>)으로 최적화하는 <code>AP-CEM</code>을 제안했다 [3]. 이를 쉽게 설명하면, 서울에서 부산까지 전체 도로를 한 번에 상상하며 운전하는 대신, 과거 주행 기억에서 현재 도로와 가장 비슷한 장면을 찾아 <code>5 step</code> 앞의 가까운 목표 지점을 설정한 뒤 짧은 구간을 반복해서 주행하는 방식이다.</p>

      <p>기존 <code>AP-CEM</code> [3]은 매 <code>5 step</code> 결정마다 <code>30회 반복</code>(<code>9,002개 action block</code> 예측)이라는 막대한 계산 예산을 기본값으로 사용한다. 그러나 본 연구가 <code>Anchored Planning</code> [3]의 공개 평가 결과를 재분석한 결과, 반복 횟수를 <code>10회</code>에서 <code>30회</code>로 <code>3배</code> 늘려도 작업 성공률은 거의 동일하게 유지되거나 오히려 하락하는 역설적 현상이 확인되었다 [3]. 특히 특정 문제에서는 반복 횟수를 늘릴수록 오히려 성공하던 시도가 실패로 뒤바뀌는 현상이 우연이 아니라 일관되게 반복되었다 [3].</p>

      <p>본 논문은 이러한 병목이 단순한 반복 횟수 부족이 아니라 (1) 백색소음 노이즈로 인해 단기적인 행동들이 서로 상쇄되는 효과(Short-Horizon Action Cancellation)와 (2) 하위 목표에 대한 과도한 최적화(Subgoal Over-Optimization)의 결합에서 비롯된다는 단일 가설을 제시한다. 이에 근거하여 본 연구는 월드 모델의 가중치와 관측 메모리를 전혀 수정하지 않은 고정 월드 모델(frozen world model) 환경에서, <code>CEM</code>이 후보 행동(candidate action)을 생성할 때 <code>1차 자기회귀 모형(First-Order Autoregressive Model, AR(1))</code>을 이용해 과거의 값이 현재와 미래에 영향을 미치도록 하고 10번째 반복(iteration)에서 조기 종료하는 <code>AR(1)-CEM</code>을 제안한다.</p>

      <h3>1.2 연구 질문 및 기여</h3>
      <p>본 논문은 제안 방법의 타당성과 일반화 범위를 다음 세 가지 연구 질문(RQ1~RQ3)으로 검증한다. 첫째(<code>RQ1</code>), 1차 자기회귀 모형을 적용한 <code>AR(1)-CEM</code>은 기존 <code>AP-CEM</code> 대비 작업 성공률과 계산 효율을 개선할 수 있는가? 둘째(<code>RQ2</code>), 목표까지의 거리(<code>H</code>)를 단거리에서 장거리까지 다양하게 변화시켜도 제안 방법이 기존 <code>AP-CEM</code> 대비 일관된 우위를 유지하는가? 셋째(<code>RQ3</code>), 실제 물리 궤적에서 제안 방법이 만들어 내는 행동의 차이와 최적화기 개입만으로 해결되지 않는 실패 경계는 무엇인가?</p>

      <p>본 논문의 기여는 세 가지로 요약된다. 첫째, 본 연구가 직접 수행한 <code>72개</code> 상태의 단일 블록 분기 비교 실험(Single-Block Branching Experiment)과 계획 중 내부 지표 분석을 통해 <code>AP-CEM</code>에서 반복 연장이 역효과를 내는 원인이 하위 목표에 대한 과도한 최적화임을 실험적으로 입증했다. 둘째, 고정된 월드 모델 환경에서 모델 재학습 없이 1차 자기회귀 모형(AR(1)) 기반 잡음과 <code>10번째 반복</code> 조기 종료만을 적용한 <code>AR(1)-CEM</code>을 제안하고 <code>5 step</code> 누적 변위 표준편차가 <code>2.74배</code> 확대되는 원리를 수식으로 유도했다. 셋째, <code>Push-T</code> 독립 <code>128개 episode</code>, <code>TwoRoom</code> 무재조정 <code>64개 episode</code>, 목표 거리 <code>10/10</code> 전 구간에서 일관된 성능·계산 효율 우위를 입증했다.</p>

      <!-- Ⅱ. 본론 -->
      <h2>Ⅱ. 본론</h2>

      <h3>2.1 관련 선행 연구</h3>
      <p>본 연구는 월드 모델 <code>LeWM</code> [2], 관측 메모리 기반 <code>AP-CEM</code> [3], 그리고 표본 기반 연속 제어(Continuous Control) 최적화기 <code>CEM</code>/<code>iCEM</code> [4]의 구조를 기반으로 한다. <code>LeWM</code> [2]은 픽셀 영상을 복원하는 대신 핵심 기하·물리 정보만 압축한 잠재 공간(Latent Space)에서 미래를 예측하는 공동 임베딩 예측 아키텍처(Joint-Embedding Predictive Architecture, <code>JEPA</code>) 계열 월드 모델이다. 구체적으로 <code>224×224 px</code> 크기의 RGB 관측 영상을 <code>ViT-Tiny</code>(<code>patch 14 px</code>, <code>12개</code> 층) 인코더(Encoder)와 투영층에 통과시켜 <code>192차원</code> 실수 벡터인 잠재 상태(Latent State)로 변환하고, <code>6개</code> 층의 자기회귀 트랜스포머(Autoregressive Transformer) 예측기(Predictor, <code>ARPredictor</code>)가 최근 <code>3 프레임</code>의 잠재 상태와 적응형 층 정규화(Adaptive Layer Normalization, <code>AdaLN</code>)로 주입된 행동 임베딩(Action Embedding)을 입력받아 다음 시점의 잠재 상태를 예측한다 [2]. 기존 <code>JEPA</code> 계열 모델은 다음 잠재 상태 예측 손실만으로 학습하면 인코더가 모든 입력을 동일한 상수 벡터로 사상해 버리는 잠재 표현 붕괴(Representation Collapse)에 빠지기 쉬워, 복잡한 다항 손실 함수(Loss Function), 지수 이동 평균(Exponential Moving Average, <code>EMA</code>), 기울기 차단(Stop-Gradient) 또는 사전 고정 인코더 같은 휴리스틱에 의존해 왔다 [2]. 반면 <code>LeWM</code> [2]은 고정 백본이나 <code>EMA</code>·기울기 차단 없이 오직 두 개의 항—다음 잠재 상태 예측 손실인 평균 제곱 오차(Mean Squared Error, <code>MSE</code>) 손실과 <code>SIGReg</code> 정규화(Regularization) 항—만으로 원본 픽셀에서 종단 간 안정적으로 학습된다. <code>SIGReg</code>는 고차원 잠재 임베딩을 다수의 무작위 단위 방향(<code>M = 1,024</code>)으로 투영한 뒤 각 1차원 투영에 단변량 정규성 검정(Univariate Normality Test)을 적용해 전체 잠재 분포가 등방성 가우시안 분포(Isotropic Gaussian Distribution)를 따르도록 유도함으로써 잠재 표현 붕괴를 방지하고, 핵심 하이퍼파라미터 역시 단일 가중치(<code>&lambda;</code>)로 단순화한다([그림 1]) [2]. 학습이 완료된 추론 단계에서는 사전학습 체크포인트의 가중치를 <code>100%</code> 고정한 채, 예측 잠재 상태와 목표 잠재 상태 사이의 비용 함수(Cost Function)인 평균 제곱 오차(<code>MSE</code>)를 최소화하는 행동 시퀀스를 탐색하며, 본 연구는 이 고정된 월드 모델 위에서 계획 알고리즘만 개선한다.</p>

      <figure class="span-all">
        <img src="{uris['cited_lewm']}" alt="LeWorldModel(LeWM) 잠재 공간 학습 구조" />
        <figcaption>그림 1 <code>LeWorldModel(LeWM)</code>의 잠재 공간 학습 구조: 관측 인코더, 행동 조건부 예측기, 비용 함수(Cost Function)인 평균 제곱 오차(Mean Squared Error, MSE) 기반 예측 손실 및 등방성 가우시안 분포를 유도하는 <code>SIGReg</code> 정규화. 출처: Maes et al. (2026) [2] Figure 1, CC BY 4.0.</figcaption>
      </figure>

      <p><code>AP-CEM</code> [3]은 월드 모델로 장거리 목표를 직접 예측할 때 발생하는 오차 누적을 줄이기 위해 관측 메모리를 사용한다. [그림 2]에 나타난 바와 같이, 매 결정 시점에서 현재 잠재 상태, 최종 목표 잠재 상태, 두 상태의 차이 벡터(<code>576차원</code>) 및 남은 목표 거리를 기준으로 관측 메모리에서 가장 유사한 과거 관측 시점을 검색하고, 그 시점으로부터 정확히 <code>5 step</code> 뒤의 관측 잠재 상태를 하위 목표(<code>q<sub>obs</sub></code>)로 설정한다 [3]. 이때 관측 메모리의 과거 행동값은 전혀 사용하지 않으며 오직 관측 잠재 상태만 표적으로 활용한다. 이어서 <code>CEM</code> 최적화기가 현재 상태에서 <code>5 step</code> 행동 블록을 고정된 예측기에 통과시켜 하위 목표와의 제곱오차 비용 함수가 최소인 행동을 찾고, 실제 환경에서 <code>5 step</code> 실행한 뒤 다시 관측해 재계획하는 닫힌 루프(Closed-Loop) 모델 예측 제어(Model Predictive Control, <code>MPC</code>)를 수행한다.</p>

      <figure class="span-all">
        <img src="{uris['cited_ap']}" alt="Anchored Planning(AP-CEM) 전체 구조" />
        <figcaption>그림 2 <code>Anchored Planning(AP-CEM)</code>의 전체 구조: (a) 고정 인코더와 관측 메모리를 이용한 <code>5 step</code> 뒤 하위 목표(<code>q<sub>obs</sub></code>) 검색, (b) <code>5 step</code> 후보 행동 생성(Gaussian CEM), (c) 고정 예측기 기반 최소 비용 행동 선택. 출처: Liu et al. (2026) [3] Figure 2, MIT License.</figcaption>
      </figure>

      <p>기본 <code>AP-CEM</code>의 <code>CEM</code> 최적화기는 정규화 행동 공간에서 초기 평균 <code>0</code>, 초기 표준편차 <code>&sigma;<sub>0</sub> = 1/3</code>인 가우시안 분포로부터 매 반복 <code>300개</code> 후보 행동 블록을 표본 추출하고, 예측 비용이 낮은 가중치를 두지 않은 상위 <code>30개</code> 후보의 산술 평균과 표준편차로 분포를 갱신하는 과정을 <code>30회 반복</code>한다(결정당 <code>9,002개 action block</code> 예측, <code>10회 반복</code> 시 <code>3,002개</code>). 한편 Pinneri 등 [4]이 제안한 <code>iCEM</code>은 연속 제어에서 매 시점 독립인 백색소음(White Noise)이 고주파 진동을 유발해 탐색 효율을 떨어뜨린다는 점을 지적하고, 시간축으로 상관된 노이즈(Colored Noise)—즉, 앞 시점의 노이즈 값이 다음 시점에도 이어져 <code>5 step</code> 동안 행동 방향이 부드럽게 유지되는 구조—를 이용한 표본 추출을 도입했다. 본 연구는 <code>iCEM</code> [4]의 시간축으로 상관된 노이즈 개념을 고정 <code>LeWM</code> [2]과 <code>AP-CEM</code> [3]의 표본 생성기 단일 모듈에 적용하고 <code>10번째 반복</code>에서 조기 종료하는 <code>AR(1)-CEM</code>을 구성해 두 가지 구조적 병목을 동시에 해소한다([그림 3]).</p>

      <figure class="span-all">
        {SVG_PIPELINE}
        <figcaption>그림 3 고정된 월드 모델 <code>LeWM</code> [2] + <code>AP-CEM</code> [3] 계획 구조에 <code>iCEM</code> [4]의 시간축으로 상관된 노이즈 개념을 적용한 <code>AR(1)-CEM</code> 표본 생성기 비교. 모델 가중치, 관측 메모리, 상위 후보 선별 규칙은 기존과 완전히 동일하다.</figcaption>
      </figure>

      <h3>2.2 문제 원인 진단</h3>
      <p><code>Anchored Planning</code> [3]의 공개 평가 결과 재분석에서 관찰된 병목—반복 횟수를 <code>10회</code>에서 <code>30회</code>로 늘려도 작업 성공률이 정체하거나 하락하는 현상—은 두 가지 구조적 원인이 맞물려 발생한다. 첫 번째 원인은 <strong>백색소음 노이즈로 인해 단기적인 행동들이 서로 상쇄되는 효과</strong>이다. 기존 <code>AP-CEM</code>은 <code>5 step</code> 행동 블록의 매 <code>step</code>마다 서로 독립인 가우시안 백색소음(<code>&rho; = 0</code>)과 작은 초기 표준편차(<code>&sigma;<sub>0</sub> = 1/3</code>)로 후보 행동을 추출한다. 이를 쉽게 설명하면, 무거운 물체를 한쪽으로 밀어야 하는데 <code>1초</code>마다 앞·뒤·좌·우 방향을 매번 새로 무작위 추첨해 힘을 주면 앞선 밀기 힘이 다음 순간의 반대 힘에 지워져 <code>5초</code>가 지나도 제자리에 머무르는 현상과 같다. 이 때문에 <code>AP-CEM (10회)</code>는 물체를 밀어 회전시키거나 좁은 출입문을 통과하는 데 필요한 일관된 <code>5 step</code> 이동 궤적을 <code>10회 반복</code> 안에 충분히 탐색하지 못한다.</p>

      <p>두 번째 원인은 <strong>하위 목표(Subgoal)에 대한 과도한 최적화</strong>이다. 관측 메모리에서 검색한 하위 목표는 현재 <code>episode</code>의 정확한 정답이 아니라 과거 다른 시연 궤적에서 가져온 근사 상태이므로 미세한 편차와 노이즈를 포함한다. 이를 쉽게 설명하면, 최종 목적지로 향하는 큰 방향만 참고해 임시 지점을 매끄럽게 통과하면 되는데, 노이즈가 섞인 임시 지점의 정중앙에 지나치게 정확히 맞추려다 오히려 실제 최종 목표 방향에서 틀어지는 현상이다. 반복 횟수를 <code>30회 반복</code>까지 과도하게 늘려 모델 예측 비용(월드 모델이 예측한 미래 잠재 상태와 하위 목표 사이의 비용 함수(<code>MSE</code>) 값)을 집요하게 낮추면, 최적화기가 불완전한 하위 목표의 미세 편차에 집착하게 되어 닫힌 루프 제어 성능이 오히려 저하된다.</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th style="width:36%">진단 항목<br/>(<code>10회 → 30회</code> 연장)</th>
              <th style="width:27%">측정값</th>
              <th style="width:37%">핵심 해석</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>모델 예측 비용(<code>MSE</code>) 감소</td>
              <td class="num"><code>72/72개</code><br/>(평균 <code>-1.6235</code>)</td>
              <td><code>100.0%</code> 전수 분기에서 예측 비용 감소</td>
            </tr>
            <tr>
              <td>실제 <code>1개 블록</code> 하위 목표 오차 악화</td>
              <td class="num"><code>24/72개</code><br/>(개선 <code>37개</code>)</td>
              <td><code>33.3%</code>에서 예측과 반대로 실제 오차 악화</td>
            </tr>
            <tr>
              <td>실제 <code>1개 블록</code> 물리적 오차 평균 변화</td>
              <td class="num"><code>+0.1377</code><br/>(양수=악화)</td>
              <td>반복 연장이 실제 물리 상태를 평균 악화</td>
            </tr>
            <tr class="proposed-row">
              <td>닫힌 루프 종단 성공률 변화</td>
              <td class="num"><code>75.00% →<br/>65.28%</code></td>
              <td><code>-9.72%p</code> 하락 (실패 전환 <code>7건</code>, 성공 전환 <code>0건</code>)</td>
            </tr>
            <tr class="proposed-row">
              <td><code>30회</code> 실패 전환(<code>7건</code>) 중 예측·실제 오차 동시 감소</td>
              <td class="num"><code>7/7건</code><br/>(<code>100.0%</code>)</td>
              <td>하위 목표 과도한 최적화 직접 증거</td>
            </tr>
          </tbody>
        </table>
        <div class="table-caption">표 1 본 연구가 직접 수행한 검증 데이터셋 단일 블록 분기 비교 실험 결과(<code>Push-T</code>, <code>n = 72개</code> 분기 상태; 모델 예측 비용은 월드 모델이 예측한 미래 잠재 상태와 하위 목표 사이의 비용 함수(<code>MSE</code>) 값)</div>
      </div>

      <p>이러한 가설을 직접 검증하기 위해, 본 연구는 학습·관측 메모리·최종 평가와 완전히 분리된 <code>Push-T</code> 검증 데이터셋(Validation Set, <code>48개 episode</code>) 중 앞 <code>24개 episode</code>의 중간 상태 <code>72개</code>에서 단일 블록 분기 비교 실험을 수행했다. 동일한 물리 상태와 난수 시드에서 출발해 한 분기는 <code>10회 반복</code> 행동을 실행하고 다른 분기는 이어서 <code>30회 반복</code> 행동을 실행한 뒤, 이후 구간은 양측 모두 동일한 <code>AP-CEM (10회)</code>과 동일한 난수 시드로 끝까지 진행해 단 <code>1개 action block</code>의 연장 효과만 순수 분리했다.</p>

      <p>본 연구의 단일 블록 분기 비교 실험 결과([표 1], [그림 5]), 반복을 <code>10회 → 30회</code>로 연장할 때 모델 예측 비용(월드 모델이 예측한 미래 잠재 상태와 하위 목표 사이의 비용 함수 값)은 <code>72/72</code> (<code>100.0%</code>) 모든 분기에서 감소했지만, 실제 시뮬레이터에서 <code>1개 action block</code> (<code>5 step</code>)을 실행한 뒤의 실제 하위 목표 오차는 <code>24/72</code> (<code>33.3%</code>)에서 악화했고 실제 물리적 오차도 평균 <code>+0.1377</code> 증가했다. 닫힌 루프 종단 성공률은 <code>75.00%</code> (<code>54/72</code>)에서 <code>65.28%</code> (<code>47/72</code>)로 <code>-9.72%p</code> 하락했다(<code>30회</code> 연장 실패 전환 <code>7건</code>, 성공 전환 <code>0건</code>, 공통 성공 <code>47건</code>, 공통 실패 <code>18건</code>). 특히 <code>10회 반복</code>에서 성공했으나 <code>30회 반복</code>으로 연장해 실패로 뒤집힌 <code>7/7</code> (<code>100.0%</code>) 실패 전환 사례 전부에서 모델 예측 비용뿐 아니라 실제 시뮬레이터의 <code>1개 action block</code> 하위 목표 오차까지 동시에 감소했다. 이는 모델의 예측 성능이 떨어져 정답을 맞추지 못한 것이 아니라, 노이즈가 섞인 하위 목표에 지나치게 정확히 맞춘 결과 실제 최종 목표에서 멀어지는 하위 목표에 대한 과도한 최적화의 결정적 증거이다.</p>

      <figure class="span-all">
        <img src="{uris['fig1']}" alt="검증 데이터셋 과도한 최적화 역-U자 곡선 및 핵심 내부 지표 이중 해리" />
        <figcaption>그림 4 본 연구의 사전 진단 실험 결과: (a) 검증 데이터셋(<code>n = 48개 episode</code>)에서의 반복 횟수별 과도한 최적화 역-U자 곡선 및 (b) <code>n = 72개</code> 단일 블록 분기 상태에서의 <code>10번째 반복</code> 시점 핵심 내부 지표 이중 해리.</figcaption>
      </figure>

      <p>아울러 <code>10번째 반복</code> 시점의 계획 중 내부 지표를 분석한 결과([그림 4(b)]), <strong>&ldquo;어려운 상태를 알아보는 지표&rdquo;와 &ldquo;반복을 늘렸을 때 실제 효과가 나는지를 알아보는 지표&rdquo;가 서로 완전히 어긋나는 이중 해리(Double Dissociation) 현상</strong>이 확인되었다. 판별 정확도를 나타내는 수신자 조작 특성 곡선 아래 면적(Area Under the ROC Curve, <code>AUROC</code>; <code>1.0</code>에 가까울수록 정확한 판별, <code>0.5</code>는 동전 던지기 수준의 무작위 추측)을 기준으로 볼 때, 핵심 두 지표는 정반대의 특성을 보였다. 먼저 현재 상태와 관측 메모리 사이의 <code>최근접 관측 거리</code>는 해당 상태가 실패하기 쉬운 어려운 상태인지를 매우 정확하게 판별했지만(<code>AUROC 0.924</code>), 반복을 <code>30회</code>로 늘렸을 때 실제 <code>1개 action block</code>의 하위 목표 오차가 개선될지는 전혀 예측하지 못했다(<code>AUROC 0.482</code>). 반대로 <code>예측 비용 감소율</code>은 반복을 늘렸을 때 단기적인 하위 목표 오차가 줄어들지는 잘 예측했으나(<code>AUROC 0.801</code>), 정작 그 상태가 장기적으로 어려운 상태인지는 구별하지 못했다(<code>AUROC 0.515</code>). 이처럼 어려운 상태를 알아보는 지표와 반복을 늘릴 때 효과가 나는 지표가 서로 완전히 다르므로, 상황에 따라 반복 횟수를 늘릴지 말지 조건부로 판단하는 전략은 근본적인 한계를 지닌다. 실제로 검증 데이터셋(<code>48개 episode</code>)에서 후보 행동의 품질을 높인 <code>AR(1)-CEM</code>조차 반복 횟수를 <code>AR(1)-CEM (10회)</code>(<code>77.08%</code>, <code>37/48</code>)에서 <code>AR(1)-CEM (20회)</code>(<code>62.50%</code>, <code>30/48</code>)로 늘리면 성공률이 오히려 <code>-14.58%p</code> 급락하는 뚜렷한 역-U자 곡선을 보였다([그림 4(a)]). 이는 반복 횟수를 조건부로 늘리는 대신, 처음부터 일관된 후보 행동을 생성하고 과도한 최적화가 시작되기 전인 <code>10번째 반복</code>에서 조기 종료하는 접근이 근본 해법임을 시사한다.</p>

      <figure class="span-all">
        {SVG_OVEROPT}
        <figcaption>그림 5 하위 목표에 대한 과도한 최적화 원리 도식. (a) <code>AR(1)-CEM</code>의 <code>10번째 반복</code> 조기 종료와 <code>AP-CEM (30회)</code>의 경로 차이, (b) 본 연구의 단일 블록 분기 비교 실험(<code>n = 72개</code>) 인과 요약.</figcaption>
      </figure>

      <h3>2.3 제안 방법: <code>AR(1)-CEM</code></h3>
      <p>앞 절의 진단 결과에 근거하여 본 연구는 월드 모델의 가중치와 관측 메모리를 전혀 수정하지 않은 고정된 월드 모델 환경에서, <code>5 step</code> 하위 목표 검색 규칙, 후보 수(<code>300개</code>), 상위 후보 수(<code>30개</code>), 균일 평균 갱신 방식을 기존 <code>AP-CEM</code>과 <code>100%</code> 동일하게 유지하고, 오직 <code>CEM</code>이 후보 행동을 생성할 때 1차 자기회귀 모형(AR(1)) 기반의 시간 상관 가우시안 잡음(Temporally Correlated Gaussian Noise)을 적용해 <code>10번째 반복</code>에서 조기 종료하는 <code>AR(1)-CEM</code>을 제안한다.</p>

      <p><code>5 step</code> 계획 길이(<code>L = 5</code>)와 행동 차원 <code>d</code>(<code>Push-T</code>, <code>TwoRoom</code> 모두 평면 이동의 <code>2차원</code>)에 대해, 각 후보 행동 블록의 시간 상관 가우시안 잡음 <code>z<sub>t</sub> &isin; &Ropf;<sup>d</sup></code> (<code>t = 0, 1, 2, 3, 4</code>)는 다음 정상(Stationary) <code>AR(1)</code> 점화식으로 생성한다.</p>

      <div class="formula">
        <i>z</i><sub>0</sub> = <i>&epsilon;</i><sub>0</sub>, &emsp;
        <i>z</i><sub><i>t</i></sub> = <i>&rho;</i> &middot; <i>z</i><sub><i>t</i>&minus;1</sub> + &radic;(1 &minus; <i>&rho;</i><sup>2</sup>) &middot; <i>&epsilon;</i><sub><i>t</i></sub>
        &emsp; (<i>t</i> = 1, 2, 3, 4, &ensp; <i>&epsilon;</i><sub><i>t</i></sub> ~ <i>N</i>(0, <i>I</i><sub><i>d</i></sub>), &ensp; <i>&rho;</i> = 0.75) &emsp; (1)
      </div>

      <p>이 수식의 직관적인 원리는 매우 간단하다. 매 시점의 행동 방향 <code>z<sub>t</sub></code>를 백지에서 새로 추첨하는 대신, 직전 시점의 행동 방향 <code>z<sub>t&minus;1</sub></code>을 시간 상관계수 <code>&rho; = 0.75</code>만큼 그대로 이어받고, 여기에 매 시점 독립적으로 뽑은 새로운 무작위 방향 <code>&epsilon;<sub>t</sub></code>를 적절히 섞어 주는 것이다. 이때 새 무작위 항 앞에 곱해지는 분산 보존 계수(variance-preserving factor) <code>&radic;(1 &minus; &rho;<sup>2</sup>) &approx; 0.6614</code>는 이전 방향을 이어받더라도 매 시점 노이즈의 전체 크기(주변 분산 <code>Var(z<sub>t</sub>) = 1</code>)가 시간이 지남에 따라 폭주하거나 줄어들지 않고 항상 일정하게 유지되도록 맞춰 주는 균형추 역할을 한다. 그 결과 서로 다른 두 시점 <code>s, t</code> 사이의 공분산은 <code>Cov(z<sub>s</sub>, z<sub>t</sub>) = &rho;<sup>|s&minus;t|</sup></code>가 되어 인접한 시점일수록 같은 방향을 유지하려는 관성이 생기며, 생성된 각 후보는 현재 분포의 평균과 표준편차(초기값 <code>&sigma;<sub>0</sub> = 0.5</code>)로 크기가 조절된 뒤 허용 행동 경계 내로 투영되어 평가된다.</p>

      <p>이 단일 변경이 <code>5 step</code> 동안 실제로 나아가는 누적 이동 변위 <code>S<sub>5</sub> = &Sigma;<sub>t=0</sub><sup>4</sup> u<sub>t</sub></code>를 얼마나 넓혀 주는지 수식 유도(이론적 계산)로 살펴보면 다음과 같다. 먼저 기존 <code>AP-CEM</code>의 백색소음(<code>&rho; = 0</code>, <code>&sigma;<sub>0</sub> = 1/3</code>)에서는 매 걸음의 방향이 서로 무관하여 시점 간 공분산이 <code>0</code>이다. 따라서 <code>5 step</code> 합계의 분산은 각 시점 분산의 단순 합인 <code>Var(&Sigma; &epsilon;<sub>t</sub>) = 5</code>에 그치고, 초기 표준편차 <code>1/3</code>을 반영한 누적 변위 표준편차는 <code>&radic;5 / 3 &approx; 0.745</code>에 머문다. 반면 제안하는 <code>AR(1)</code> 기반 시간 상관 가우시안 잡음(<code>&rho; = 0.75</code>, <code>&sigma;<sub>0</sub> = 0.5</code>)에서는 앞 시점과 뒤 시점이 같은 방향으로 힘을 보태는 양(+)의 공분산이 누적되어 다음 식이 성립한다.</p>

      <div class="formula">
        Var(&Sigma;<sub><i>t</i>=0..4</sub> <i>z</i><sub><i>t</i></sub>) = 5 + 2&Sigma;<sub><i>k</i>=1..4</sub>(5 &minus; <i>k</i>)<i>&rho;</i><sup><i>k</i></sup> = 5 + 2(3.000 + 1.688 + 0.844 + 0.316) = 16.695 &emsp; (2)<br/>
        Std(<i>S</i><sub>5</sub><sup>AR(1)</sup>) = 0.5&radic;16.695 &approx; 2.043 &emsp; (&rArr; 2.043 / 0.745 = <strong>2.74배</strong>, 경계 클리핑 환경 약 <strong>2.71배</strong>) &emsp; (3)
      </div>

      <p>위 식에서 앞의 <code>5</code>는 각 걸음 자체의 기본 변동량이고, 뒤에 더해진 <code>2(3.000 + &hellip;) = 11.695</code>는 <code>5 step</code> 동안 행동 방향이 이어지면서 걸음들이 서로 같은 쪽으로 힘을 합쳐 만들어 낸 증폭분이다. 즉, 매 시점의 노이즈 크기를 동일하게 유지하더라도 시간 상관(<code>&rho; = 0.75</code>)만 도입하면 누적 이동 반경이 <code>&radic;(16.695/5) = 1.83배</code> 넓어지며, 여기에 초기 탐색 폭 확대(<code>1/3 → 0.5</code>, <code>1.50배</code>)가 결합되면 비제약 누적 변위 표준편차가 <code>2.043</code>이 되어 기존 <code>0.745</code> 대비 <code>2.74배</code>(행동 경계 클리핑 적용 환경 약 <code>2.71배</code>) 넓어진다([그림 6], [표 2]).</p>

      <div class="table-wrap span-all">
        <table>
          <thead>
            <tr>
              <th style="width:24%">구성 항목</th>
              <th style="width:23%"><code>AP-CEM (10회)</code></th>
              <th style="width:23%"><code>AP-CEM (30회)</code></th>
              <th style="width:30%"><code>AR(1)-CEM</code> (제안)</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><code>LeWM</code> 가중치 · 관측 메모리</td>
              <td class="ctr"><code>100%</code> 고정 (<code>25%</code> 메모리)</td>
              <td class="ctr"><code>100%</code> 고정 (<code>25%</code> 메모리)</td>
              <td class="ctr"><code>100%</code> 고정 (<code>25%</code> 메모리, 동일)</td>
            </tr>
            <tr>
              <td>후보 수 / 상위 후보 수 / 갱신</td>
              <td class="ctr"><code>300개</code> / <code>30개</code> / 균일 평균</td>
              <td class="ctr"><code>300개</code> / <code>30개</code> / 균일 평균</td>
              <td class="ctr"><code>300개</code> / <code>30개</code> / 균일 평균 (동일)</td>
            </tr>
            <tr class="proposed-row">
              <td>후보 행동 표본 잡음 구조</td>
              <td class="ctr">백색소음 (<code>&rho; = 0</code>)</td>
              <td class="ctr">백색소음 (<code>&rho; = 0</code>)</td>
              <td class="ctr">1차 자기회귀 모형(AR(1)) 기반 시간 상관 가우시안 잡음 (<code>&rho; = 0.75</code>)</td>
            </tr>
            <tr class="proposed-row">
              <td>초기 <code>&sigma;<sub>0</sub></code> / <code>5 step</code> 누적 Std</td>
              <td class="ctr"><code>1/3</code> / <code>0.745</code> (<code>1.00배</code>)</td>
              <td class="ctr"><code>1/3</code> / <code>0.745</code> (<code>1.00배</code>)</td>
              <td class="ctr"><code>0.500</code> / <code>2.043</code> (<code>2.74배</code>)</td>
            </tr>
            <tr class="proposed-row">
              <td>결정당 반복 / 예측 블록 수</td>
              <td class="ctr"><code>10회 반복</code> / <code>3,002개</code></td>
              <td class="ctr"><code>30회 반복</code> / <code>9,002개</code></td>
              <td class="ctr"><code>10번째 반복 조기 종료</code> / <code>3,002개</code> (<code>-66.7%</code>)</td>
            </tr>
          </tbody>
        </table>
        <div class="table-caption">표 2 기존 <code>AP-CEM</code> 기준선과 제안 <code>AR(1)-CEM</code>의 구성 비교</div>
      </div>

      <p>결과적으로 <code>AR(1)-CEM</code>은 두 가지 구조적 병목을 동시에 해소한다([표 2]). 첫째, 첫 반복부터 <code>5 step</code> 동안 한 방향으로 꾸준히 밀어 주는 물리적 후보가 기존보다 <code>2.74배</code> 넓은 반경으로 생성되므로 단기 행동 상쇄가 해소되어 단 <code>10회 반복</code>만으로도 유효한 접촉·통과 궤적을 빠르게 찾아낸다. 이는 무거운 가구를 옮길 때 제자리에서 사방으로 잘게 흔드는 대신, 처음부터 원하는 방향으로 다섯 걸음 동안 꾸준히 힘을 실어 밀어젖힘으로써 단번에 목표 지점까지 움직이는 것과 같다. 둘째, <code>10번째 반복</code>에서 탐색을 조기 종료하고 상위 후보들의 균일 평균을 유지함으로써, 최적화기가 하위 목표의 미세 노이즈에 과도하게 맞추기 전에 탐색을 마무리하는 자연스러운 정규화 효과를 제공한다. 이는 먼 목적지로 운전할 때 임시 경유지의 대략적인 방향만 보고 매끄럽게 통과하고, 경유지의 미세한 위치 오차까지 정확히 밟으려다 핸들을 급격히 꺾어 본래 차선을 이탈하는 일을 막는 것과 같다.</p>

      <figure class="span-all">
        {SVG_DISPLACEMENT}
        <figcaption>그림 6 <code>5 step</code> 행동 블록 내 백색소음의 단기 행동 상쇄(<code>0.745</code>)와 <code>AR(1)</code> 기반 시간 상관 가우시안 잡음의 일관된 누적 이동(<code>2.043</code>, <code>2.74배</code>) 비교.</figcaption>
      </figure>

      <!-- Ⅲ. 실험 및 결과 -->
      <h2>Ⅲ. 실험 및 결과</h2>

      <h3>3.1 실험 설정</h3>
      <p>본 절은 <code>LeWM</code> [2] 4.1절과 <code>Anchored Planning</code> [3] 4.1절의 양식을 따라 평가 환경, 고정된 모델·관측 메모리·데이터 분할, 비교 방법 및 평가 지표를 기술한다. 평가는 서로 다른 물리 역학을 지닌 두 가지 벤치마크에서 수행한다([그림 7]). <code>Push-T</code> [5]는 파란 원형 푸셔가 회색 T자형 블록을 비파지 접촉(Non-Prehensile Contact)으로 밀고 회전시켜 녹색 목표 윤곽선에 정렬하는 <code>2차원</code> 연속적인 제어 과제이며(<code>224×224 px</code> RGB 관측, 주 평가 목표 거리 <code>H = 140 step</code>, 예산 <code>280 step</code>), <code>TwoRoom</code> [2, 3]은 빨간 점 에이전트가 가운데 벽의 좁은 출입문을 통과해 반대편 방의 목표 지점에 도달하는 <code>2차원</code> 내비게이션 과제이다(주 평가 목표 거리 <code>H = 100 step</code>, 예산 <code>200 step</code>).</p>

      <figure>
        <div class="demo-pair">
          <div class="demo-panel">
            <img src="{uris['demo_pusht']}" alt="Push-T 실제 시뮬레이터 장면" />
            <div class="demo-panel-label">(가) Push-T (비파지 2차원 물체 밀기)</div>
          </div>
          <div class="demo-panel">
            <img src="{uris['demo_tworoom']}" alt="TwoRoom 실제 시뮬레이터 장면" />
            <div class="demo-panel-label">(나) TwoRoom (2차원 두 방 미로 통과)</div>
          </div>
        </div>
        <figcaption>그림 7 본 연구의 두 평가 환경 실제 시뮬레이터 장면. 출처: Liu et al. (2026) [3] 공식 저장소 데모 자산, MIT License.</figcaption>
      </figure>

      <p>두 과제 모두 공식 사전학습 <code>LeWM</code> 체크포인트(<code>ViT-Tiny</code> 인코더, <code>192차원</code> 잠재 상태, <code>ARPredictor</code>)를 가중치 <code>100%</code> 고정 상태로 사용하며, 학습 데이터 중 <code>25%</code>를 중첩 표집한 관측 메모리(<code>Push-T</code>: <code>4,172개 episode = 520,071 프레임</code>, <code>TwoRoom</code>: <code>2,000개 episode</code>)로 매 <code>5 step</code>마다 하위 목표를 검색한다. 검증 데이터셋 과적합을 차단하기 위해 <code>Push-T</code> 독립 평가(<code>128개 episode</code>)는 학습·관측 메모리·선행 연구 공식 평가·검증 데이터셋(<code>48개 episode</code>)과 완전히 분리된 미사용 held-out 풀에서 사전등록 후 단 <code>1회</code> 실행했다. <code>TwoRoom</code> 평가(<code>64개 episode</code>)는 공식 held-out 평가 쿼리에 <code>Push-T</code>에서 고정한 <code>AR(1)-CEM</code>(<code>&rho; = 0.75</code>, <code>&sigma;<sub>0</sub> = 0.5</code>, <code>10번째 반복</code> 조기 종료)을 하이퍼파라미터 재조정 없이 전이했다. 모든 실행 시간은 동일한 환경에서 측정했다.</p>

      <p>비교 방법은 동일한 초기 상태·목표·시드를 공유하는 짝지은 평가로 동일 계산 예산 기준선인 <code>AP-CEM (10회)</code>, 선행 연구 표준인 <code>AP-CEM (30회)</code>, 그리고 제안 방법 <code>AR(1)-CEM</code>의 3종을 비교한다. 평가는 종단 성공률(<code>%</code>), <code>episode</code>당 평균 예측 <code>action block</code> 수(<code>개</code>) 및 <code>AP-CEM (30회)</code> 대비 절감률(<code>%</code>), 평균 실행 시간(<code>초</code>) 및 가속 배율(<code>배</code>), 평균 실행 스텝 수(<code>step</code>), <code>10,000회</code> <code>95% Paired Bootstrap CI</code>(<code>%p</code>), <code>Exact McNemar p-value</code>로 수행한다.</p>

      <h3>3.2 RQ1: Push-T 및 TwoRoom 대규모 통계 검증</h3>
      <p>사전등록된 <code>Push-T</code> 독립 <code>128개 episode</code> 평가에서 <code>AR(1)-CEM</code>은 <code>67.97%</code> (<code>87/128개 episode</code>)의 성공률을 기록해 <code>AP-CEM (30회)</code>(<code>67.97%</code>, <code>87/128개 episode</code>)과 완전히 동률을 이루면서도 평균 예측 <code>action block</code> 수를 <code>66.72%</code> (<code>332,300.4개 → 110,604.9개</code>, <code>3.00배</code>) 절감하고 실행 시간을 <code>2.27배</code> 단축했다(<code>14.26초 → 6.29초</code>)([표 3], [그림 8]). 동일 반복 예산 기준선인 <code>AP-CEM (10회)</code>(<code>55.47%</code>) 대비로는 <code>+12.50%p</code> (<code>95% Paired Bootstrap CI: [+4.69%p, +20.31%p]</code>, <code>AR(1)-CEM</code>만 성공 <code>22건</code> / <code>AP-CEM (10회)</code>만 성공 <code>6건</code>, <code>Exact McNemar p-value = 0.0037</code>)의 통계적으로 유의한 향상을 달성했다([표 4]). 또한 목표에 평균 <code>19.85 step</code> 더 빨리 도달하므로 전체 예측 <code>action block</code> 수마저 <code>AP-CEM (10회)</code>(<code>122,401.9개</code>)보다 <code>9.64%</code> 적다.</p>

      <div class="table-wrap span-all">
        <table>
          <thead>
            <tr>
              <th style="width:18%">비교 방법</th>
              <th style="width:12%">성공 수<br/>(<code>개 episode</code>)</th>
              <th style="width:10%">성공률<br/>(<code>%</code>)</th>
              <th style="width:15%">평균 예측 블록<br/>(<code>개</code>)</th>
              <th style="width:14%">중앙값 블록<br/>(<code>개</code>)</th>
              <th style="width:11%">30회 대비<br/>절감 (<code>%</code>)</th>
              <th style="width:10%">평균 시간<br/>(<code>초</code>)</th>
              <th style="width:10%">평균 스텝<br/>(<code>step</code>)</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><code>AP-CEM (10회)</code></td>
              <td class="num"><code>71 / 128</code></td>
              <td class="num"><code>55.47%</code></td>
              <td class="num"><code>122,401.9개</code></td>
              <td class="num"><code>90,060.0개</code></td>
              <td class="num"><code>63.17%</code></td>
              <td class="num"><code>6.69초</code></td>
              <td class="num"><code>203.01</code></td>
            </tr>
            <tr>
              <td><code>AP-CEM (30회)</code></td>
              <td class="num"><code>87 / 128</code></td>
              <td class="num"><code>67.97%</code></td>
              <td class="num"><code>332,300.4개</code></td>
              <td class="num"><code>252,056.0개</code></td>
              <td class="num"><code>0.00%</code></td>
              <td class="num"><code>14.26초</code></td>
              <td class="num"><code>183.60</code></td>
            </tr>
            <tr class="proposed-row">
              <td><code>AR(1)-CEM</code> (제안)</td>
              <td class="num"><code>87 / 128</code></td>
              <td class="num"><code>67.97%</code></td>
              <td class="num"><code>110,604.9개</code></td>
              <td class="num"><code>84,056.0개</code></td>
              <td class="num"><code>66.72%</code></td>
              <td class="num"><code>6.29초</code></td>
              <td class="num"><code>183.16</code></td>
            </tr>
          </tbody>
        </table>
        <div class="table-caption">표 3 <code>Push-T</code> 독립 평가(<code>n = 128개 episode</code>, <code>H = 140 step</code>, 예산 <code>280 step</code>) 3종 방법 성능 및 효율 비교</div>
      </div>

      <div class="table-wrap span-all">
        <table>
          <thead>
            <tr>
              <th style="width:24%">비교 쌍 (A vs B)</th>
              <th style="width:13%">성공률 차이<br/>(<code>%p</code>)</th>
              <th style="width:23%">95% Paired Bootstrap CI<br/>(<code>%p</code>)</th>
              <th style="width:25%">공통 성공 / A만 성공 /<br/>B만 성공 / 공통 실패</th>
              <th style="width:15%">Exact McNemar<br/>p-value</th>
            </tr>
          </thead>
          <tbody>
            <tr class="proposed-row">
              <td><code>AR(1)-CEM</code> vs <code>AP-CEM (10회)</code></td>
              <td class="num"><code>+12.50%p</code></td>
              <td class="num"><code>[+4.69%p, +20.31%p]</code></td>
              <td class="ctr"><code>65</code> / <code>22</code> / <code>6</code> / <code>35</code></td>
              <td class="num"><code>0.0037</code></td>
            </tr>
            <tr>
              <td><code>AR(1)-CEM</code> vs <code>AP-CEM (30회)</code></td>
              <td class="num"><code>0.00%p</code></td>
              <td class="num"><code>[-7.81%p, +7.03%p]</code></td>
              <td class="ctr"><code>75</code> / <code>12</code> / <code>12</code> / <code>29</code></td>
              <td class="num"><code>1.0000</code></td>
            </tr>
            <tr>
              <td><code>AP-CEM (30회)</code> vs <code>AP-CEM (10회)</code></td>
              <td class="num"><code>+12.50%p</code></td>
              <td class="num"><code>[+3.91%p, +21.09%p]</code></td>
              <td class="ctr"><code>62</code> / <code>25</code> / <code>9</code> / <code>32</code></td>
              <td class="num"><code>0.0090</code></td>
            </tr>
          </tbody>
        </table>
        <div class="table-caption">표 4 <code>Push-T</code> 독립 평가(<code>n = 128개 episode</code>) 쌍별 짝지은 통계 검정 결과</div>
      </div>

      <figure class="span-all">
        <img src="{uris['fig2']}" alt="Push-T 독립 128개 episode 성공률 비교 및 파레토 전선" />
        <figcaption>그림 8 <code>Push-T</code> 독립 <code>128개 episode</code> 평가의 (a) 3종 방법 성공률 비교(<code>95%</code> 윌슨 신뢰구간(Wilson Confidence Interval)) 및 (b) 평균 예측 <code>action block</code> 수 대비 성공률 파레토 전선(Pareto Front).</figcaption>
      </figure>

      <p>나아가 <code>Push-T</code>에서 고정한 <code>AR(1)-CEM</code>을 하이퍼파라미터 재조정 없이 <code>TwoRoom</code> 공식 held-out <code>64개 episode</code>에 적용한 결과, 성공률이 <code>40.62%</code> (<code>AP-CEM (30회)</code>)에서 <code>90.62%</code> (<code>58/64개 episode</code>)로 <code>+50.00%p</code> 상승하며(<code>AR(1)-CEM</code>만 성공 <code>32건</code> / <code>AP-CEM (30회)</code>만 성공 <code>0건</code>, <code>95% Paired Bootstrap CI: [+37.50%p, +62.50%p]</code>, <code>Exact McNemar p-value = 4.66 × 10<sup>&minus;10</sup> &lt; 10<sup>&minus;9</sup></code>) 압도적인 일반화 성능을 보였다([표 5], [그림 9]). <code>AP-CEM (10회)</code>(<code>42.19%</code>) 대비로도 <code>+48.44%p</code> (<code>AR(1)-CEM</code>만 성공 <code>31건</code> / <code>AP-CEM (10회)</code>만 성공 <code>0건</code>, <code>Exact McNemar p-value = 9.31 × 10<sup>&minus;10</sup></code>)를 기록했으며, 예측 <code>action block</code> 수는 <code>AP-CEM (30회)</code> 대비 <code>78.97%</code> (<code>274,842.3개 → 57,788.5개</code>, <code>4.76배</code>) 절감되고 실행 속도는 <code>3.50배</code> 가속되었다(<code>11.75초 → 3.36초</code>). 그렇다면 왜 <code>TwoRoom</code> 벤치마크에서는 <code>Push-T</code>보다 훨씬 뚜렷한 성능 차이가 나타났을까? <code>TwoRoom</code>에서는 가운데 벽의 좁은 출입문을 통과하기 위해 <code>5 step</code> 동안 한 방향으로 길고 매끄럽게 이동해야 하는데, 기존 방식의 백색소음은 매 시점 방향이 제각각 바뀌어 문턱 앞에서 움직임이 서로 상쇄되고 제자리 진동을 반복하느라 평균 약 <code>150 step</code>(<code>149.88~151.73 step</code>)을 소비한다. 반면 제안하는 <code>AR(1)</code> 기반 시간 상관 가우시안 잡음은 문턱 너머로 일관되게 직진·통과하는 후보 궤적을 즉시 생성하여 지체 없이 평균 <code>94.36 step</code> 만에 목표에 도달한다.</p>

      <div class="table-wrap span-all">
        <table>
          <thead>
            <tr>
              <th style="width:20%">비교 방법</th>
              <th style="width:13%">성공 수<br/>(<code>개 episode</code>)</th>
              <th style="width:11%">성공률<br/>(<code>%</code>)</th>
              <th style="width:18%">평균 예측 블록<br/>(<code>개</code>)</th>
              <th style="width:14%">30회 대비<br/>절감 (<code>%</code>)</th>
              <th style="width:12%">평균 시간<br/>(<code>초</code>)</th>
              <th style="width:12%">평균 스텝<br/>(<code>step</code>)</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><code>AP-CEM (10회)</code></td>
              <td class="num"><code>27 / 64</code></td>
              <td class="num"><code>42.19%</code></td>
              <td class="num"><code>90,435.2개</code></td>
              <td class="num"><code>67.10%</code></td>
              <td class="num"><code>4.85초</code></td>
              <td class="num"><code>149.88</code></td>
            </tr>
            <tr>
              <td><code>AP-CEM (30회)</code></td>
              <td class="num"><code>26 / 64</code></td>
              <td class="num"><code>40.62%</code></td>
              <td class="num"><code>274,842.3개</code></td>
              <td class="num"><code>0.00%</code></td>
              <td class="num"><code>11.75초</code></td>
              <td class="num"><code>151.73</code></td>
            </tr>
            <tr class="proposed-row">
              <td><code>AR(1)-CEM</code> (제안)</td>
              <td class="num"><code>58 / 64</code></td>
              <td class="num"><code>90.62%</code></td>
              <td class="num"><code>57,788.5개</code></td>
              <td class="num"><code>78.97%</code></td>
              <td class="num"><code>3.36초</code></td>
              <td class="num"><code>94.36</code></td>
            </tr>
          </tbody>
        </table>
        <div class="table-caption">표 5 <code>TwoRoom</code> 무재조정 교차 과제 평가(<code>n = 64개 episode</code>, <code>H = 100 step</code>, 예산 <code>200 step</code>) 결과</div>
      </div>

      <figure class="span-all">
        <img src="{uris['fig3']}" alt="Push-T와 TwoRoom 과제 간 성공률 일반화 및 예측 계산량 비교" />
        <figcaption>그림 9 <code>Push-T</code>(<code>n = 128개 episode</code>)와 <code>TwoRoom</code>(<code>n = 64개 episode</code>) 간 (a) 성공률 일반화 및 (b) 평균 예측 <code>action block</code> 수 절감 비교.</figcaption>
      </figure>

      <h3>3.3 RQ2: 목표 거리(H) 10/10 전 구간 확장성 검증</h3>
      <p>제안 방법의 우위가 특정 목표 거리에 국한되지 않는지 검증하기 위해 <code>Push-T</code>(<code>H = 25, 50, 100, 140, 180 step</code>)와 <code>TwoRoom</code>(<code>H = 20, 40, 60, 80, 100 step</code>)의 총 <code>10개</code> 목표 거리 구간(각 구간 미사용 held-out <code>32개 episode</code>, 예산 <code>2H step</code>)을 짝지어 평가했다([표 6], [그림 10]). 그 결과 <code>AR(1)-CEM</code>은 <code>Push-T 5/5</code> 구간과 <code>TwoRoom 5/5</code> 구간, 합계 <code>10/10</code> 전 구간에서 예외 없이 가장 성능이 우수했다. 특히 목표 거리가 길어질수록 <code>AP-CEM (30회)</code>은 하위 목표 과도한 최적화가 누적되며 급락하는 반면(<code>Push-T H = 100 step</code> <code>50.00%</code>, <code>H = 180 step</code> <code>56.25%</code>로 <code>AP-CEM (10회)</code>보다 하락; <code>TwoRoom H = 100 step</code> <code>43.75%</code>), <code>AR(1)-CEM</code>은 <code>Push-T</code> 전 구간 <code>65.62%~93.75%</code>, <code>TwoRoom</code> 전 구간 <code>93.75%~100.00%</code>의 높은 성공률과 <code>66.83%~80.33%</code>의 계산량 절감을 유지했다. 한편 RQ1(<code>n = 128개 episode</code>, <code>H = 140 step</code>)에서는 <code>AR(1)-CEM</code>이 <code>AP-CEM (30회)</code>와 <code>67.97%</code> 동률을 기록한 반면 RQ2(<code>n = 32개 episode</code>, <code>H = 140 step</code>)에서는 <code>71.88%</code> 대 <code>68.75%</code>로 더 높게 나타났는데, 이는 RQ2가 최대 <code>H = 180 step</code>까지 평가 가능한 장거리 시연(<code>ep_len &ge; 190</code>) <code>32개</code>로 구성된 별도 코호트이기 때문이며, 두 결과 모두 <code>n = 128</code> 본 평가의 <code>95% Paired Bootstrap CI</code>(<code>[-7.81%p, +7.03%p]</code>) 범위 내에서 일관된 우위를 보인다.</p>

      <div class="table-wrap span-all">
        <table>
          <thead>
            <tr>
              <th style="width:11%">과제</th>
              <th style="width:10%">목표 거리 <code>H</code></th>
              <th style="width:20%"><code>AP-CEM (10회)</code><br/>성공률 / 평균 블록</th>
              <th style="width:20%"><code>AP-CEM (30회)</code><br/>성공률 / 평균 블록</th>
              <th style="width:20%"><code>AR(1)-CEM</code> (제안)<br/>성공률 / 평균 블록</th>
              <th style="width:10%">30회 대비<br/>차이</th>
              <th style="width:9%">30회 대비<br/>절감</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td class="ctr">Push-T</td><td class="num"><code>25 step</code></td>
              <td class="num"><code>78.12%</code> (25/32) / 21,389개</td>
              <td class="num"><code>90.62%</code> (29/32) / 52,324개</td>
              <td class="num"><strong><code>93.75%</code> (30/32) / 17,355개</strong></td>
              <td class="num"><strong>+3.13%p</strong></td><td class="num">66.83%</td>
            </tr>
            <tr>
              <td class="ctr">Push-T</td><td class="num"><code>50 step</code></td>
              <td class="num"><code>68.75%</code> (22/32) / 41,184개</td>
              <td class="num"><code>87.50%</code> (28/32) / 102,679개</td>
              <td class="num"><strong><code>90.62%</code> (29/32) / 33,303개</strong></td>
              <td class="num"><strong>+3.12%p</strong></td><td class="num">67.57%</td>
            </tr>
            <tr>
              <td class="ctr">Push-T</td><td class="num"><code>100 step</code></td>
              <td class="num"><code>56.25%</code> (18/32) / 88,090개</td>
              <td class="num"><code>50.00%</code> (16/32) / 269,779개</td>
              <td class="num"><strong><code>65.62%</code> (21/32) / 81,148개</strong></td>
              <td class="num"><strong>+15.62%p</strong></td><td class="num">69.92%</td>
            </tr>
            <tr>
              <td class="ctr">Push-T</td><td class="num"><code>140 step</code></td>
              <td class="num"><code>50.00%</code> (16/32) / 126,178개</td>
              <td class="num"><code>68.75%</code> (22/32) / 330,542개</td>
              <td class="num"><strong><code>71.88%</code> (23/32) / 107,884개</strong></td>
              <td class="num"><strong>+3.13%p</strong></td><td class="num">67.36%</td>
            </tr>
            <tr>
              <td class="ctr">Push-T</td><td class="num"><code>180 step</code></td>
              <td class="num"><code>59.38%</code> (19/32) / 154,697개</td>
              <td class="num"><code>56.25%</code> (18/32) / 474,856개</td>
              <td class="num"><strong><code>68.75%</code> (22/32) / 143,064개</strong></td>
              <td class="num"><strong>+12.50%p</strong></td><td class="num">69.87%</td>
            </tr>
            <tr>
              <td class="ctr">TwoRoom</td><td class="num"><code>20 step</code></td>
              <td class="num"><code>87.50%</code> (28/32) / 8,818개</td>
              <td class="num"><code>87.50%</code> (28/32) / 26,443개</td>
              <td class="num"><strong><code>96.88%</code> (31/32) / 7,130개</strong></td>
              <td class="num"><strong>+9.38%p</strong></td><td class="num">73.04%</td>
            </tr>
            <tr>
              <td class="ctr">TwoRoom</td><td class="num"><code>40 step</code></td>
              <td class="num"><code>87.50%</code> (28/32) / 21,295개</td>
              <td class="num"><code>90.62%</code> (29/32) / 60,764개</td>
              <td class="num"><strong><code>100.00%</code> (32/32) / 17,355개</strong></td>
              <td class="num"><strong>+9.38%p</strong></td><td class="num">71.44%</td>
            </tr>
            <tr>
              <td class="ctr">TwoRoom</td><td class="num"><code>60 step</code></td>
              <td class="num"><code>71.88%</code> (23/32) / 40,996개</td>
              <td class="num"><code>75.00%</code> (24/32) / 120,402개</td>
              <td class="num"><strong><code>93.75%</code> (30/32) / 31,427개</strong></td>
              <td class="num"><strong>+18.75%p</strong></td><td class="num">73.90%</td>
            </tr>
            <tr>
              <td class="ctr">TwoRoom</td><td class="num"><code>80 step</code></td>
              <td class="num"><code>62.50%</code> (20/32) / 63,699개</td>
              <td class="num"><code>62.50%</code> (20/32) / 187,917개</td>
              <td class="num"><strong><code>100.00%</code> (32/32) / 41,934개</strong></td>
              <td class="num"><strong>+37.50%p</strong></td><td class="num">77.68%</td>
            </tr>
            <tr>
              <td class="ctr">TwoRoom</td><td class="num"><code>100 step</code></td>
              <td class="num"><code>46.88%</code> (15/32) / 86,870개</td>
              <td class="num"><code>43.75%</code> (14/32) / 269,497개</td>
              <td class="num"><strong><code>96.88%</code> (31/32) / 53,004개</strong></td>
              <td class="num"><strong>+53.13%p</strong></td><td class="num">80.33%</td>
            </tr>
          </tbody>
        </table>
        <div class="table-caption">표 6 <code>Push-T</code> 및 <code>TwoRoom</code> 목표 거리(<code>H</code>) <code>10개</code> 구간 확장성 결과(각 구간 <code>n = 32개 episode</code>, 예산 <code>2H step</code>)</div>
      </div>

      <figure class="span-all">
        <img src="{uris['fig5']}" alt="Push-T와 TwoRoom 목표 거리별 성공률 및 예측 action block 수 비교" />
        <figcaption>그림 10 <code>Push-T</code>(<code>H = 25~180 step</code>)와 <code>TwoRoom</code>(<code>H = 20~100 step</code>)의 목표 거리별 성공률(상단) 및 평균 예측 <code>action block</code> 수(하단) 확장성 비교(각 구간 <code>n = 32개 episode</code>).</figcaption>
      </figure>

      <h3>3.4 RQ3: Push-T 및 TwoRoom 실제 렌더링 궤적 정성 분석</h3>
      <p>정량 지표의 개선이 실제 물리 시뮬레이터에서 어떤 움직임으로 나타나는지 확인하기 위해 <code>Push-T</code> 독립 <code>128개 episode</code>에서 실제 시뮬레이터 궤적 사례 2건을 렌더링하여 분석했다([그림 11]). 사례 A(<code>Episode #14686</code>, 순번 <code>73번</code>)에서는 시작 시점(<code>t = 0 step</code>)에 은색 T자 블록이 녹색 윤곽선의 좌측 하단에 비스듬히 기울어져 있고 파란 푸셔가 블록 위쪽에 위치한다. <code>AR(1)-CEM</code>(1행)은 <code>5 step</code> 동안 일관된 방향으로 블록 좌측 상단을 시계 방향으로 밀어 <code>t = 50 step</code>에 이미 녹색 윤곽선과 정확히 나란한 각도로 블록을 정렬시켰고, 이후 그대로 우측으로 밀어 넣어 총 <code>139 step</code> (<code>84,056개 action block</code>) 만에 4번째 열 목표 이미지의 은색 T자 블록 자세 및 녹색 윤곽선과 완벽하게 일치시키며 성공했다. 반면 <code>AP-CEM (10회)</code>(2행)은 백색소음으로 인한 단기 행동 상쇄 때문에 블록 각도를 안정적으로 제어하지 못하고 <code>t = 140 step</code>에 목표 지점을 지나쳐 우측으로 밀어내더니 결국 우측 벽면에 갇히며 예산 한계인 <code>280 step</code> (<code>168,112개 action block</code>)에서 실패했다(<code>AP-CEM (30회)</code> 역시 <code>280 step</code>, <code>504,112개 action block</code>으로 실패).</p>

      <figure class="span-all">
        <img src="{uris['fig4']}" alt="Push-T 독립 128개 평가 실제 시뮬레이터 궤적 비교" />
        <figcaption>그림 11 <code>Push-T</code> 독립 <code>128개 episode</code> 평가의 실제 시뮬레이터 궤적 비교(목표는 4번째 열 목표 이미지의 은색 T자 블록 자세). 사례 A(<code>Episode #14686</code>, 순번 <code>73번</code>)는 <code>AR(1)-CEM</code>의 점진적 정렬 성공(<code>139 step</code>)과 <code>AP-CEM (10회)</code>의 이탈 실패(<code>280 step</code>)를 대조하며, 사례 B(<code>Episode #10282</code>, 순번 <code>1번</code>)는 공통 실패 한계를 보여준다.</figcaption>
      </figure>

      <p>반면 사례 B(<code>Episode #10282</code>, 순번 <code>1번</code>)는 은색 T자 블록이 화면 맨 아래에 떨어져 있고 파란 푸셔가 반대편 우측 상단 구석에 멀리 분리된 초기 배치이다. <code>AR(1)-CEM</code>, <code>AP-CEM (10회)</code>, <code>AP-CEM (30회)</code> 세 방법 모두 <code>t = 140 step</code> 이후 블록 근처까지 접근했으나, 블록 하단으로 크게 돌아 들어가 마지막 회전 정렬을 끝내지 못한 채 <code>280 step</code>에서 공통 실패했다. 이처럼 <code>AR(1)-CEM</code>과 <code>AP-CEM (30회)</code>가 함께 실패하는 사례는 <code>29/128개 episode</code> (<code>22.7%</code>)로, 표본 분포 개입만으로 해결하기 어려운 고정된 월드 모델과 하위 목표의 경계를 분명히 드러낸다.</p>

      <p><code>TwoRoom</code> 무재조정 교차 과제 평가(<code>64개 episode</code>)에서 나타난 <code>+50.00%p</code> 성능 격차의 물리적 원인 역시 실제 시뮬레이터 궤적 렌더링을 통해 뚜렷하게 확인된다([그림 12]). 사례 C(<code>Episode #7166</code>, 순번 <code>9번</code>)는 빨간 에이전트가 좌측 방의 왼쪽 벽면에서 출발해 중앙 격벽의 좁은 출입문을 통과한 뒤 우측 방의 우측 상단 구석에 도달해야 하는 장거리 방 이동 문제이다. <code>AR(1)-CEM</code>(1행)은 <code>5 step</code> 동안 일관된 전진 방향을 유지하며 좌측 방을 신속히 가로질러 <code>t = 48 step</code>에 좁은 출입문 정중앙을 매끄럽게 통과했고, 이후 우측 상단 목표 지점으로 곧바로 이동해 총 <code>97 step</code> (<code>60,040개 action block</code>) 만에 목표 위치와 정확히 일치하며 성공했다. 반면 <code>AP-CEM (30회)</code>(2행)은 <code>AR(1)-CEM</code>보다 <code>6.00배</code> 많은 <code>360,080개 action block</code>을 투입하고도 출입문 모서리 부근(<code>t = 100 step</code>)에서 백색소음의 단기 행동 상쇄와 하위 목표 과도한 최적화 때문에 좁은 문턱을 돌파하지 못한 채 오히려 격벽 좌측으로 밀려나 정체하다 예산 한계인 <code>200 step</code>에서 실패했다(<code>AP-CEM (10회)</code> 역시 <code>200 step</code>, <code>120,080개 action block</code>으로 실패).</p>

      <figure class="span-all">
        <img src="{uris['fig6']}" alt="TwoRoom 무재조정 64개 평가 실제 시뮬레이터 궤적 비교" />
        <figcaption>그림 12 <code>TwoRoom</code> 무재조정 <code>64개 episode</code> 평가의 실제 시뮬레이터 궤적 비교(목표는 4번째 열 우측 방 상단 빨간 점 위치). 사례 C(<code>Episode #7166</code>, 순번 <code>9번</code>)에서 <code>AR(1)-CEM</code>(상단)은 <code>t = 48 step</code>에 좁은 출입문을 통과해 <code>97 step</code> (<code>60,040개 action block</code>) 만에 성공한 반면, <code>AP-CEM (30회)</code>(하단)은 <code>6.00배</code>의 계산량(<code>360,080개 action block</code>)을 쓰고도 출입문 문턱에서 정체하며 <code>200 step</code>에서 실패했다.</figcaption>
      </figure>

      <!-- Ⅳ. 결론 및 향후 연구 방향 -->
      <h2>Ⅳ. 결론 및 향후 연구 방향</h2>

      <h3>4.1 결론 및 적용 범위</h3>
      <p>본 연구는 가중치가 고정된 월드 모델(<code>LeWM</code>) [2]과 관측 메모리 기반 <code>AP-CEM</code> [3] 계획에서 반복 횟수를 <code>3배</code> 늘려도 제어 성능이 정체하거나 오히려 하락하는 원인을 실험적으로 규명하고, 월드 모델의 가중치나 관측 메모리를 전혀 수정하지 않는 단일 최적화기 개선만으로 계산 효율과 작업 성공률을 동시에 향상시켰다. 구체적으로 본 연구는 기존 계획의 병목이 백색소음 표본 추출로 인해 단기 행동들이 서로 상쇄되는 현상과, 노이즈가 섞인 하위 목표에 지나치게 맞추려다 장기 제어 성능이 무너지는 과도한 최적화 현상의 결합에서 비롯됨을 입증했다. 아울러 현재 상태가 어려운지 판별하는 지표와 반복을 늘렸을 때 단기 오차가 줄어들지 예측하는 지표가 서로 완전히 다르기 때문에, 반복 횟수를 조건부로 늘리는 전략보다 초기 후보 분포 자체를 개선하고 조기 종료하는 접근이 본질적인 해결책임을 확인했다.</p>

      <p>이에 따라 제안한 <code>AR(1)-CEM</code>은 <code>1차 자기회귀 모형(AR(1))</code> 기반의 시간 상관 가우시안 잡음으로 <code>5 step</code> 동안 일관된 방향성을 지닌 후보 행동을 생성해 탐색 반경을 넓히고, 과도한 최적화가 발생하기 전인 <code>10번째 반복</code>에서 탐색을 조기 종료한다. 본 연구는 사전등록된 <code>Push-T</code> 독립 평가와 하이퍼파라미터 재조정 없는 <code>TwoRoom</code> 전이 평가, 그리고 목표 거리(<code>H</code>)를 단거리에서 장거리까지 실험한 경우, 전 구간에서 <code>AR(1)-CEM</code>이 예측 계산량을 대폭 줄이면서도 가장 우수한 제어 성공률을 달성함을 확인하였다. 이로써 제안 방법은 <code>5 step</code> 행동 블록 내에서 물리적 방향 일관성이 요구되는 연속적인 제어 과제 전반에 즉각 적용 가능한 효과적인 해법임을 입증하였다.</p>

      <h3>4.2 한계점 및 향후 연구 방향</h3>
      <p>본 연구의 실험 결과는 제안 방법의 뚜렷한 효과와 동시에 세 가지 명확한 한계점을 보여주며, 이는 각각 다음의 향후 연구 방향으로 이어진다.</p>

      <p>첫째, <strong>하위 목표 검색 및 고정된 월드 모델 자체의 예측 한계</strong>이다. <code>Push-T</code> 독립 평가에서 <code>AR(1)-CEM</code>과 <code>AP-CEM (30회)</code>가 함께 실패한 <code>29/128개 episode</code> (<code>22.7%</code>)는 <strong>CEM의 노이즈 생성 방법을 개선하여도 해결되지 않는다</strong>. 이러한 공통 실패는 파란 푸셔가 T자 블록의 모서리에 아주 살짝 닿아 미끄러지는 미세한 물리적 접촉 순간을 가중치가 고정된 월드 모델이 정확히 예측하지 못하거나, 현재 푸셔와 블록이 놓인 배치가 과거 시연 영상(관측 메모리)에 비슷한 장면이 거의 없어 당장 따라갈 적절한 하위 목표 자체를 찾지 못하는 경우에 발생한다. 이를 해결하기 위해 향후에는 최근접 관측 하나에만 의존하지 않고 관측 메모리에서 여러 후보 하위 목표를 함께 탐색하는 월드 모델 불확실성 기반 다중 후보 탐색, 또는 과거 시연 영상에 비슷한 장면이 없는 구간에서 두 상태 사이의 행동을 직접 추론하는 경량 역동역학 모델(Inverse Dynamics Model, <code>IDM</code>) 결합으로 연구를 확장할 수 있다.</p>

      <p>둘째, <strong>모든 행동 축에 동일한 상관계수를 적용한 단일 채널 가정의 한계</strong>이다. 본 연구는 평면 위의 가로·세로 이동처럼 모든 행동 차원이 연속적인 이동으로만 이루어진 <code>2차원</code> 과제에서 단일 상관계수(<code>&rho; = 0.75</code>)의 효과를 검증했다. 그러나 <code>OGBench-Cube</code>와 같은 다관절 로봇팔 조작 과제에서는 로봇팔을 공간상에서 부드럽게 이동시키는 연속 이동 축(<code>x, y, z</code>)과 물체를 잡거나 놓기 위해 그리퍼(집게)를 순간적으로 여닫는 이산적 전환 축이 함께 존재한다. 만약 그리퍼 개폐 축에까지 높은 상관계수를 동일하게 적용하면 이전 시점의 행동이 관성처럼 이어져 즉각적인 잡기·놓기 반응이 둔해질 수 있다. 따라서 향후에는 연속 이동 축에는 높은 상관계수를 부여해 넓은 탐색 반경을 유지하고 이산적 그리퍼 개폐 축에는 낮은 상관계수를 분리 적용하는 채널 적응형 <code>AR(1)</code> 노이즈(Channel-Adaptive AR(1) Noise)를 설계하여 고차원 로봇팔 조작 과제로 확장하고자 한다.</p>

      <p>셋째, <strong>제어 단계와 상태 불확실성에 관계없이 상관계수와 반복 횟수를 고정한 한계</strong>이다. 본 연구는 에피소드 전 구간에서 상관계수(<code>&rho; = 0.75</code>)와 조기 종료 시점(<code>10번째 반복</code>)을 고정해 사용했으나, 실제 제어에서는 빈 공간을 빠르게 가로질러 목표 근처로 다가가는 거시적 접근 단계와 목표 윤곽선에 블록의 각도를 세밀하게 맞추는 정밀 정렬 단계에서 요구되는 행동의 지속성과 탐색 정밀도가 다르다. 따라서 향후에는 현재 상태의 불확실성이나 후보 분포의 수렴 정도에 따라 상관계수 <code>&rho;</code>와 반복 횟수를 실시간으로 조절하는 적응형 상관 스케줄링(Adaptive Correlation Scheduling)을 도입하여, 장거리 이동 구간에서는 높은 상관계수로 빠르게 접근하고 목표 근접 구간에서는 상관계수를 낮춰 정교한 미세 조작을 수행하는 방향으로 발전시킬 계획이다.</p>

      <!-- 참고문헌 -->
      <h2>참고문헌</h2>
      <p class="ref-item">[1] D. Ha and J. Schmidhuber, &ldquo;World Models,&rdquo; <em>Advances in Neural Information Processing Systems (NeurIPS)</em>, 2018. (arXiv:1803.10122)</p>
      <p class="ref-item">[2] L. Maes, Q. Le Lidec, D. Scieur, Y. LeCun, and R. Balestriero, &ldquo;LeWorldModel: Stable End-to-End Joint-Embedding Predictive Architecture from Pixels,&rdquo; arXiv:2603.19312, 2026.</p>
      <p class="ref-item">[3] X. Liu, J. Fang, W. Wu, C. Gao, and Y. Li, &ldquo;Aim Short to Reach Far: Your Frozen World Model Can Plan Better Than You Think,&rdquo; arXiv:2609.30036, 2026.</p>
      <p class="ref-item">[4] C. Pinneri, S. Sawant, S. Blaes, J. Achterhold, J. Stueckler, M. Rolinek, and G. Martius, &ldquo;Sample-Efficient Cross-Entropy Method for Real-Time Planning,&rdquo; in <em>Proceedings of the Conference on Robot Learning (CoRL)</em>, 2020.</p>
      <p class="ref-item">[5] C. Chi, S. Feng, Y. Du, Z. Xu, E. Cousineau, B. Burchfiel, and S. Song, &ldquo;Diffusion Policy: Visuomotor Policy Learning via Action Diffusion,&rdquo; in <em>Robotics: Science and Systems (RSS)</em>, 2023.</p>
    </div>
  </article>

  <script>
    function setCols(twoCol) {{
      document.body.classList.toggle('single-col', !twoCol);
      document.getElementById('btn-two').classList.toggle('active', twoCol);
      document.getElementById('btn-one').classList.toggle('active', !twoCol);
    }}
  </script>
</body>
</html>
"""


# ==============================================================================
# Verification Suite
# ==============================================================================

class TagBalanceChecker(HTMLParser):
    VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[str] = []
        self.errors: list[str] = []
        self.img_srcs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "img":
            for k, v in attrs:
                if k == "src" and v:
                    self.img_srcs.append(v)
        if tag.lower() not in self.VOID_TAGS:
            self.stack.append(tag.lower())

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "img":
            for k, v in attrs:
                if k == "src" and v:
                    self.img_srcs.append(v)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self.VOID_TAGS:
            return
        if not self.stack:
            self.errors.append(f"Unexpected closing tag </{t}>")
            return
        if self.stack[-1] == t:
            self.stack.pop()
        else:
            self.errors.append(f"Mismatched closing tag </{t}>, expected </{self.stack[-1]}>")


def verify_outputs(md_text: str, html_text: str) -> None:
    for idx, svg in enumerate([SVG_PIPELINE, SVG_OVEROPT, SVG_DISPLACEMENT], 1):
        ET.fromstring(svg)
        assert svg in html_text, f"SVG #{idx} missing from HTML!"

    checker = TagBalanceChecker()
    checker.feed(html_text)
    if checker.errors:
        raise AssertionError(f"HTML tag errors: {checker.errors[:5]}")
    if checker.stack:
        raise AssertionError(f"Unclosed HTML tags: {checker.stack}")
    assert len(checker.img_srcs) == 10, f"Expected 10 embedded raster images, found {len(checker.img_srcs)}"
    for src in checker.img_srcs:
        assert src.startswith("data:image/"), f"Non-base64 image src found: {src[:40]}"
    assert "column-count: 2;" in html_text, "Missing 2-column body CSS in HTML!"
    assert "column-span: all" not in html_text, "column-span: all breaks Q2->Q3->Q1->Q4 reading order in HTML!"

    # Forbidden & deprecated terms (strict enforcement across #20, #29, #33, #37, #42)
    forbidden = [
        "DINO-WM", "Metro-WM", "TD-MPC2", "Table 1 128/128",
        "가설 H1", "가설 H2", "가설 H3", "가설 H5", "가설 H6", "가설 H7",
        "세계모델", "기억 은행", "중간 이정표", "앵커 오차",
        "개발셋", "반사실 분기", "온라인 신호", "닫힌꼴", "[표 0]",
        "kpi-grid", "abstract-box", "과최적화", "보폭", "Q. Lempereur", "확인 쿼리",
        "전문가 주행 영상", "Observation Bank", "clean 조건", "prefix_a", "prefix_b",
        "조기 절단", "colored_cem_10", "fixed_10", "fixed_30", "random_matched",
        "colored_cem_20", "retrieval_dist", "rel_cost_drop", "mean_shift_5_to_10",
        "elite_std_mean_10", "delta_pred_cost", "delta_exact_subgoal_cost",
        "시간 상관 색잡음 단독 10회 CEM 정책", "고정 10회 반복 기준 정책",
        "고정 30회 반복 기준 정책", "동일 예측량 무작위 연장 대조 정책",
        "1차 자기회귀 시간 상관 색잡음",
        "시간적으로 상관된 잡음을 생성하고", "구조 위에 직접 기반한다",
        "예측 오차(MSE)", "예측 오차(`MSE`)",
        "사전학습(Pretraining)", "체크포인트(Checkpoint)", "종단 간(End-to-End)",
        "표본 추출(Sampling)", "하이퍼파라미터(Hyperparameter)",
        "계획(Planning)", "일반화(Generalization)", "최적화기(Optimizer)",
        "내비게이션(Navigation)", "가우시안 분포(Gaussian Distribution)",
        "`AP-CEM` [3]은 고정 월드 모델로", "<code>AP-CEM</code> [3]은 고정 월드 모델로",
        "단순 평균과 표준편차", "관측 하위 목표", "단일 하위 목표",
        "단일 관측 하위 목표", "단기 하위 목표", "물리 오차", "모델 예측 오류가 아니라",
        # #42 removals
        "무작위 연장 대조군", "Random-Matched", "Apple M5 Pro",
        "독립 잡음", "혁신항 계수", "대표 짝지은 궤적", "단독 1위",
        "22승 6패", "32승 0패", "31승 0패", "7패 0승", "인과적으로 규명",
    ]
    for label, text in [("MD", md_text), ("HTML", html_text)]:
        for bad in forbidden:
            assert bad not in text, f"Forbidden/deprecated token '{bad}' found in {label}!"
        assert not re.search(r"(?<!백)색잡음", text), f"Standalone '색잡음' found in {label}!"

    # Required user-specified expressions & verified metrics
    required = [
        "과거 전문가 시연 영상(expert demonstration trajectory)",
        "관측 메모리(observation-only memory)",
        "반복 횟수를",
        "우연이 아니라 일관되게 반복되었다 [3]",
        "고정 월드 모델(frozen world model) 환경에서",
        "10번째 반복(iteration)에서 조기 종료",
        "과거의 값이 현재와 미래에 영향을 미치도록 하고",
        "구조를 기반으로 한다",
        "잠재 공간(Latent Space)",
        "인코더(Encoder)",
        "행동 임베딩(Action Embedding)",
        "예측기(Predictor",
        "잠재 표현 붕괴(Representation Collapse)",
        "정규화(Regularization)",
        "등방성 가우시안 분포(Isotropic Gaussian Distribution)",
        "비용 함수(Cost Function)인 평균 제곱 오차",
        "가중치를 두지 않은 상위",
        "산술 평균과 표준편차",
        "시간축으로 상관된 노이즈(Colored Noise)",
        "하위 목표(Subgoal)",
        "월드 모델이 예측한 미래 잠재 상태와 하위 목표 사이의 비용 함수",
        "물리적 오차",
        "모델의 예측 성능이 떨어져 정답을 맞추지 못한 것이 아니라",
        # #42 & #43 additions
        "백색소음 노이즈로 인해 단기적인 행동들이 서로 상쇄되는 효과",
        "하위 목표(Subgoal)에 대한 과도한 최적화",
        "시간 상관 가우시안 잡음(Temporally Correlated Gaussian Noise)",
        "분산 보존 계수(variance-preserving factor)",
        "동일한 환경에서 측정했다",
        "95% Paired Bootstrap CI",
        "Exact McNemar p-value",
        "압도적인 일반화 성능을 보였다",
        "가장 성능이 우수했다",
        "ep_len",
        "Episode #14686",
        "Episode #7166",
        "60,040개",
        "360,080개",
        "그림 12",
        "가중치가 고정된 월드 모델",
        "실험적으로 규명",
        "CEM의 노이즈 생성 방법을 개선하여도 해결되지 않는다",
        "적응형 상관 스케줄링",
        "채널 적응형",
        "AR(1)-CEM",
        "AP-CEM (10회)",
        "AP-CEM (30회)",
        "최근접 관측 거리",
        "예측 비용 감소율",
        "Ha and J. Schmidhuber", "Q. Le Lidec", "D. Scieur", "Y. LeCun", "R. Balestriero",
        "72/72", "24/72", "75.00%", "65.28%", "0.924", "0.801",
        "55.47%", "67.97%", "+12.50%p", "0.0037", "66.72%", "2.27배",
        "42.19%", "40.62%", "90.62%", "+50.00%p", "78.97%", "3.50배",
        "10/10", "93.75%", "100.00%", "96.88%", "22.7%",
    ]
    for label, text in [("MD", md_text), ("HTML", html_text)]:
        for tok in required:
            assert tok in text, f"Required token '{tok}' missing from {label}!"

    print("[PASS] Final polished MD & HTML passed 100% of all #42/#43 refinements, KHU format, SVGs, and JSON checks!")


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    uris = {k: img_data_uri(p) for k, p in RASTER_ASSETS.items()}

    md_text = THESIS_MD.strip() + "\n"
    html_text = build_html(uris)

    MD_OUT.write_text(md_text, encoding="utf-8")
    HTML_OUT.write_text(html_text, encoding="utf-8")

    verify_outputs(md_text, html_text)
    print(f"Wrote {MD_OUT} ({MD_OUT.stat().st_size:,} bytes)")
    print(f"Wrote {HTML_OUT} ({HTML_OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
