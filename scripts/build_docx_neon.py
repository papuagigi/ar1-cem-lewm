#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build Kyung Hee University School of Computing 2-Column Academic Word (.docx) Thesis.

Generates all Neon-owned clean academic figures (using textbook naming: AR(1)-CEM, AP-CEM (10회),
AP-CEM (30회), 무작위 연장 대조군, 최근접 관측 거리, 예측 비용 감소율, 상위 후보 행동 이동량,
상위 후보 행동 표준편차) and compiles `reports/thesis_neon.docx` in the exact monochrome 2-column
format of `최종보고서_샘플(연구).pdf`.
"""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_neon")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch
from bs4 import BeautifulSoup, NavigableString, Tag
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Mm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT / "reports"
FIG_DIR = REPORTS_DIR / "figures"
DEMO_DIR = ROOT / "repos/Aim-Short-to-Reach-Far/docs/assets/demos"

HTML_SRC = REPORTS_DIR / "thesis_neon.html"
DOCX_OUT = REPORTS_DIR / "thesis_neon.docx"

SVG_PNG_1 = FIG_DIR / "neon_svg_1_pipeline.png"
SVG_PNG_2 = FIG_DIR / "neon_svg_2_overopt.png"
SVG_PNG_3 = FIG_DIR / "neon_svg_3_displacement.png"
NEON_FIG1 = FIG_DIR / "neon_fig1_causal_and_signals.png"
NEON_FIG2 = FIG_DIR / "neon_fig2_pusht_128_main.png"
NEON_FIG3 = FIG_DIR / "neon_fig3_tworoom_scope.png"
NEON_FIG4 = FIG_DIR / "neon_fig4_pusht_trajectories.png"
NEON_FIG5 = FIG_DIR / "neon_fig5_horizon_sweep.png"
NEON_FIG6 = FIG_DIR / "neon_fig6_tworoom_trajectories.png"
NEON_FIG6_DOCX = FIG_DIR / "neon_fig6_tworoom_trajectories_docx.png"

FONT_EA = "AppleMyungjo"
FONT_LATIN = "Times New Roman"
BLACK = RGBColor(0x00, 0x00, 0x00)


# ==============================================================================
# Part 1: Render All 7 Neon-Owned Clean Academic Figures (240 DPI)
# ==============================================================================

def _setup_mpl() -> None:
    plt.rcParams["font.family"] = ["Apple SD Gothic Neo", "AppleGothic", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def _box(ax, x, y, w, h, fc="#ffffff", ec="#1e293b", lw=1.3, ls="-", r=0.6, z=2):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.0,rounding_size={r}",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=z,
    )
    ax.add_patch(patch)
    return patch


def _arrow(ax, x1, y1, x2, y2, color="#1e293b", lw=1.5, rad=0.0, z=4):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=6.2,head_width=3.6",
        color=color, linewidth=lw,
        connectionstyle=f"arc3,rad={rad}", zorder=z,
    )
    ax.add_patch(arr)


def _wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / denom
    return 100.0 * (center - half), 100.0 * (center + half)


def render_diagram_1_pipeline(out_path: Path) -> None:
    _setup_mpl()
    fig, ax = plt.subplots(figsize=(10.5, 4.75), dpi=240)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 46)
    ax.axis("off")

    _box(ax, 0.5, 0.6, 99.0, 44.8, fc="#ffffff", ec="#334155", lw=1.2, r=0.8, z=0)
    ax.text(2.0, 43.2, "LeWM [2] + AP-CEM [3] 계획 구조 (고정 월드 모델) 및 AR(1)-CEM 표본 생성기 적용",
            fontsize=10.3, fontweight="bold", color="#0f172a", va="center")

    _box(ax, 66.0, 42.3, 1.8, 1.8, fc="#ffffff", ec="#1e293b", lw=1.2, r=0.2, z=3)
    ax.text(68.4, 43.2, "고정 모듈", fontsize=8.2, color="#1e293b", va="center")
    _box(ax, 76.2, 42.3, 1.8, 1.8, fc="#f8fafc", ec="#475569", lw=1.1, ls="--", r=0.2, z=3)
    ax.text(78.6, 43.2, "데이터·상태", fontsize=8.2, color="#1e293b", va="center")
    _box(ax, 87.6, 42.3, 1.8, 1.8, fc="#eff6ff", ec="#1d4ed8", lw=1.6, r=0.2, z=3)
    ax.text(90.0, 43.2, "제안 변경", fontsize=8.2, fontweight="bold", color="#1d4ed8", va="center")

    _box(ax, 2.0, 30.8, 17.0, 8.8, fc="#f8fafc", ec="#475569", lw=1.2, ls="--", r=0.6, z=2)
    ax.text(10.5, 37.3, "① 현재·목표 관측", ha="center", va="center", fontsize=9.0, fontweight="bold", color="#0f172a")
    ax.text(10.5, 34.8, "현재 RGB (224×224 px)", ha="center", va="center", fontsize=7.8, color="#334155")
    ax.text(10.5, 32.5, "최종 목표 + 남은 거리", ha="center", va="center", fontsize=7.8, color="#334155")

    _box(ax, 21.8, 30.8, 17.2, 8.8, fc="#ffffff", ec="#1e293b", lw=1.3, r=0.6, z=2)
    ax.text(30.4, 37.3, "② 고정 LeWM 인코더", ha="center", va="center", fontsize=9.0, fontweight="bold", color="#0f172a")
    ax.text(30.4, 34.8, "ViT-Tiny (patch 14 px)", ha="center", va="center", fontsize=7.8, color="#334155")
    ax.text(30.4, 32.5, "→ 192차원 잠재 상태", ha="center", va="center", fontsize=7.9, fontweight="bold", color="#0f172a")

    _box(ax, 41.8, 30.8, 22.0, 8.8, fc="#ffffff", ec="#1e293b", lw=1.3, r=0.6, z=2)
    ax.text(52.8, 37.3, "③ 관측 메모리", ha="center", va="center", fontsize=9.0, fontweight="bold", color="#0f172a")
    ax.text(52.8, 34.8, "유사 과거 관측 검색 (25% 메모리)", ha="center", va="center", fontsize=7.7, color="#334155")
    ax.text(52.8, 32.5, "→ 5 step 뒤 하위 목표", ha="center", va="center", fontsize=7.9, fontweight="bold", color="#0f172a")

    _box(ax, 66.6, 30.8, 31.4, 8.8, fc="#ffffff", ec="#1e293b", lw=1.3, r=0.6, z=2)
    ax.text(82.3, 37.3, "④ 고정 LeWM 예측기 (ARPredictor)", ha="center", va="center", fontsize=9.0, fontweight="bold", color="#0f172a")
    ax.text(82.3, 34.8, "후보 300개(각 5 step)의 미래 잠재 상태 예측", ha="center", va="center", fontsize=7.8, color="#334155")
    ax.text(82.3, 32.5, "예측 비용(MSE) = ||예측 상태 − 하위 목표||²", ha="center", va="center", fontsize=7.8, color="#334155")

    _arrow(ax, 19.0, 35.2, 21.6, 35.2)
    _arrow(ax, 39.0, 35.2, 41.6, 35.2)
    _arrow(ax, 63.8, 35.2, 66.4, 35.2)

    _box(ax, 2.0, 2.2, 72.5, 25.4, fc="#ffffff", ec="#1d4ed8", lw=1.4, ls="--", r=0.7, z=1)
    ax.text(3.4, 25.8, "⑤ 교차 엔트로피 방법(CEM) 루프 — AR(1)-CEM은 10번째 반복에서 조기 종료",
            fontsize=9.1, fontweight="bold", color="#1d4ed8", va="center")

    _box(ax, 3.6, 4.8, 41.2, 19.3, fc="#eff6ff", ec="#1d4ed8", lw=1.8, r=0.6, z=2)
    ax.text(24.2, 22.3, "★ 유일한 변경 모듈: 5 step 후보 행동 표본 생성기",
            ha="center", va="center", fontsize=9.0, fontweight="bold", color="#1e3a8a")

    _box(ax, 4.9, 6.0, 18.6, 14.8, fc="#ffffff", ec="#64748b", lw=1.1, r=0.5, z=3)
    ax.text(14.2, 19.2, "기존: AP-CEM (10/30회)", ha="center", va="center", fontsize=7.8, fontweight="bold", color="#334155")
    ax.text(14.2, 17.4, "백색소음 (ρ = 0, σ₀ = 1/3)", ha="center", va="center", fontsize=7.2, color="#475569")
    ax.plot([6.6, 21.8], [12.8, 12.8], color="#cbd5e1", lw=0.9, ls=":", zorder=3)
    ax.plot([7.4, 10.8, 14.2, 17.6, 21.0], [15.4, 10.3, 15.0, 10.5, 14.3],
            color="#b91c1c", lw=2.0, marker="o", markersize=4.0, zorder=4)
    ax.text(14.2, 7.6, "부호 반전 → 단기 행동 상쇄", ha="center", va="center", fontsize=7.6, fontweight="bold", color="#991b1b")

    _box(ax, 24.9, 6.0, 18.6, 14.8, fc="#ffffff", ec="#1d4ed8", lw=1.4, r=0.5, z=3)
    ax.text(34.2, 19.2, "제안: AR(1)-CEM (10회)", ha="center", va="center", fontsize=7.9, fontweight="bold", color="#1d4ed8")
    ax.text(34.2, 17.4, "AR(1) 잡음 (ρ = 0.75, σ₀ = 0.5)", ha="center", va="center", fontsize=7.2, color="#1e40af")
    ax.plot([26.6, 41.8], [12.8, 12.8], color="#cbd5e1", lw=0.9, ls=":", zorder=3)
    ax.plot([27.4, 30.8, 34.2, 37.6, 41.0], [14.0, 14.9, 15.6, 15.2, 15.9],
            color="#1d4ed8", lw=2.2, marker="o", markersize=4.0, zorder=4)
    ax.text(34.2, 7.6, "방향 유지 → 누적 변위 2.74배", ha="center", va="center", fontsize=7.6, fontweight="bold", color="#1d4ed8")

    _box(ax, 48.0, 6.2, 24.8, 16.8, fc="#ffffff", ec="#1e293b", lw=1.3, r=0.6, z=2)
    ax.text(60.4, 21.1, "상위 후보 선별 및 분포 갱신", ha="center", va="center", fontsize=9.0, fontweight="bold", color="#0f172a")
    ax.text(60.4, 18.5, "• 후보 300개 중 최소 비용 30개 선택", ha="center", va="center", fontsize=7.7, color="#334155")
    ax.text(60.4, 16.3, "• 균일 평균·표준편차로 분포 갱신", ha="center", va="center", fontsize=7.7, color="#334155")
    ax.text(60.4, 14.1, "• 추가 가중치·엘리트 유지 없음", ha="center", va="center", fontsize=7.7, color="#334155")
    _box(ax, 49.4, 7.6, 22.0, 4.7, fc="#f8fafc", ec="#334155", lw=1.1, r=0.4, z=3)
    ax.text(60.4, 10.9, "10번째 반복에서 조기 종료", ha="center", va="center", fontsize=7.9, fontweight="bold", color="#0f172a")
    ax.text(60.4, 8.9, "→ 하위 목표 과도한 최적화 차단", ha="center", va="center", fontsize=7.3, color="#334155")

    _arrow(ax, 44.8, 14.6, 47.8, 14.6, color="#1d4ed8", lw=1.7)
    ax.plot([82.3, 82.3, 60.4], [30.8, 28.6, 28.6], color="#1e293b", lw=1.3, zorder=3)
    _arrow(ax, 60.4, 28.6, 60.4, 23.2, color="#1e293b", lw=1.3)
    ax.text(78.0, 29.4, "예측 비용 300개", ha="center", va="center", fontsize=7.7, fontweight="bold", color="#1e293b")

    ax.plot([60.4, 60.4, 24.2], [6.2, 3.3, 3.3], color="#1d4ed8", lw=1.3, zorder=3)
    _arrow(ax, 24.2, 3.3, 24.2, 4.7, color="#1d4ed8", lw=1.3)
    ax.text(42.3, 3.85, "갱신된 평균·표준편차 (최대 10회 반복)", ha="center", va="center", fontsize=7.7, fontweight="bold", color="#1d4ed8",
            bbox=dict(boxstyle="round,pad=0.14", fc="#ffffff", ec="none"))

    _box(ax, 77.8, 6.2, 20.2, 16.8, fc="#f8fafc", ec="#1e293b", lw=1.5, r=0.6, z=2)
    ax.text(87.9, 20.8, "⑥ 실제 환경 실행", ha="center", va="center", fontsize=9.1, fontweight="bold", color="#0f172a")
    ax.text(87.9, 17.8, "최종 선택 5 step 행동 블록", ha="center", va="center", fontsize=7.9, color="#1e293b")
    ax.text(87.9, 15.6, "시뮬레이터에 연속 실행", ha="center", va="center", fontsize=7.9, color="#1e293b")
    ax.text(87.9, 12.7, "매 5 step마다 재계획", ha="center", va="center", fontsize=8.1, fontweight="bold", color="#0f172a")
    ax.text(87.9, 10.6, "(닫힌 루프 제어, MPC)", ha="center", va="center", fontsize=7.5, color="#475569")
    ax.text(87.9, 8.0, "목표 도달 또는 2H step 종료", ha="center", va="center", fontsize=7.4, color="#334155")

    _arrow(ax, 72.8, 14.6, 77.6, 14.6, color="#1e293b", lw=1.8)

    plt.tight_layout(pad=0.2)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig)


def render_diagram_2_overopt(out_path: Path) -> None:
    _setup_mpl()
    fig, ax = plt.subplots(figsize=(10.4, 3.75), dpi=240)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 36)
    ax.axis("off")

    _box(ax, 0.5, 0.6, 99.0, 34.8, fc="#ffffff", ec="#334155", lw=1.2, r=0.8, z=0)
    ax.text(2.0, 33.4, "하위 목표 과도한 최적화: 왜 30회 반복이 10회 반복보다 오히려 실패를 유발하는가",
            fontsize=10.5, fontweight="bold", color="#0f172a", va="center")

    _box(ax, 2.0, 2.2, 54.5, 29.0, fc="#ffffff", ec="#94a3b8", lw=1.1, r=0.6, z=1)
    ax.text(3.6, 29.3, "(a) 실제 최종 목표 경로와 하위 목표의 미세 어긋남",
            fontsize=9.1, fontweight="bold", color="#0f172a", va="center")

    t = np.linspace(0, 1, 60)
    ix = (1 - t) ** 2 * 7.5 + 2 * (1 - t) * t * 25.0 + t ** 2 * 50.5
    iy = (1 - t) ** 2 * 9.5 + 2 * (1 - t) * t * 18.0 + t ** 2 * 24.0
    ax.plot(ix, iy, color="#0f766e", lw=2.1, ls="--", zorder=2)
    ax.text(35.0, 23.0, "실제 최종 목표로 가는 이상적 경로", fontsize=8.0, fontweight="bold", color="#0f766e", ha="center")

    ax.add_patch(Circle((7.5, 9.5), 1.15, fc="#0f172a", ec="#0f172a", zorder=5))
    ax.text(7.5, 6.6, "현재 상태", fontsize=8.3, fontweight="bold", color="#0f172a", ha="center")

    ax.add_patch(Circle((50.5, 24.0), 1.4, fc="#f0fdfa", ec="#0f766e", lw=2.0, zorder=5))
    ax.add_patch(Circle((50.5, 24.0), 0.55, fc="#0f766e", ec="#0f766e", zorder=6))
    ax.text(50.5, 26.6, "실제 최종 목표", fontsize=8.3, fontweight="bold", color="#0f766e", ha="center")

    ax.add_patch(Circle((26.2, 11.2), 1.3, fc="#fef3c7", ec="#b45309", lw=1.8, ls="--", zorder=5))
    ax.text(26.8, 7.6, "관측 메모리 하위 목표 (5 step)", fontsize=7.9, fontweight="bold", color="#92400e", ha="center")
    ax.text(26.8, 5.6, "과거 다른 궤적에서 검색 → 미세 편차·노이즈 내재", fontsize=7.3, color="#78350f", ha="center")

    ax.plot([26.2, 26.2], [12.7, 17.6], color="#b45309", lw=1.2, ls=":", zorder=3)
    ax.text(32.8, 15.2, "하위 목표 편차", fontsize=7.6, fontweight="bold", color="#92400e", ha="center")

    _arrow(ax, 8.7, 10.2, 25.0, 15.8, color="#1d4ed8", lw=2.7, rad=-0.16)
    ax.text(16.0, 20.2, "AR(1)-CEM (10번째 반복 조기 종료)", fontsize=7.8, fontweight="bold", color="#1d4ed8", ha="center")
    ax.text(16.0, 18.3, "전진 방향 확보 + 과도한 최적화 전 종료", fontsize=7.2, color="#1e40af", ha="center")

    _arrow(ax, 8.7, 9.2, 24.7, 11.0, color="#b91c1c", lw=2.4, rad=0.14)
    _arrow(ax, 27.6, 10.9, 41.5, 6.2, color="#b91c1c", lw=1.7, rad=-0.12)
    ax.text(42.0, 3.6, "AP-CEM (30회): 하위 목표 편차 집착 → 이탈", fontsize=7.5, fontweight="bold", color="#991b1b", ha="center")

    _box(ax, 58.2, 2.2, 39.8, 29.0, fc="#ffffff", ec="#94a3b8", lw=1.1, r=0.6, z=1)
    ax.text(59.8, 29.3, "(b) 본 연구 단일 블록 분기 비교 결과 (n = 72개)",
            fontsize=9.0, fontweight="bold", color="#0f172a", va="center")

    _box(ax, 60.0, 21.8, 36.2, 5.4, fc="#f8fafc", ec="#64748b", lw=1.1, r=0.5, z=2)
    ax.text(61.5, 25.4, "① 모델 예측 비용(MSE) (10회 → 30회)", fontsize=8.3, fontweight="bold", color="#0f172a", va="center")
    ax.text(61.5, 23.3, "72/72 (100.0%) 전수 감소 (평균 −1.6235)", fontsize=7.9, color="#334155", va="center")

    _arrow(ax, 78.1, 21.8, 78.1, 19.7, color="#1e293b", lw=1.4)

    _box(ax, 60.0, 14.0, 36.2, 5.6, fc="#f8fafc", ec="#64748b", lw=1.1, r=0.5, z=2)
    ax.text(61.5, 17.8, "② 실제 1개 action block 실행 후 오차", fontsize=8.3, fontweight="bold", color="#0f172a", va="center")
    ax.text(61.5, 15.6, "하위 목표 오차 24/72 (33.3%) 악화 · 물리적 오차 +0.1377", fontsize=7.5, color="#334155", va="center")

    _arrow(ax, 78.1, 14.0, 78.1, 11.9, color="#1e293b", lw=1.4)

    _box(ax, 60.0, 3.6, 36.2, 8.2, fc="#fef2f2", ec="#b91c1c", lw=1.3, r=0.5, z=2)
    ax.text(61.5, 10.1, "③ 닫힌 루프 최종 성공률 역전", fontsize=8.3, fontweight="bold", color="#991b1b", va="center")
    ax.text(61.5, 8.0, "75.00% (10회) → 65.28% (30회) [−9.72%p]", fontsize=8.3, fontweight="bold", color="#b91c1c", va="center")
    ax.text(61.5, 6.1, "• 30회 연장 실패 전환 7건, 성공 전환 0건", fontsize=7.5, color="#7f1d1d", va="center")
    ax.text(61.5, 4.5, "• 7/7 손실 모두 예측·실제 하위 목표 오차 동시 감소", fontsize=7.4, color="#7f1d1d", va="center")

    plt.tight_layout(pad=0.2)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig)


def render_diagram_3_displacement(out_path: Path) -> None:
    _setup_mpl()
    fig, ax = plt.subplots(figsize=(10.4, 3.9), dpi=240)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 37.5)
    ax.axis("off")

    _box(ax, 0.5, 0.6, 99.0, 36.3, fc="#ffffff", ec="#334155", lw=1.2, r=0.8, z=0)
    ax.text(2.0, 34.8, "5 step 단기 행동 상쇄(백색소음) vs 시간 상관 누적 이동(AR(1) 기반 잡음, ρ = 0.75)",
            fontsize=10.3, fontweight="bold", color="#0f172a", va="center")

    _box(ax, 2.0, 2.2, 31.2, 30.2, fc="#ffffff", ec="#94a3b8", lw=1.1, r=0.6, z=1)
    ax.text(17.6, 30.6, "(a) AP-CEM 백색소음 (ρ = 0, σ₀ = 1/3)", ha="center", va="center", fontsize=8.6, fontweight="bold", color="#991b1b")
    ax.text(17.6, 28.6, "매 step 독립 표본 → 인접 이동이 서로 상쇄", ha="center", va="center", fontsize=7.5, color="#475569")

    ax.plot([6.2, 29.0], [18.2, 18.2], color="#e2e8f0", lw=0.9, zorder=1)
    ax.plot([17.6, 17.6], [10.8, 26.2], color="#e2e8f0", lw=0.9, zorder=1)
    ax.add_patch(Circle((17.6, 18.2), 3.1, fc="#fee2e2", alpha=0.6, ec="#b91c1c", lw=1.3, ls="--", zorder=2))
    ax.add_patch(Circle((17.6, 18.2), 0.45, fc="#0f172a", ec="#0f172a", zorder=5))
    ax.plot([17.6, 19.9, 17.1, 19.4, 16.6, 19.0], [18.2, 19.8, 20.5, 17.7, 16.5, 19.1],
            color="#b91c1c", lw=2.0, zorder=4)
    _arrow(ax, 17.6, 18.2, 18.9, 19.0, color="#7f1d1d", lw=2.3)
    ax.text(17.6, 11.7, "5 step 순변위 매우 작음 (제자리 진동)", ha="center", va="center", fontsize=7.8, fontweight="bold", color="#991b1b")

    _box(ax, 3.8, 3.6, 27.6, 6.2, fc="#f8fafc", ec="#cbd5e1", lw=1.0, r=0.5, z=2)
    ax.text(17.6, 7.8, "누적 변위 표준편차 = √5 / 3 = 0.745", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#0f172a")
    ax.text(17.6, 5.4, "물체 밀기·출입문 통과용 장거리 탐색 부족", ha="center", va="center", fontsize=7.3, color="#475569")

    _box(ax, 34.8, 2.2, 31.2, 30.2, fc="#ffffff", ec="#1d4ed8", lw=1.4, r=0.6, z=1)
    ax.text(50.4, 30.6, "(b) AR(1)-CEM 잡음 (ρ = 0.75, σ₀ = 0.5)", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#1e3a8a")
    ax.text(50.4, 28.6, "직전 방향 75% 유지 → 5 step 일관 전진", ha="center", va="center", fontsize=7.5, color="#1e40af")

    ax.plot([38.0, 62.8], [18.2, 18.2], color="#e2e8f0", lw=0.9, zorder=1)
    ax.plot([50.4, 50.4], [10.4, 26.8], color="#e2e8f0", lw=0.9, zorder=1)
    ax.add_patch(Circle((50.4, 18.2), 8.2, fc="#dbeafe", alpha=0.45, ec="#1d4ed8", lw=1.5, ls="--", zorder=2))
    ax.add_patch(Circle((50.4, 18.2), 3.1, fc="none", ec="#94a3b8", lw=1.0, ls=":", zorder=3))
    ax.add_patch(Circle((50.4, 18.2), 0.45, fc="#0f172a", ec="#0f172a", zorder=5))
    ax.plot([50.4, 52.2, 54.2, 56.1, 57.9, 59.4], [18.2, 19.2, 20.3, 21.3, 22.5, 23.5],
            color="#1d4ed8", lw=2.3, zorder=4)
    _arrow(ax, 57.9, 22.5, 59.6, 23.7, color="#1d4ed8", lw=2.3)
    ax.plot([50.4, 48.7, 46.9, 45.2, 43.7, 42.4], [18.2, 17.3, 16.1, 15.2, 14.0, 13.0],
            color="#60a5fa", lw=1.6, ls="--", zorder=3)
    ax.text(59.6, 25.8, "5 step 일관 밀기", ha="center", va="center", fontsize=7.7, fontweight="bold", color="#1d4ed8",
            bbox=dict(boxstyle="round,pad=0.18", fc="#ffffff", ec="none", alpha=0.88))

    _box(ax, 36.6, 3.6, 27.6, 6.2, fc="#eff6ff", ec="#93c5fd", lw=1.1, r=0.5, z=2)
    ax.text(50.4, 7.8, "누적 변위 표준편차 = 0.5×√16.695 = 2.043", ha="center", va="center", fontsize=7.9, fontweight="bold", color="#1e3a8a")
    ax.text(50.4, 5.4, "기존 대비 2.74배 (상관 1.83배 × 스케일 1.50배)", ha="center", va="center", fontsize=7.2, color="#1d4ed8")

    _box(ax, 67.6, 2.2, 30.4, 30.2, fc="#ffffff", ec="#94a3b8", lw=1.1, r=0.6, z=1)
    ax.text(82.8, 30.6, "(c) 5 step 누적 변위 표준편차 비교", ha="center", va="center", fontsize=8.8, fontweight="bold", color="#0f172a")
    ax.text(82.8, 28.6, "정규화 행동 좌표 기준 수식 유도값", ha="center", va="center", fontsize=7.5, color="#475569")

    bars = [
        ("백색소음 (ρ=0, σ₀=1/3)", 6.0, "0.745 (1.00배)", "#94a3b8", "#334155", 24.4),
        ("AR(1) 상관 단독 (ρ=0.75, σ₀=1/3)", 11.0, "1.362 (1.83배)", "#0f766e", "#0f766e", 18.6),
        ("제안 AR(1)-CEM (ρ=0.75, σ₀=0.5)", 16.5, "2.043 (2.74배)", "#1d4ed8", "#1d4ed8", 12.6),
    ]
    for label, width, val_txt, bar_col, txt_col, y0 in bars:
        ax.text(69.2, y0 + 1.8, label, fontsize=7.6, fontweight="bold", color=txt_col, va="center")
        _box(ax, 69.2, y0 - 1.2, width, 2.2, fc=bar_col, ec="none", lw=0, r=0.3, z=3)
        ax.text(69.2 + width + 0.9, y0 - 0.1, val_txt, fontsize=7.9, fontweight="bold", color=txt_col, va="center")

    _box(ax, 69.2, 3.6, 27.2, 5.2, fc="#f8fafc", ec="#cbd5e1", lw=1.0, r=0.4, z=2)
    ax.text(82.8, 7.1, "주변 분산 Var(zₜ) = 1.00 동일 보존", ha="center", va="center", fontsize=7.7, fontweight="bold", color="#0f172a")
    ax.text(82.8, 5.0, "추가 계산량 0개 · 10회 반복 내 빠른 수렴", ha="center", va="center", fontsize=7.2, color="#475569")

    plt.tight_layout(pad=0.2)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig)


def render_neon_fig1_causal_and_signals(out_path: Path) -> None:
    _setup_mpl()
    partab = json.loads((ROOT / "results/dev_diagnosis/partAB_diagnosis_summary.json").read_text())
    partc = json.loads((ROOT / "results/dev_diagnosis/partC_dev_summary.json").read_text())["all_48"]["modes"]
    h4 = json.loads((ROOT / "results/dev_diagnosis/dev48_summary_h4_ablation_and_h5.json").read_text())
    h6 = json.loads((ROOT / "results/dev_diagnosis/dev48_summary_h6_typeA.json").read_text())

    # Full 2-column width crisp 1x2 layout (no Random-Matched, 2 core AUROC signals)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.35), dpi=240)

    labels_a = [
        "AP-CEM\n(10회)",
        "AP-CEM\n(30회)",
        "AR(1)-CEM\n(10회)",
        "AR(1)-CEM\n(20회)",
    ]
    vals_a = [
        partc["fixed_10"]["rate_pct"],
        partc["fixed_30"]["rate_pct"],
        h4["colored_cem_10"]["rate_pct"],
        h6["colored_cem_20"]["rate_pct"],
    ]
    colors_a = ["#94a3b8", "#334155", "#1d4ed8", "#991b1b"]
    xs_a = np.arange(len(labels_a))
    bars_a = ax1.bar(xs_a, vals_a, width=0.52, color=colors_a, edgecolor="#0f172a", linewidth=1.0, zorder=3)
    ax1.axhline(partc["fixed_30"]["rate_pct"], color="#475569", linestyle="--", linewidth=1.2,
                label=f"AP-CEM (30회) 기준선 ({partc['fixed_30']['rate_pct']:.2f}%)", zorder=2)
    for bar, v in zip(bars_a, vals_a):
        ax1.text(bar.get_x() + bar.get_width() / 2.0, v + 0.7, f"{v:.1f}%",
                 ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#0f172a",
                 bbox=dict(boxstyle="round,pad=0.12", fc="#ffffff", ec="none", alpha=0.85), zorder=4)
    ax1.set_xticks(xs_a)
    ax1.set_xticklabels(labels_a, fontsize=9.0)
    ax1.set_ylim(50, 88)
    ax1.set_ylabel("검증 데이터셋 성공률 (%, n=48)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) 검증 데이터셋(n=48) 반복 횟수별 과도한 최적화 역-U자 곡선", fontsize=10.1, fontweight="bold", pad=9)
    ax1.grid(axis="y", linestyle=":", alpha=0.6, zorder=0)
    ax1.legend(loc="upper right", fontsize=8.5, frameon=True)

    sigs = partab["online_signals"]
    labels_b = [
        "최근접 관측 거리\n(어려운 상태 판별 특화)",
        "예측 비용 감소율\n(단기 개선 예측 특화)",
    ]
    hard_auroc = [
        sigs["retrieval_dist"]["auroc_state_is_hard_both_fail"],
        sigs["rel_cost_drop_5_to_10"]["auroc_state_is_hard_both_fail"],
    ]
    gain_auroc = [
        sigs["retrieval_dist"]["auroc_exact_1block_improved"],
        sigs["rel_cost_drop_5_to_10"]["auroc_exact_1block_improved"],
    ]
    xs_b = np.arange(len(labels_b))
    w_b = 0.28
    b1 = ax2.bar(xs_b - w_b / 2, hard_auroc, width=w_b, color="#334155", edgecolor="#0f172a", linewidth=1.0,
                 label="어려운 상태 판별 (AUROC)", zorder=3)
    b2 = ax2.bar(xs_b + w_b / 2, gain_auroc, width=w_b, color="#0284c7", edgecolor="#0f172a", linewidth=1.0,
                 label="단기 1개 블록 개선 예측 (AUROC)", zorder=3)
    ax2.axhline(0.50, color="#94a3b8", linestyle="--", linewidth=1.2, label="무작위 기준 (0.50)", zorder=2)
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2.0, h + 0.018, f"{h:.3f}",
                     ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#0f172a")
    ax2.set_xticks(xs_b)
    ax2.set_xticklabels(labels_b, fontsize=9.2)
    ax2.set_ylim(0.32, 1.18)
    ax2.set_ylabel("AUROC (n=72개 분기 상태)", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) 10번째 반복 시점 핵심 내부 지표의 이중 해리", fontsize=10.1, fontweight="bold", pad=9)
    ax2.grid(axis="y", linestyle=":", alpha=0.6, zorder=0)
    ax2.legend(loc="upper right", fontsize=8.3, frameon=True)

    plt.tight_layout(w_pad=2.2)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig)


def render_neon_fig2_pusht_main(out_path: Path) -> None:
    _setup_mpl()
    data = json.loads((ROOT / "results/final_eval_pusht/final_eval_summary.json").read_text())
    pols = data["policies"]
    order = ["fixed_10", "fixed_30", "proposed"]
    labels = ["AP-CEM\n(10회)", "AP-CEM\n(30회)", "AR(1)-CEM\n(제안)"]
    colors = ["#94a3b8", "#334155", "#1d4ed8"]

    rates = [pols[k]["rate_pct"] for k in order]
    succs = [pols[k]["succ"] for k in order]
    blocks_k = [pols[k]["mean_blocks"] / 1000.0 for k in order]
    ci_lo, ci_hi = [], []
    for k in order:
        lo, hi = _wilson_ci(pols[k]["succ"], pols[k]["n"])
        ci_lo.append(pols[k]["rate_pct"] - lo)
        ci_hi.append(hi - pols[k]["rate_pct"])

    # Full 2-column width crisp 1x2 layout (3 clean policies: AP-CEM 10, AP-CEM 30, AR(1)-CEM)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.35), dpi=240)
    xs = np.arange(len(order))
    ax1.bar(xs, rates, width=0.48, color=colors, edgecolor="#0f172a", linewidth=1.0,
            yerr=[ci_lo, ci_hi], capsize=4.5, error_kw=dict(ecolor="#0f172a", lw=1.3), zorder=3)
    for x, r, s in zip(xs, rates, succs):
        ax1.text(x, r + 9.0, f"{r:.2f}%\n({s}/128)", ha="center", va="bottom", fontsize=9.0, fontweight="bold", color="#0f172a")
    ax1.plot([0, 0, 2, 2], [84.5, 86.2, 86.2, 84.5], color="#1d4ed8", lw=1.5)
    ax1.text(1.0, 87.2, "+12.50%p (Exact McNemar p = 0.0037)", ha="center", va="bottom", fontsize=9.1, fontweight="bold", color="#1d4ed8")
    ax1.set_xticks(xs)
    ax1.set_xticklabels(labels, fontsize=9.3)
    ax1.set_ylim(40, 94)
    ax1.set_ylabel("성공률 (%, n=128)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) Push-T 독립 128개 episode 성공률 (95% Wilson CI)", fontsize=10.1, fontweight="bold", pad=9)
    ax1.grid(axis="y", linestyle=":", alpha=0.6, zorder=0)

    markers = ["o", "D", "*"]
    sizes = [100, 110, 260]
    ax2.axhline(pols["fixed_30"]["rate_pct"], color="#94a3b8", linestyle="--", lw=1.1, zorder=1)
    for b, r, c, mk, sz in zip(blocks_k, rates, colors, markers, sizes):
        ax2.scatter([b], [r], s=sz, color=c, marker=mk, edgecolors="#0f172a", linewidths=1.1, zorder=4)

    ax2.annotate(f"AR(1)-CEM (제안)\n67.97% | {blocks_k[2]:.1f}k blocks\n(-66.72% 절감, 2.27배 가속)",
                 xy=(blocks_k[2], rates[2]), xytext=(152, 70.6),
                 fontsize=8.8, fontweight="bold", color="#1e3a8a",
                 bbox=dict(boxstyle="round,pad=0.35", fc="#eff6ff", ec="#1d4ed8", lw=1.1),
                 arrowprops=dict(arrowstyle="->", color="#1d4ed8", lw=1.4))
    ax2.annotate(f"AP-CEM (30회)\n67.97% | {blocks_k[1]:.1f}k",
                 xy=(blocks_k[1], rates[1]), xytext=(262, 60.2),
                 fontsize=8.8, color="#334155",
                 arrowprops=dict(arrowstyle="->", color="#334155", lw=1.1))
    ax2.annotate(f"AP-CEM (10회)\n55.47% | {blocks_k[0]:.1f}k",
                 xy=(blocks_k[0], rates[0]), xytext=(152, 52.0),
                 fontsize=8.8, color="#475569",
                 arrowprops=dict(arrowstyle="->", color="#475569", lw=1.1))

    ax2.set_xlim(85, 365)
    ax2.set_ylim(49, 78.5)
    ax2.set_xlabel("평균 예측 action block 수 (천 개, 낮을수록 효율적)", fontsize=9.3, fontweight="bold")
    ax2.set_ylabel("성공률 (%)", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) 계산량–성공률 파레토 전선 (Push-T, n=128)", fontsize=10.1, fontweight="bold", pad=9)
    ax2.grid(True, linestyle=":", alpha=0.6, zorder=0)

    plt.tight_layout(w_pad=2.2)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig)


def render_neon_fig3_tworoom_scope(out_path: Path) -> None:
    _setup_mpl()
    pt = json.loads((ROOT / "results/final_eval_pusht/final_eval_summary.json").read_text())["policies"]
    tr = json.loads((ROOT / "results/final_eval_tworoom/tworoom_scope_summary.json").read_text())["policies"]

    # Full 2-column width crisp 1x2 layout
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.25), dpi=240)
    xs = np.arange(2)
    w = 0.25
    tasks = ["Push-T\n(물체 밀기, n=128)", "TwoRoom\n(2D 방 통과, n=64)"]

    r10 = [pt["fixed_10"]["rate_pct"], tr["fixed_10"]["rate_pct"]]
    rc = [pt["proposed"]["rate_pct"], tr["colored_cem_10"]["rate_pct"]]
    r30 = [pt["fixed_30"]["rate_pct"], tr["fixed_30"]["rate_pct"]]

    for offset, vals, lbl, col in [
        (-w, r10, "AP-CEM (10회)", "#94a3b8"),
        (0, rc, "AR(1)-CEM (제안)", "#1d4ed8"),
        (w, r30, "AP-CEM (30회)", "#334155"),
    ]:
        bars = ax1.bar(xs + offset, vals, width=w, color=col, edgecolor="#0f172a", lw=1.0, label=lbl, zorder=3)
        for b, v in zip(bars, vals):
            ax1.text(b.get_x() + b.get_width() / 2.0, v + 1.8, f"{v:.1f}%", ha="center", va="bottom",
                     fontsize=8.9, fontweight="bold", color="#0f172a")
    ax1.set_xticks(xs)
    ax1.set_xticklabels(tasks, fontsize=9.2)
    ax1.set_ylim(0, 114)
    ax1.set_ylabel("성공률 (%)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) 과제 간 성공률 일반화 비교", fontsize=10.2, fontweight="bold", pad=9)
    ax1.grid(axis="y", linestyle=":", alpha=0.6, zorder=0)
    ax1.legend(loc="upper left", fontsize=8.5, frameon=True)

    b10 = [pt["fixed_10"]["mean_blocks"] / 1000.0, tr["fixed_10"]["mean_blocks"] / 1000.0]
    bc = [pt["proposed"]["mean_blocks"] / 1000.0, tr["colored_cem_10"]["mean_blocks"] / 1000.0]
    b30 = [pt["fixed_30"]["mean_blocks"] / 1000.0, tr["fixed_30"]["mean_blocks"] / 1000.0]

    for offset, vals, lbl, col in [
        (-w, b10, "AP-CEM (10회)", "#94a3b8"),
        (0, bc, "AR(1)-CEM (제안)", "#1d4ed8"),
        (w, b30, "AP-CEM (30회)", "#334155"),
    ]:
        bars = ax2.bar(xs + offset, vals, width=w, color=col, edgecolor="#0f172a", lw=1.0, label=lbl, zorder=3)
        for b, v in zip(bars, vals):
            ax2.text(b.get_x() + b.get_width() / 2.0, v + 6.5, f"{v:.1f}k", ha="center", va="bottom",
                     fontsize=8.9, fontweight="bold", color="#0f172a")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(tasks, fontsize=9.2)
    ax2.set_ylim(0, 395)
    ax2.set_ylabel("평균 예측 블록 수 (천 개)", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) 과제 간 예측 계산량 절감 비교", fontsize=10.2, fontweight="bold", pad=9)
    ax2.grid(axis="y", linestyle=":", alpha=0.6, zorder=0)
    ax2.legend(loc="upper left", fontsize=8.5, frameon=True)

    plt.tight_layout(w_pad=2.2)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig)


def render_neon_fig5_horizon_sweep(out_path: Path) -> None:
    _setup_mpl()
    pt = json.loads((ROOT / "results/horizon_sweep/horizon_sweep_pusht_summary.json").read_text())
    tr = json.loads((ROOT / "results/horizon_sweep/horizon_sweep_tworoom_summary.json").read_text())

    # Full 2-column width crisp 2x2 grid
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 7.2), dpi=240)
    configs = [
        ("fixed_10", "AP-CEM (10회)", "#64748b", "--", "o", 5.8, 1.7),
        ("fixed_30", "AP-CEM (30회)", "#0f172a", "-.", "D", 6.0, 1.9),
        ("colored_cem_10", "AR(1)-CEM (제안)", "#1d4ed8", "-", "*", 10.5, 2.5),
    ]

    for col_idx, (data, title_prefix) in enumerate([(pt, "Push-T (물체 밀기, n=32)"), (tr, "TwoRoom (2D 방 통과, n=32)")]):
        hs = data["horizons"]
        ax_top, ax_bot = axes[0, col_idx], axes[1, col_idx]
        for key, lbl, col, ls, mk, ms, lw in configs:
            rates = [data["results"][str(h)][key]["rate_pct"] for h in hs]
            blks = [data["results"][str(h)][key]["mean_blocks"] / 1000.0 for h in hs]
            ax_top.plot(hs, rates, label=lbl, color=col, linestyle=ls, marker=mk, markersize=ms, linewidth=lw)
            ax_bot.plot(hs, blks, label=lbl, color=col, linestyle=ls, marker=mk, markersize=ms, linewidth=lw)
            if key == "colored_cem_10":
                for h, r in zip(hs, rates):
                    ax_top.text(h, r + 3.2, f"{r:.0f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#1d4ed8")
        ax_top.set_xticks(hs)
        ax_top.tick_params(labelsize=8.8)
        ax_top.set_ylim(15, 114)
        ax_top.set_xlabel("목표 거리 H (step, 예산 = 2H)", fontsize=9.1)
        ax_top.set_ylabel("성공률 (%)", fontsize=9.3, fontweight="bold")
        ax_top.set_title(f"{title_prefix}: 목표 거리(H)별 성공률", fontsize=10.2, fontweight="bold", pad=7)
        ax_top.grid(True, linestyle=":", alpha=0.6)
        ax_top.legend(loc="lower left", fontsize=8.4, frameon=True)

        ax_bot.set_xticks(hs)
        ax_bot.tick_params(labelsize=8.8)
        ax_bot.set_xlabel("목표 거리 H (step, 예산 = 2H)", fontsize=9.1)
        ax_bot.set_ylabel("평균 예측 블록 (천 개)", fontsize=9.3, fontweight="bold")
        ax_bot.set_title(f"{title_prefix}: 목표 거리(H)별 평균 예측 블록", fontsize=10.2, fontweight="bold", pad=7)
        ax_bot.grid(True, linestyle=":", alpha=0.6)
        ax_bot.legend(loc="upper left", fontsize=8.4, frameon=True)

    plt.tight_layout(h_pad=1.8, w_pad=1.8)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig)


def render_all_neon_figures() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    render_diagram_1_pipeline(SVG_PNG_1)
    render_diagram_2_overopt(SVG_PNG_2)
    render_diagram_3_displacement(SVG_PNG_3)
    render_neon_fig1_causal_and_signals(NEON_FIG1)
    render_neon_fig2_pusht_main(NEON_FIG2)
    render_neon_fig3_tworoom_scope(NEON_FIG3)
    render_neon_fig5_horizon_sweep(NEON_FIG5)


# ==============================================================================
# Part 2: Word (.docx) Classic Kyung Hee University 2-Column XML Helpers
# ==============================================================================

# A4 2-column geometry: 210mm - 2*16mm = 178mm (7.008 in = 10091 dxa) usable width;
# gutter 420 dxa (7.41mm) -> single column = 85.3mm (3.358 in = 4836 dxa).
# Single-column inline elements: 4694 dxa (3.26 in).
# Full 2-col floating wp:anchor frames: 6.54 in (166.1 mm = 5980176 EMU), tables 9418 dxa (6.54 in).
SINGLE_COL_TBL_DXA = 4694
FULL_SPAN_TBL_DXA = 9418
SINGLE_COL_IMG_IN = 3.20
FULL_SPAN_BOX_IN = 6.54
FULL_SPAN_IMG_IN = 6.42
EMU_PER_IN = 914400

NS_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS_WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_PIC = "http://schemas.openxmlformats.org/drawingml/2006/picture"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_WPS = "http://schemas.microsoft.com/office/word/2010/wordprocessingShape"

FONT_PATH_EA = "/System/Library/Fonts/Supplemental/AppleMyungjo.ttf"
FONT_PATH_LATIN_REG = "/System/Library/Fonts/Supplemental/Times New Roman.ttf"
FONT_PATH_LATIN_BOLD = "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"
FONT_PATH_LATIN_ITAL = "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf"
FONT_PATH_LATIN_BI = "/System/Library/Fonts/Supplemental/Times New Roman Bold Italic.ttf"


# ==============================================================================
# Part 2A: High-DPI (300 DPI) Monochrome KHU Academic Table PNG Renderer
# (Guarantees 100% crisp borders, column alignment & caption lock in macOS Pages,
#  Keynote, QuickLook, Microsoft Word & Google Docs — ZERO wps:txbx table bugs!)
# ==============================================================================

_PIL_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def _get_pil_font(path: str, size_px: int) -> ImageFont.FreeTypeFont:
    key = (path, size_px)
    if key not in _PIL_FONT_CACHE:
        _PIL_FONT_CACHE[key] = ImageFont.truetype(path, size_px)
    return _PIL_FONT_CACHE[key]


def _is_cjk_char(ch: str) -> bool:
    cp = ord(ch)
    return (
        0x1100 <= cp <= 0x11FF
        or 0x3000 <= cp <= 0x303F
        or 0x3130 <= cp <= 0x318F
        or 0xAC00 <= cp <= 0xD7AF
    )


def _extract_styled_lines(node: Tag, bold: bool = False, italic: bool = False) -> list[list[tuple[str, bool, bool, bool, bool]]]:
    """Flatten an HTML cell/caption into lines of (text, bold, italic, is_sub, is_sup) spans split on <br>."""
    lines: list[list[tuple[str, bool, bool, bool, bool]]] = [[]]

    def walk(cur, b: bool, it: bool, sub: bool, sup: bool) -> None:
        if isinstance(cur, NavigableString):
            txt = re.sub(r"\s+", " ", str(cur))
            if txt:
                lines[-1].append((txt, b, it, sub, sup))
            return
        if not isinstance(cur, Tag):
            return
        nm = cur.name.lower()
        if nm == "br":
            lines.append([])
            return
        nb = b or nm in ("strong", "b")
        ni = it or nm in ("em", "i")
        nsub = sub or (nm == "sub")
        nsup = sup or (nm == "sup")
        for ch in cur.children:
            walk(ch, nb, ni, nsub, nsup)

    walk(node, bold, italic, False, False)
    # Trim leading/trailing spaces on each explicit line
    cleaned: list[list[tuple[str, bool, bool, bool, bool]]] = []
    for ln in lines:
        while ln and ln[0][0].strip() == "":
            ln.pop(0)
        while ln and ln[-1][0].strip() == "":
            ln.pop()
        if ln:
            ln[0] = (ln[0][0].lstrip(), *ln[0][1:])
            ln[-1] = (ln[-1][0].rstrip(), *ln[-1][1:])
            cleaned.append(ln)
    return cleaned or [[("", bold, italic, False, False)]]


def _char_font_and_stroke(ch: str, size_px: int, bold: bool, italic: bool, is_sub: bool, is_sup: bool):
    eff_sz = max(12, int(round(size_px * (0.72 if (is_sub or is_sup) else 1.0))))
    if _is_cjk_char(ch):
        fnt = _get_pil_font(FONT_PATH_EA, eff_sz)
        stroke = 1 if bold else 0
    else:
        if bold and italic:
            path = FONT_PATH_LATIN_BI
        elif bold:
            path = FONT_PATH_LATIN_BOLD
        elif italic:
            path = FONT_PATH_LATIN_ITAL
        else:
            path = FONT_PATH_LATIN_REG
        fnt = _get_pil_font(path, eff_sz)
        stroke = 0
    return fnt, stroke


def _measure_spans_width(spans: list[tuple[str, bool, bool, bool, bool]], size_px: int) -> float:
    total = 0.0
    for txt, b, it, sub, sup in spans:
        for ch in txt:
            fnt, stroke = _char_font_and_stroke(ch, size_px, b, it, sub, sup)
            total += fnt.getlength(ch) + (1.4 if stroke else 0.0)
    return total


def _wrap_styled_line(
    spans: list[tuple[str, bool, bool, bool, bool]],
    max_w: float,
    size_px: int,
) -> list[list[tuple[str, bool, bool, bool, bool]]]:
    """Wrap a list of styled spans into multiple visual lines within max_w pixels."""
    # Tokenize into space-separated units while preserving styles
    tokens: list[list[tuple[str, bool, bool, bool, bool]]] = []
    cur_tok: list[tuple[str, bool, bool, bool, bool]] = []
    for txt, b, it, sub, sup in spans:
        parts = re.split(r"( )", txt)
        for p in parts:
            if not p:
                continue
            if p == " ":
                if cur_tok:
                    tokens.append(cur_tok)
                    cur_tok = []
                tokens.append([(" ", b, it, sub, sup)])
            else:
                cur_tok.append((p, b, it, sub, sup))
    if cur_tok:
        tokens.append(cur_tok)

    out_lines: list[list[tuple[str, bool, bool, bool, bool]]] = []
    cur_line: list[tuple[str, bool, bool, bool, bool]] = []
    cur_w = 0.0

    for tok in tokens:
        is_space = (len(tok) == 1 and tok[0][0] == " ")
        if is_space and not cur_line:
            continue
        tw = _measure_spans_width(tok, size_px)
        if cur_line and cur_w + tw > max_w:
            # Strip trailing space on current line
            while cur_line and cur_line[-1][0] == " ":
                cur_line.pop()
            if cur_line:
                out_lines.append(cur_line)
            cur_line = []
            cur_w = 0.0
            if is_space:
                continue
        if tw > max_w and not is_space:
            # Split overly long single token cleanly by character
            for txt, b, it, sub, sup in tok:
                for ch in txt:
                    cw = _measure_spans_width([(ch, b, it, sub, sup)], size_px)
                    if cur_line and cur_w + cw > max_w:
                        out_lines.append(cur_line)
                        cur_line = []
                        cur_w = 0.0
                    cur_line.append((ch, b, it, sub, sup))
                    cur_w += cw
        else:
            cur_line.extend(tok)
            cur_w += tw

    while cur_line and cur_line[-1][0] == " ":
        cur_line.pop()
    if cur_line:
        out_lines.append(cur_line)
    return out_lines or [[("", False, False, False, False)]]


def _draw_styled_line(
    draw: ImageDraw.ImageDraw,
    x_start: float,
    y_top: float,
    spans: list[tuple[str, bool, bool, bool, bool]],
    size_px: int,
) -> None:
    """Draw mixed-script styled spans with aligned baselines (AppleMyungjo + Times New Roman)."""
    ref_latin = _get_pil_font(FONT_PATH_LATIN_REG, size_px)
    lat_asc, _ = ref_latin.getmetrics()
    ref_ea = _get_pil_font(FONT_PATH_EA, size_px)
    ea_asc, _ = ref_ea.getmetrics()
    baseline_y = y_top + max(lat_asc, ea_asc)

    x = x_start
    for txt, b, it, sub, sup in spans:
        for ch in txt:
            fnt, stroke = _char_font_and_stroke(ch, size_px, b, it, sub, sup)
            asc, _ = fnt.getmetrics()
            dy = 0.0
            if sub:
                dy = size_px * 0.16
            elif sup:
                dy = -size_px * 0.28
            # Subtle vertical optical alignment for AppleMyungjo vs Times New Roman baseline
            if _is_cjk_char(ch) and not (sub or sup):
                dy += size_px * 0.04
            draw.text(
                (x, baseline_y - asc + dy),
                ch,
                font=fnt,
                fill=(0, 0, 0),
                stroke_width=stroke,
                stroke_fill=(0, 0, 0) if stroke else None,
            )
            x += fnt.getlength(ch) + (1.4 if stroke else 0.0)


def render_table_png(
    html_table: Tag,
    caption_tag: Tag | None,
    out_path: Path,
    tbl_idx: int,
) -> tuple[int, int, str]:
    """Render a wide KHU monochrome academic table (300 DPI, 6.54 in = 1962 px) with crisp black borders.

    Returns (width_px, height_px, plain_text_descr).
    """
    dpi = 300
    canvas_w = int(round(FULL_SPAN_BOX_IN * dpi))  # 1962 px
    margin_x = 4
    table_w = canvas_w - 2 * margin_x

    header_rows = html_table.select("thead tr")
    body_rows = html_table.select("tbody tr")
    all_rows = header_rows + body_rows
    n_cols = max(len(tr.find_all(["th", "td"])) for tr in all_rows)

    # Tuned column width percentages per wide table for optimal 1-line academic typography
    custom_pcts = {
        2: [25.0, 21.5, 21.5, 32.0],
        4: [27.0, 13.0, 21.5, 23.5, 15.0],
        6: [9.4, 8.6, 20.8, 20.8, 22.7, 9.0, 8.7],
    }
    pcts: list[float] = []
    if tbl_idx in custom_pcts and len(custom_pcts[tbl_idx]) == n_cols:
        pcts = list(custom_pcts[tbl_idx])
    elif header_rows:
        ths = header_rows[0].find_all(["th", "td"])
        if len(ths) == n_cols:
            for th in ths:
                m = re.search(r"width\s*:\s*([0-9.]+)\s*%", th.get("style") or "")
                if m:
                    pcts.append(float(m.group(1)))
    if len(pcts) != n_cols or sum(pcts) <= 0:
        pcts = [100.0 / n_cols] * n_cols
    s_pct = sum(pcts)
    col_ws = [int(round(table_w * p / s_pct)) for p in pcts]
    col_ws[-1] += table_w - sum(col_ws)

    # Tuned serif font sizes at 300 DPI (1 pt = 4.167 px) matching 7.5-8.5 pt KHU academic tables
    pt_map = {2: 8.4, 3: 8.2, 4: 8.1, 5: 8.4, 6: 7.45}
    font_pt = pt_map.get(tbl_idx, 8.2)
    font_px = int(round(font_pt * dpi / 72.0))
    line_h = int(round(font_px * 1.32))
    pad_x = 14 if tbl_idx == 6 else (16 if n_cols >= 7 else 20)
    pad_y = 11 if tbl_idx == 6 else (13 if n_cols >= 7 else 15)

    # Measure and wrap every cell
    grid_cells = []
    row_heights = []
    plain_rows = []
    for r_idx, tr in enumerate(all_rows):
        is_header = r_idx < len(header_rows)
        is_proposed = "proposed-row" in (tr.get("class") or [])
        tds = tr.find_all(["th", "td"])
        row_data = []
        max_lines = 1
        plain_cells = []
        for c_idx, cell_html in enumerate(tds):
            cls = cell_html.get("class") or []
            if is_header or "ctr" in cls:
                align = "center"
            elif "num" in cls:
                align = "right"
            else:
                align = "left"
            raw_lines = _extract_styled_lines(cell_html, bold=(is_header or is_proposed))
            wrapped_lines: list[list[tuple[str, bool, bool, bool, bool]]] = []
            max_cell_w = max(40.0, col_ws[c_idx] - 2 * pad_x)
            for rl in raw_lines:
                wrapped_lines.extend(_wrap_styled_line(rl, max_cell_w, font_px))
            max_lines = max(max_lines, len(wrapped_lines))
            row_data.append((wrapped_lines, align))
            plain_cells.append(cell_html.get_text(" ", strip=True))
        grid_cells.append((is_header, is_proposed, row_data))
        row_heights.append(max_lines * line_h + 2 * pad_y)
        plain_rows.append(" | ".join(plain_cells))

    # Measure caption below table
    cap_font_px = int(round(8.6 * dpi / 72.0))
    cap_line_h = int(round(cap_font_px * 1.32))
    cap_lines: list[list[tuple[str, bool, bool, bool, bool]]] = []
    cap_plain = ""
    if caption_tag is not None:
        cap_plain = caption_tag.get_text(" ", strip=True)
        for rl in _extract_styled_lines(caption_tag, bold=False):
            cap_lines.extend(_wrap_styled_line(rl, table_w - 20, cap_font_px))

    top_margin = 4
    tbl_total_h = sum(row_heights)
    cap_gap = 18 if cap_lines else 0
    cap_total_h = len(cap_lines) * cap_line_h if cap_lines else 0
    bot_margin = 10
    canvas_h = top_margin + tbl_total_h + cap_gap + cap_total_h + bot_margin

    img = Image.new("RGB", (canvas_w, canvas_h), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Draw subtle monochrome header fill (#F5F5F5) & cell texts
    y = top_margin
    col_xs = [margin_x]
    for w in col_ws:
        col_xs.append(col_xs[-1] + w)

    for r_idx, (is_header, is_proposed, row_data) in enumerate(grid_cells):
        rh = row_heights[r_idx]
        if is_header:
            draw.rectangle([col_xs[0], y, col_xs[-1], y + rh], fill=(244, 244, 244))
        for c_idx, (wrapped_lines, align) in enumerate(row_data):
            x0, x1 = col_xs[c_idx], col_xs[c_idx + 1]
            block_h = len(wrapped_lines) * line_h
            ty = y + (rh - block_h) / 2.0
            for ln in wrapped_lines:
                lw = _measure_spans_width(ln, font_px)
                if align == "center":
                    tx = x0 + (x1 - x0 - lw) / 2.0
                elif align == "right":
                    tx = x1 - pad_x - lw
                else:
                    tx = x0 + pad_x
                _draw_styled_line(draw, tx, ty, ln, font_px)
                ty += line_h
        y += rh

    # Draw crisp solid-black monochrome academic gridlines (exact 300 DPI pixel alignment)
    x_left, x_right = col_xs[0], col_xs[-1]
    y_top, y_bot = top_margin, top_margin + tbl_total_h

    # Horizontal rules: thick (3 px) top, header-bottom, and table-bottom; crisp (2 px) interior
    y_cur = y_top
    for r_idx, rh in enumerate(row_heights):
        lw_rule = 3 if (r_idx == 0 or r_idx == len(header_rows)) else 2
        draw.line([(x_left, y_cur), (x_right, y_cur)], fill=(0, 0, 0), width=lw_rule)
        y_cur += rh
    draw.line([(x_left, y_bot), (x_right, y_bot)], fill=(0, 0, 0), width=3)

    # Vertical rules: crisp 2 px outer and interior lines
    for xv in col_xs:
        draw.line([(xv, y_top), (xv, y_bot)], fill=(0, 0, 0), width=2)

    # Draw centered caption cleanly beneath table
    if cap_lines:
        cy = y_bot + cap_gap
        for ln in cap_lines:
            lw = _measure_spans_width(ln, cap_font_px)
            cx = margin_x + (table_w - lw) / 2.0
            _draw_styled_line(draw, cx, cy, ln, cap_font_px)
            cy += cap_line_h

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(out_path), format="PNG", dpi=(dpi, dpi))
    descr = (cap_plain + "\n" if cap_plain else "") + "\n".join(plain_rows)
    return canvas_w, canvas_h, descr


def render_figure_with_caption_png(
    fig_path: Path,
    caption_tag: Tag | None,
    out_path: Path,
) -> str:
    """Compose a wide 300-DPI figure + KHU serif caption PNG for direct <wp:anchor><pic:pic> embedding (ZERO wps:txbx!)."""
    dpi = 300
    canvas_w = int(round(FULL_SPAN_BOX_IN * dpi))  # 1962 px
    pad_x = 12
    fig_w = canvas_w - 2 * pad_x

    with Image.open(fig_path) as src_im:
        src_rgb = src_im.convert("RGB")
        sw, sh = src_rgb.size
        fig_h = int(round(sh * (fig_w / float(sw))))
        resized = src_rgb.resize((fig_w, fig_h), Image.Resampling.LANCZOS)

    cap_font_px = int(round(8.5 * dpi / 72.0))
    cap_line_h = int(round(cap_font_px * 1.35))
    cap_lines: list[list[tuple[str, bool, bool, bool, bool]]] = []
    cap_plain = ""
    if caption_tag is not None:
        cap_plain = caption_tag.get_text(" ", strip=True)
        for rl in _extract_styled_lines(caption_tag, bold=False):
            cap_lines.extend(_wrap_styled_line(rl, fig_w - 8, cap_font_px))

    top_margin = 4
    cap_gap = 18 if cap_lines else 0
    cap_total_h = len(cap_lines) * cap_line_h if cap_lines else 0
    bot_margin = 10
    canvas_h = top_margin + fig_h + cap_gap + cap_total_h + bot_margin

    canvas = Image.new("RGB", (canvas_w, canvas_h), (255, 255, 255))
    canvas.paste(resized, (pad_x, top_margin))
    draw = ImageDraw.Draw(canvas)

    if cap_lines:
        cy = top_margin + fig_h + cap_gap
        for ln in cap_lines:
            _draw_styled_line(draw, pad_x + 4, cy, ln, cap_font_px)
            cy += cap_line_h

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(out_path), format="PNG", dpi=(dpi, dpi))
    return cap_plain


def make_floating_picture_drawing(
    doc: Document,
    img_path: Path,
    width_in: float,
    v_align: str,
    doc_pr_id: int,
    name: str,
    descr: str,
    rel_height: int,
):
    """Build a direct ECMA-376 wp:anchor + wp:wrapTopAndBottom + pic:pic floating picture (ZERO wps:txbx!).

    100% compatible with Apple Pages, Keynote, QuickLook, Microsoft Word & Google Docs across 2 columns.
    """
    p_tmp = doc.add_paragraph()
    p_tmp.add_run().add_picture(str(img_path), width=Inches(width_in))
    inline_el = p_tmp._p.find(f".//{{{NS_WP}}}inline")
    assert inline_el is not None

    extent_el = inline_el.find(f"{{{NS_WP}}}extent")
    docpr_el = inline_el.find(f"{{{NS_WP}}}docPr")
    cnv_el = inline_el.find(f"{{{NS_WP}}}cNvGraphicFramePr")
    graphic_el = inline_el.find(f"{{{NS_A}}}graphic")
    assert extent_el is not None and docpr_el is not None and graphic_el is not None

    # Update docPr metadata (accessibility alt-text preserves full table text!)
    docpr_el.set("id", str(doc_pr_id))
    docpr_el.set("name", name)
    docpr_el.set("descr", descr)

    # Remove temporary inline paragraph from document body (media + rId stay intact!)
    doc.element.body.remove(p_tmp._p)

    dist_tb = 114300  # 0.125 in vertical standoff between float and 2-col body text
    drawing_xml = (
        f'<w:drawing xmlns:w="{NS_W}" xmlns:wp="{NS_WP}" xmlns:a="{NS_A}" '
        f'xmlns:pic="{NS_PIC}" xmlns:r="{NS_R}">'
        f'<wp:anchor distT="{dist_tb}" distB="{dist_tb}" distL="0" distR="0" '
        f'simplePos="0" relativeHeight="{rel_height}" behindDoc="0" locked="0" '
        f'layoutInCell="1" allowOverlap="0">'
        f'<wp:simplePos x="0" y="0"/>'
        f'<wp:positionH relativeFrom="margin"><wp:align>center</wp:align></wp:positionH>'
        f'<wp:positionV relativeFrom="margin"><wp:align>{v_align}</wp:align></wp:positionV>'
        f'</wp:anchor>'
        f'</w:drawing>'
    )
    drawing = parse_xml(drawing_xml)
    anchor = drawing.find(f"{{{NS_WP}}}anchor")
    assert anchor is not None

    # Append in strict ECMA-376 CT_Anchor schema order
    anchor.append(extent_el)
    eff = parse_xml(f'<wp:effectExtent xmlns:wp="{NS_WP}" l="0" t="0" r="0" b="0"/>')
    anchor.append(eff)
    anchor.append(parse_xml(f'<wp:wrapTopAndBottom xmlns:wp="{NS_WP}"/>'))
    anchor.append(docpr_el)
    if cnv_el is not None:
        anchor.append(cnv_el)
    else:
        anchor.append(
            parse_xml(
                f'<wp:cNvGraphicFramePr xmlns:wp="{NS_WP}" xmlns:a="{NS_A}">'
                f'<a:graphicFrameLocks noChangeAspect="1"/>'
                f'</wp:cNvGraphicFramePr>'
            )
        )
    anchor.append(graphic_el)
    return drawing


def make_floating_textbox_drawing(
    content_elements: list,
    width_in: float,
    height_in: float,
    v_align: str,
    doc_pr_id: int,
    name: str,
    rel_height: int,
):
    """Build an OOXML-compliant wp:anchor + wp:wrapTopAndBottom + wps:txbx floating frame.

    Keeps the document strictly inside ONE continuous 2-column section (Q2->Q3->Q1->Q4 text flow)
    while anchoring wide figures/tables across both columns at top or bottom of the page.
    """
    cx = int(round(width_in * EMU_PER_IN))
    cy = int(round(max(0.5, height_in) * EMU_PER_IN))
    dist_tb = 114300  # 0.125 in vertical standoff between float and 2-col body text

    drawing_xml = (
        f'<w:drawing xmlns:w="{NS_W}" xmlns:wp="{NS_WP}" xmlns:a="{NS_A}" xmlns:wps="{NS_WPS}">'
        f'<wp:anchor distT="{dist_tb}" distB="{dist_tb}" distL="0" distR="0" '
        f'simplePos="0" relativeHeight="{rel_height}" behindDoc="0" locked="0" '
        f'layoutInCell="1" allowOverlap="0">'
        f'<wp:simplePos x="0" y="0"/>'
        f'<wp:positionH relativeFrom="margin"><wp:align>center</wp:align></wp:positionH>'
        f'<wp:positionV relativeFrom="margin"><wp:align>{v_align}</wp:align></wp:positionV>'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:wrapTopAndBottom/>'
        f'<wp:docPr id="{doc_pr_id}" name="{name}"/>'
        f'<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="0"/></wp:cNvGraphicFramePr>'
        f'<a:graphic>'
        f'<a:graphicData uri="{NS_WPS}">'
        f'<wps:wsp>'
        f'<wps:cNvSpPr txBox="1"/>'
        f'<wps:spPr>'
        f'<a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        f'<a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill>'
        f'<a:ln><a:noFill/></a:ln>'
        f'</wps:spPr>'
        f'<wps:txbx><w:txbxContent/></wps:txbx>'
        f'<wps:bodyPr rot="0" spcFirstLastPara="0" vertOverflow="overflow" horzOverflow="overflow" '
        f'vert="horz" wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" numCol="1" spcCol="0" '
        f'rtlCol="0" fromWordArt="0" anchor="t" anchorCtr="0" forceAA="0" compatLnSpc="1">'
        f'<a:prstTxWarp prst="textNoShape"><a:avLst/></a:prstTxWarp>'
        f'<a:spAutoFit/>'
        f'</wps:bodyPr>'
        f'</wps:wsp>'
        f'</a:graphicData>'
        f'</a:graphic>'
        f'</wp:anchor>'
        f'</w:drawing>'
    )
    drawing = parse_xml(drawing_xml)
    txbx_content = drawing.find(f".//{{{NS_W}}}txbxContent")
    assert txbx_content is not None
    for el in content_elements:
        txbx_content.append(el)
    # OOXML ECMA-376 requires the last child of w:txbxContent to be w:p
    if len(txbx_content) == 0 or txbx_content[-1].tag != qn("w:p"):
        txbx_content.append(OxmlElement("w:p"))
    return drawing


def next_unique_docpr_id(doc: Document) -> int:
    """Return a globally unique wp:docPr integer ID across the entire document body."""
    ids = [
        int(el.get("id"))
        for el in doc.element.body.xpath(".//wp:docPr")
        if el.get("id") and el.get("id").isdigit()
    ]
    return max(ids, default=0) + 1


def attach_float_to_paragraph(anchor_para, drawing_el) -> None:
    """Append a floating wp:anchor drawing to the end of an existing body paragraph (preserves first-line indent & order)."""
    r = OxmlElement("w:r")
    r.append(drawing_el)
    anchor_para._p.append(r)


def place_or_defer_float(anchor_para, drawing_el, float_state: dict) -> None:
    """Attach at most 2 floats (e.g., 1 top + 1 bottom) to a single paragraph; defer extra floats to the next body paragraph."""
    key = id(anchor_para._p) if anchor_para is not None else None
    used = float_state["para_float_counts"].get(key, 0) if key is not None else 99
    if anchor_para is not None and used < 2:
        attach_float_to_paragraph(anchor_para, drawing_el)
        float_state["para_float_counts"][key] = used + 1
    else:
        float_state["pending"].append(drawing_el)


def flush_pending_float(body_para, float_state: dict) -> None:
    """Attach up to 1 deferred float onto a newly created body paragraph."""
    if float_state["pending"]:
        drawing_el = float_state["pending"].pop(0)
        attach_float_to_paragraph(body_para, drawing_el)
        key = id(body_para._p)
        float_state["para_float_counts"][key] = float_state["para_float_counts"].get(key, 0) + 1


def set_section_a4_margins(sec) -> None:
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Mm(18)
    sec.bottom_margin = Mm(18)
    sec.left_margin = Mm(16)
    sec.right_margin = Mm(16)


def set_section_columns(sec, num_cols: int, space_dxa: int = 420) -> None:
    sectPr = sec._sectPr
    cols = sectPr.find(qn("w:cols"))
    if cols is not None:
        sectPr.remove(cols)
    cols = OxmlElement("w:cols")
    cols.set(qn("w:num"), str(num_cols))
    if num_cols > 1:
        cols.set(qn("w:space"), str(space_dxa))
        cols.set(qn("w:equalWidth"), "1")
    sectPr.append(cols)


def switch_columns(doc: Document, num_cols: int) -> None:
    sec = doc.add_section(WD_SECTION.CONTINUOUS)
    set_section_a4_margins(sec)
    set_section_columns(sec, num_cols, space_dxa=420)


def set_table_fixed_widths(table, col_dxas: list[int]) -> None:
    total_dxa = sum(col_dxas)
    tbl = table._tbl
    tblPr = tbl.tblPr
    for tag_name in ("w:tblW", "w:tblLayout"):
        existing = tblPr.find(qn(tag_name))
        if existing is not None:
            tblPr.remove(existing)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)
    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

    tblGrid = tbl.find(qn("w:tblGrid"))
    if tblGrid is not None:
        tbl.remove(tblGrid)
    tblGrid = OxmlElement("w:tblGrid")
    for w_dxa in col_dxas:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(w_dxa))
        tblGrid.append(gc)
    tblPr.addnext(tblGrid)

    for row in table.rows:
        for c_idx, cell in enumerate(row.cells):
            tcPr = cell._tc.get_or_add_tcPr()
            old_w = tcPr.find(qn("w:tcW"))
            if old_w is not None:
                tcPr.remove(old_w)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(col_dxas[c_idx]))
            tcW.set(qn("w:type"), "dxa")
            tcPr.insert(0, tcW)


def parse_col_dxas(header_rows: list[Tag], n_cols: int, total_dxa: int = SINGLE_COL_TBL_DXA) -> list[int]:
    pcts: list[float] = []
    if header_rows:
        ths = header_rows[0].find_all(["th", "td"])
        if len(ths) == n_cols:
            for th in ths:
                m = re.search(r"width\s*:\s*([0-9.]+)\s*%", th.get("style") or "")
                if m:
                    pcts.append(float(m.group(1)))
    if len(pcts) != n_cols or sum(pcts) <= 0:
        pcts = [100.0 / n_cols] * n_cols
    s = sum(pcts)
    dxas = [int(round(total_dxa * p / s)) for p in pcts]
    dxas[-1] += total_dxa - sum(dxas)
    return dxas


def set_run_serif(run, size_pt: float = 9.5, bold: bool = False,
                  italic: bool = False, superscript: bool = False, subscript: bool = False) -> None:
    run.font.name = FONT_LATIN
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), FONT_LATIN)
    rFonts.set(qn("w:hAnsi"), FONT_LATIN)
    rFonts.set(qn("w:eastAsia"), FONT_EA)
    rFonts.set(qn("w:cs"), FONT_LATIN)
    run.font.size = Pt(size_pt)
    run.font.color.rgb = BLACK
    run.bold = bold
    run.italic = italic
    if superscript:
        run.font.superscript = True
    if subscript:
        run.font.subscript = True


def set_table_monochrome_borders(table, sz: int = 4) -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)
    # Also attach explicit per-cell <w:tcBorders> so Apple Pages/Keynote/QuickLook always render crisp borders
    for row in table.rows:
        for cell in row.cells:
            tcPr = cell._tc.get_or_add_tcPr()
            old_b = tcPr.find(qn("w:tcBorders"))
            if old_b is not None:
                tcPr.remove(old_b)
            tcPr.append(
                parse_xml(
                    f'<w:tcBorders {nsdecls("w")}>'
                    f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
                    f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
                    f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
                    f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
                    f'</w:tcBorders>'
                )
            )


def set_table_no_borders(table) -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="none"/><w:bottom w:val="none"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/>'
        f'<w:insideH w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def set_cell_margins(cell, top=42, bottom=42, left=65, right=65) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_row_cant_split(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def set_row_header(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def append_inline_runs(para, node, size_pt=9.5, bold=False, italic=False) -> None:
    if isinstance(node, NavigableString):
        text = re.sub(r"\s+", " ", str(node))
        if not text:
            return
        run = para.add_run(text)
        set_run_serif(run, size_pt=size_pt, bold=bold, italic=italic)
        return

    if not isinstance(node, Tag):
        return

    name = node.name.lower()
    if name == "br":
        para.add_run("\n")
        return

    next_bold = bold or (name in ("strong", "b"))
    next_italic = italic or (name in ("em", "i"))

    if name in ("sup", "sub"):
        text = re.sub(r"\s+", " ", node.get_text())
        if text:
            run = para.add_run(text)
            set_run_serif(run, size_pt=size_pt, bold=next_bold, italic=next_italic,
                          superscript=(name == "sup"), subscript=(name == "sub"))
        return

    for child in node.children:
        append_inline_runs(para, child, size_pt=size_pt, bold=next_bold, italic=next_italic)


def add_monochrome_table(
    doc: Document,
    html_table: Tag,
    caption_tag: Tag | None,
    span_all: bool = False,
    anchor_para=None,
    float_state: dict | None = None,
) -> None:
    """Insert a monochrome black-line academic table.

    - span_all=False (표 1): inline native <w:tbl> inside the 2-col column with explicit
      <w:tblBorders> + per-cell <w:tcBorders> (zero section breaks, zero wps:txbx).
    - span_all=True (표 2~6): ultra-crisp 300 DPI monochrome KHU academic table PNG
      (AppleMyungjo + Times New Roman + exact black borders + centered caption) embedded
      via direct <wp:anchor><pic:pic> + <wp:wrapTopAndBottom/> across both columns (6.54 in),
      with ZERO <wps:txbx> wrapper for 100% Apple Pages / Keynote / QuickLook / Word parity!
    """
    header_rows = html_table.select("thead tr")
    body_rows = html_table.select("tbody tr")
    all_rows = header_rows + body_rows
    if not all_rows:
        return

    if span_all:
        assert float_state is not None
        tbl_idx = float_state["tbl_idx"]
        out_png = FIG_DIR / f"neon_table_{tbl_idx}.png"
        _, _, descr = render_table_png(html_table, caption_tag, out_png, tbl_idx)

        float_state["count"] += 1
        idx = float_state["count"]
        v_align = float_state["v_aligns"].get(f"tbl_{tbl_idx}", "top")
        drawing = make_floating_picture_drawing(
            doc=doc,
            img_path=out_png,
            width_in=FULL_SPAN_BOX_IN,
            v_align=v_align,
            doc_pr_id=next_unique_docpr_id(doc),
            name=f"FloatTable_{tbl_idx}",
            descr=descr,
            rel_height=251658240 + idx * 1024,
        )
        place_or_defer_float(anchor_para, drawing, float_state)
        return

    n_cols = max(len(tr.find_all(["th", "td"])) for tr in all_rows)
    total_dxa = SINGLE_COL_TBL_DXA
    font_sz = 7.4 if n_cols <= 3 else 7.0
    pad_tb, pad_lr = 26, 32

    col_dxas = parse_col_dxas(header_rows, n_cols, total_dxa)

    tbl = doc.add_table(rows=len(all_rows), cols=n_cols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_monochrome_borders(tbl, sz=4)
    set_table_fixed_widths(tbl, col_dxas)

    for r_idx, tr in enumerate(all_rows):
        row = tbl.rows[r_idx]
        set_row_cant_split(row)
        is_header = r_idx < len(header_rows)
        is_proposed = "proposed-row" in (tr.get("class") or [])
        if is_header:
            set_row_header(row)

        for c_idx, cell_html in enumerate(tr.find_all(["th", "td"])):
            cell = row.cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=pad_tb, bottom=pad_tb, left=pad_lr, right=pad_lr)

            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.14

            cls = cell_html.get("class") or []
            if is_header or "ctr" in cls:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif "num" in cls:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT

            append_inline_runs(p, cell_html, size_pt=font_sz, bold=(is_header or is_proposed))

    if caption_tag is not None:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(4)
        cp.paragraph_format.space_after = Pt(6)
        cp.paragraph_format.line_spacing = 1.15
        append_inline_runs(cp, caption_tag, size_pt=8.2)


def add_academic_figure(
    doc: Document,
    fig_tag: Tag,
    fig_index: int,
    span_all: bool = False,
    anchor_para=None,
    float_state: dict | None = None,
) -> None:
    """Insert an academic figure.

    - span_all=False: inline inside the current 2-col column (zero section breaks).
    - span_all=True:  full 2-col width (~166mm) floating wp:anchor + wrapTopAndBottom frame
                      anchored to `anchor_para`, preserving unbroken Q2->Q3->Q1->Q4 reading order!
    """
    fig_map: dict[int, list[Path]] = {
        1: [FIG_DIR / "cited_lewm_arch.png"],
        2: [FIG_DIR / "cited_ap_arch.png"],
        3: [SVG_PNG_1],
        4: [NEON_FIG1],
        5: [SVG_PNG_2],
        6: [SVG_PNG_3],
        7: [DEMO_DIR / "pusht-000-poster.jpg", DEMO_DIR / "tworoom-008-poster.jpg"],
        8: [NEON_FIG2],
        9: [NEON_FIG3],
        10: [NEON_FIG5],
        11: [NEON_FIG4],
        12: [NEON_FIG6],
    }
    paths = fig_map[fig_index]

    # #57: Embed 그림 12 (TwoRoom actual simulator trajectories) via Keynote/Pages-compatible
    # direct <wp:anchor><pic:pic> + <wp:wrapTopAndBottom/> across both columns (6.54 in, ZERO wps:txbx!)
    if span_all and fig_index == 12:
        assert float_state is not None
        cap = fig_tag.find("figcaption")
        descr = render_figure_with_caption_png(paths[0], cap, NEON_FIG6_DOCX)
        float_state["count"] += 1
        idx = float_state["count"]
        v_align = float_state["v_aligns"].get(f"fig_{fig_index}", "bottom")
        drawing = make_floating_picture_drawing(
            doc=doc,
            img_path=NEON_FIG6_DOCX,
            width_in=FULL_SPAN_BOX_IN,
            v_align=v_align,
            doc_pr_id=next_unique_docpr_id(doc),
            name=f"FloatFigure_{fig_index}",
            descr=descr,
            rel_height=251658240 + idx * 1024,
        )
        place_or_defer_float(anchor_para, drawing, float_state)
        return

    if len(paths) == 2:
        total_dxa = FULL_SPAN_TBL_DXA if span_all else SINGLE_COL_TBL_DXA
        half_dxa = total_dxa // 2
        img_w = Inches(2.95) if span_all else Inches(1.54)
        tbl = doc.add_table(rows=2, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        set_table_no_borders(tbl)
        set_table_fixed_widths(tbl, [half_dxa, total_dxa - half_dxa])
        labels = ["(가) Push-T (물체 밀기)", "(나) TwoRoom (방 통과)"]
        for c_idx, (lbl, img_p) in enumerate(zip(labels, paths)):
            c_img = tbl.cell(0, c_idx)
            set_cell_margins(c_img, top=10, bottom=16, left=24, right=24)
            p_i = c_img.paragraphs[0]
            p_i.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_i.paragraph_format.space_before = Pt(0)
            p_i.paragraph_format.space_after = Pt(0)
            p_i.add_run().add_picture(str(img_p), width=img_w)

            c_lbl = tbl.cell(1, c_idx)
            set_cell_margins(c_lbl, top=0, bottom=10, left=20, right=20)
            p_l = c_lbl.paragraphs[0]
            p_l.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_l.paragraph_format.space_before = Pt(0)
            p_l.paragraph_format.space_after = Pt(0)
            r_l = p_l.add_run(lbl)
            set_run_serif(r_l, size_pt=(8.5 if span_all else 7.6))
        set_row_cant_split(tbl.rows[0])
        set_row_cant_split(tbl.rows[1])
        primary_el = tbl._tbl
        img_h_in = 1.95 if span_all else 1.15
    else:
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(0 if span_all else 4)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.paragraph_format.keep_with_next = True
        if span_all:
            width_map = {1: 6.15, 2: 5.85, 3: 6.40, 4: 6.38, 5: 6.38, 6: 6.38, 8: 6.38, 9: 6.38, 10: 5.95, 11: 5.75}
            w_in = width_map.get(fig_index, FULL_SPAN_IMG_IN)
        else:
            w_in = SINGLE_COL_IMG_IN
        p_img.add_run().add_picture(str(paths[0]), width=Inches(w_in))
        primary_el = p_img._p
        with Image.open(paths[0]) as im:
            pw, ph = im.size
        img_h_in = w_in * (ph / float(pw))

    cap = fig_tag.find("figcaption")
    cp = None
    cap_h_in = 0.0
    if cap is not None:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        cp.paragraph_format.space_before = Pt(3)
        cp.paragraph_format.space_after = Pt(2 if span_all else 6)
        cp.paragraph_format.line_spacing = 1.15
        append_inline_runs(cp, cap, size_pt=(8.4 if span_all else 8.2))
        cap_lines = max(1, int(math.ceil(len(cap.get_text(" ", strip=True)) / 92.0)))
        cap_h_in = cap_lines * 0.175 + 0.14

    if span_all:
        assert float_state is not None
        body_el = doc.element.body
        body_el.remove(primary_el)
        els = [primary_el]
        if cp is not None:
            cp_el = cp._p
            body_el.remove(cp_el)
            els.append(cp_el)
        est_h_in = img_h_in + cap_h_in + 0.10

        float_state["count"] += 1
        idx = float_state["count"]
        v_align = float_state["v_aligns"].get(f"fig_{fig_index}", "top")
        drawing = make_floating_textbox_drawing(
            els,
            width_in=FULL_SPAN_BOX_IN,
            height_in=est_h_in,
            v_align=v_align,
            doc_pr_id=next_unique_docpr_id(doc),
            name=f"FloatFigure_{fig_index}",
            rel_height=251658240 + idx * 1024,
        )
        place_or_defer_float(anchor_para, drawing, float_state)


# ==============================================================================
# Part 3: Main KHU 2-Column Academic DOCX Builder
# ==============================================================================

def build_docx() -> None:
    render_all_neon_figures()

    soup = BeautifulSoup(HTML_SRC.read_text(encoding="utf-8"), "html.parser")
    paper = soup.find("article", class_="paper")
    assert paper is not None

    doc = Document()

    sec0 = doc.sections[0]
    set_section_a4_margins(sec0)
    set_section_columns(sec0, 1)

    normal = doc.styles["Normal"]
    normal.font.name = FONT_LATIN
    normal.font.size = Pt(9.5)
    normal.font.color.rgb = BLACK
    rPr = normal.element.get_or_add_rPr()
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), FONT_LATIN)
    rFonts.set(qn("w:hAnsi"), FONT_LATIN)
    rFonts.set(qn("w:eastAsia"), FONT_EA)
    rFonts.set(qn("w:cs"), FONT_LATIN)
    rPr.insert(0, rFonts)

    # Page 1 Title Block
    p_kt = doc.add_paragraph()
    p_kt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_kt.paragraph_format.space_before = Pt(12)
    p_kt.paragraph_format.space_after = Pt(14)
    p_kt.paragraph_format.line_spacing = 1.32
    r_kt = p_kt.add_run("고정 월드 모델의 장거리 계획을 위한\n1차 자기회귀 잡음 기반 표본 효율적 교차 엔트로피 최적화")
    set_run_serif(r_kt, size_pt=16.5, bold=True)

    p_ak1 = doc.add_paragraph()
    p_ak1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ak1.paragraph_format.space_before = Pt(0)
    p_ak1.paragraph_format.space_after = Pt(2)
    r_a1 = p_ak1.add_run("[저자명], [지도교수명]")
    set_run_serif(r_a1, size_pt=10.0, bold=True)
    r_dag = p_ak1.add_run("†")
    set_run_serif(r_dag, size_pt=10.0, bold=True, superscript=True)

    p_ak2 = doc.add_paragraph()
    p_ak2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ak2.paragraph_format.space_before = Pt(0)
    p_ak2.paragraph_format.space_after = Pt(2)
    r_a2 = p_ak2.add_run("경희대학교 컴퓨터공학부")
    set_run_serif(r_a2, size_pt=10.0, bold=True)

    p_ak3 = doc.add_paragraph()
    p_ak3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ak3.paragraph_format.space_before = Pt(0)
    p_ak3.paragraph_format.space_after = Pt(16)
    r_a3 = p_ak3.add_run("e-mail : {[Author e-mail]}@khu.ac.kr")
    set_run_serif(r_a3, size_pt=10.0, bold=True, italic=True)

    p_et = doc.add_paragraph()
    p_et.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_et.paragraph_format.space_before = Pt(0)
    p_et.paragraph_format.space_after = Pt(12)
    p_et.paragraph_format.line_spacing = 1.25
    r_et = p_et.add_run("Temporally Correlated AR(1)-Noise Cross-Entropy Method\nfor Sample-Efficient Long-Horizon Planning in Frozen World Models")
    set_run_serif(r_et, size_pt=12.0, bold=True)

    for line, after_pt in [
        ("[Author Name], [Advisor's Name]", 2),
        ("School of Computing", 2),
        ("Kyung Hee University", 14),
    ]:
        p_ae = doc.add_paragraph()
        p_ae.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_ae.paragraph_format.space_before = Pt(0)
        p_ae.paragraph_format.space_after = Pt(after_pt)
        r_ae = p_ae.add_run(line)
        set_run_serif(r_ae, size_pt=10.0, bold=True)

    # Switch ONCE to True Continuous 2-Column Layout (Section 1 only — ZERO intermediate section breaks!)
    switch_columns(doc, 2)

    body = paper.find("div", class_="thesis-body")
    fig_counter = 0
    tbl_counter = 0
    last_body_para = None
    # Alternate top/bottom margin alignments on consecutive wide floats so adjacent floats never crowd
    float_state = {
        "count": 0,
        "tbl_idx": 0,
        "para_float_counts": {},
        "pending": [],
        "v_aligns": {
            "fig_1": "top",
            "fig_2": "bottom",
            "fig_3": "top",
            "fig_4": "top",
            "fig_5": "bottom",
            "tbl_2": "top",
            "fig_6": "bottom",
            "tbl_3": "top",
            "tbl_4": "bottom",
            "fig_8": "top",
            "tbl_5": "bottom",
            "fig_9": "top",
            "tbl_6": "bottom",
            "fig_10": "top",
            "fig_11": "top",
            "fig_12": "bottom",
        },
    }

    for child in body.children:
        if not isinstance(child, Tag):
            continue
        tag = child.name.lower()
        cls = child.get("class") or []

        if tag == "div" and "abstract-heading" in cls:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.keep_with_next = True
            r = p.add_run("Abstract")
            set_run_serif(r, size_pt=11.5, bold=True, italic=True)
            last_body_para = p

        elif tag == "p" and "abstract-text" in cls:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.first_line_indent = Pt(10)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.line_spacing = 1.16
            append_inline_runs(p, child, size_pt=9.0)
            last_body_para = p

        elif tag == "p" and "keywords-text" in cls:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.15
            append_inline_runs(p, child, size_pt=8.7)
            p.add_run().add_break(WD_BREAK.COLUMN)
            last_body_para = p

        elif tag == "h2":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            append_inline_runs(p, child, size_pt=11.5, bold=False)
            last_body_para = p

        elif tag == "h3":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            append_inline_runs(p, child, size_pt=9.8, bold=True)
            last_body_para = p

        elif tag == "div" and "formula" in cls:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.line_spacing = 1.25
            append_inline_runs(p, child, size_pt=9.0)
            last_body_para = p

        elif tag == "p" and "ref-item" in cls:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Pt(18)
            p.paragraph_format.first_line_indent = Pt(-18)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(3.5)
            p.paragraph_format.line_spacing = 1.15
            append_inline_runs(p, child, size_pt=8.6)
            last_body_para = p

        elif tag == "p":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.first_line_indent = Pt(10)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2.5)
            p.paragraph_format.line_spacing = 1.18
            append_inline_runs(p, child, size_pt=9.3)
            flush_pending_float(p, float_state)
            last_body_para = p

        elif tag == "div" and "table-wrap" in cls:
            tbl = child.find("table")
            cap = child.find("div", class_="table-caption")
            if tbl is not None:
                tbl_counter += 1
                float_state["tbl_idx"] = tbl_counter
                add_monochrome_table(
                    doc, tbl, cap,
                    span_all=("span-all" in cls),
                    anchor_para=last_body_para,
                    float_state=float_state,
                )

        elif tag == "figure":
            fig_counter += 1
            add_academic_figure(
                doc, child, fig_counter,
                span_all=("span-all" in cls),
                anchor_para=last_body_para,
                float_state=float_state,
            )

    # Flush any remaining deferred floats onto the last body paragraph
    while float_state["pending"] and last_body_para is not None:
        attach_float_to_paragraph(last_body_para, float_state["pending"].pop(0))

    # Guarantee globally unique sequential wp:docPr IDs across all inline images & floating anchors
    for seq_id, dp in enumerate(doc.element.body.xpath(".//wp:docPr"), start=1):
        dp.set("id", str(seq_id))

    doc.save(str(DOCX_OUT))
    print(f"Saved {DOCX_OUT} ({DOCX_OUT.stat().st_size:,} bytes)")


# ==============================================================================
# Part 4: Strict python-docx Verification
# ==============================================================================

def verify_docx() -> None:
    doc = Document(str(DOCX_OUT))
    body_el = doc.element.body
    ns_map = {"w": NS_W, "wp": NS_WP, "a": NS_A, "pic": NS_PIC, "r": NS_R, "wps": NS_WPS}
    n_paras = len(body_el.xpath(".//w:p"))
    n_tables = len(body_el.xpath(".//w:tbl"))
    n_inlines = len(body_el.xpath(".//wp:inline"))
    n_blips = len(body_el.xpath(".//a:blip"))
    anchors = body_el.xpath(".//wp:anchor")
    n_anchors = len(anchors)
    n_sections = len(doc.sections)

    col_counts = []
    for sec in doc.sections:
        cols = sec._sectPr.find(qn("w:cols"))
        col_counts.append(int(cols.get(qn("w:num"))) if cols is not None and cols.get(qn("w:num")) else 1)

    # CRITICAL (#54): ZERO <w:tbl> elements may live inside <wps:txbx> (macOS Pages/Keynote flattens them!)
    txbx_tables = body_el.findall(f".//{{{NS_WPS}}}txbx//{{{NS_W}}}tbl")
    assert len(txbx_tables) == 0, f"Found {len(txbx_tables)} <w:tbl> inside <wps:txbx> — forbidden for Pages/Keynote!"

    assert n_sections == 2, f"Expected EXACTLY 2 sections (1-col title + unbroken 2-col body), found {n_sections}!"
    assert col_counts == [1, 2], f"Expected col_counts=[1, 2], found {col_counts}!"
    assert n_inlines == 12, f"Expected 12 inline figure images (wp:inline), found {n_inlines}"
    assert n_blips == 18, f"Expected 18 embedded image blips (12 inline figs + 5 300-DPI tables + 1 direct pic:pic Fig 12), found {n_blips}"
    assert n_tables == 2, f"Expected 2 inline native tables (표 1 + 그림 7 layout), found {n_tables}"
    assert n_anchors == 16, f"Expected 16 floating wp:anchor frames (10 wps:txbx wide figs + 5 direct pic:pic tables + 1 direct pic:pic Fig 12), found {n_anchors}"

    # Verify 표 1 (first native table) has explicit <w:tcBorders> on EVERY cell
    tbl1 = doc.tables[0]
    for r in tbl1.rows:
        for c in r.cells:
            tcPr = c._tc.find(qn("w:tcPr"))
            assert tcPr is not None and tcPr.find(qn("w:tcBorders")) is not None, "표 1 cell missing explicit <w:tcBorders>!"

    # Verify globally unique wp:docPr IDs across ALL anchors and inline images (zero Word repair warnings!)
    all_docprs = body_el.xpath(".//wp:docPr")
    all_ids = [dp.get("id") for dp in all_docprs]
    assert len(all_ids) == len(set(all_ids)), f"Duplicate wp:docPr IDs detected: {all_ids}"

    # Verify every a:blip r:embed resolves to a valid relationship in document.part.rels
    valid_rids = set(doc.part.rels.keys())
    for blip in body_el.xpath(".//a:blip"):
        rid = blip.get(f"{{{NS_R}}}embed")
        assert rid in valid_rids, f"Broken image relationship r:embed='{rid}'!"

    # Verify every wp:anchor has wrapTopAndBottom, allowOverlap=0, full-span width (~166mm),
    # and distinguish direct pic:pic table anchors (5) vs wps:txbx figure anchors (10)
    n_direct_pic_anchors = 0
    n_txbx_fig_anchors = 0
    for anc in anchors:
        assert anc.get("allowOverlap") == "0", "Anchor must set allowOverlap='0'!"
        assert anc.find(f"{{{NS_WP}}}wrapTopAndBottom") is not None, "Anchor missing wp:wrapTopAndBottom!"
        ext = anc.find(f"{{{NS_WP}}}extent")
        w_in = int(ext.get("cx")) / float(EMU_PER_IN)
        assert 6.30 <= w_in <= 6.75, f"Floating anchor width out of full-span range: {w_in:.2f} in"

        dp = anc.find(f"{{{NS_WP}}}docPr")
        nm = dp.get("name") if dp is not None else ""
        tc = anc.find(f".//{{{NS_W}}}txbxContent")
        pic = anc.find(f".//{{{NS_PIC}}}pic")
        if nm.startswith("FloatTable_") or nm == "FloatFigure_12":
            assert tc is None, f"{nm} must NOT use <wps:txbx>!"
            assert pic is not None, f"{nm} must embed a direct <pic:pic>!"
            n_direct_pic_anchors += 1
        else:
            assert tc is not None and len(tc) > 0 and tc[-1].tag == qn("w:p"), f"{nm} w:txbxContent must end with w:p!"
            n_txbx_fig_anchors += 1

    assert n_direct_pic_anchors == 6, f"Expected 6 direct pic:pic anchors (표 2~6 + 그림 12), found {n_direct_pic_anchors}"
    assert n_txbx_fig_anchors == 10, f"Expected 10 wide figure anchors, found {n_txbx_fig_anchors}"

    # Verify all text across body paragraphs + floating figure captions + inline tables + table PNG alt-text (wp:docPr/@descr)
    para_text = "\n".join(
        "".join(p.xpath(".//w:t/text()")) for p in body_el.xpath(".//w:p")
    )
    alt_text = "\n".join(
        dp.get("descr") or "" for dp in all_docprs if dp.get("descr")
    )
    all_text = para_text + "\n" + alt_text

    forbidden = [
        "세계모델", "기억 은행", "중간 이정표", "앵커 오차",
        "개발셋", "반사실 분기", "온라인 신호", "닫힌꼴",
        "대리 목표 과최적화", "과최적화", "단기 방향 상쇄", "[표 0]",
        "DINO-WM", "Metro-WM", "TD-MPC2", "가설 H1", "가설 H5",
        "Q. Lempereur", "보폭", "확인 쿼리",
        "전문가 주행 영상", "Observation Bank", "clean 조건", "prefix_a", "prefix_b",
        "조기 절단", "colored_cem_10", "fixed_10", "fixed_30", "random_matched",
        "colored_cem_20", "retrieval_dist", "rel_cost_drop", "mean_shift_5_to_10",
        "elite_std_mean_10", "delta_pred_cost", "delta_exact_subgoal_cost",
        "시간 상관 색잡음 단독 10회 CEM 정책", "고정 10회 반복 기준 정책",
        "고정 30회 반복 기준 정책", "동일 예측량 무작위 연장 대조 정책",
        "1차 자기회귀 시간 상관 색잡음",
        "시간적으로 상관된 잡음을 생성하고", "구조 위에 직접 기반한다",
        "예측 오차(MSE)",
        "사전학습(Pretraining)", "체크포인트(Checkpoint)", "종단 간(End-to-End)",
        "표본 추출(Sampling)", "하이퍼파라미터(Hyperparameter)",
        "계획(Planning)", "일반화(Generalization)", "최적화기(Optimizer)",
        "내비게이션(Navigation)", "가우시안 분포(Gaussian Distribution)",
        "AP-CEM [3]은 고정 월드 모델로",
        "단순 평균과 표준편차", "관측 하위 목표", "단일 하위 목표",
        "단일 관측 하위 목표", "단기 하위 목표", "물리 오차", "모델 예측 오류가 아니라",
        # #42 removals
        "무작위 연장 대조군", "Random-Matched", "Apple M5 Pro",
        "독립 잡음", "혁신항 계수", "대표 짝지은 궤적", "단독 1위",
        "22승 6패", "32승 0패", "31승 0패", "7패 0승", "인과적으로 규명",
    ]
    for bad in forbidden:
        assert bad not in all_text, f"Deprecated/forbidden token '{bad}' found in DOCX!"
    assert not re.search(r"(?<!백)색잡음", all_text), "Standalone '색잡음' found in DOCX!"

    required = [
        "[저자명], [지도교수명]", "경희대학교 컴퓨터공학부", "School of Computing", "Kyung Hee University",
        "과거 전문가 시연 영상(expert demonstration trajectory)",
        "관측 메모리(observation-only memory)",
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
        "AR(1)-CEM", "AP-CEM (10회)", "AP-CEM (30회)",
        "최근접 관측 거리", "예측 비용 감소율",
        "Ha and J. Schmidhuber", "Q. Le Lidec", "D. Scieur", "Y. LeCun", "R. Balestriero",
        "72/72", "24/72", "75.00%", "65.28%", "0.924", "0.801",
        "55.47%", "67.97%", "+12.50%p", "0.0037", "66.72%", "2.27배",
        "42.19%", "40.62%", "90.62%", "+50.00%p", "78.97%", "3.50배",
        "10/10", "93.75%", "100.00%", "96.88%", "22.7%",
    ]
    for tok in required:
        assert tok in all_text, f"Missing required token in DOCX: '{tok}'"

    print(
        f"[PASS] Verified {DOCX_OUT.name}: sections={n_sections} (cols={col_counts}, ZERO mid-doc section breaks!), "
        f"paragraphs={n_paras}, native_tables={n_tables} (txbx_tables=0!), "
        f"embedded_blips={n_blips} (12 figs + 5 300-DPI tables), "
        f"floating_anchors={n_anchors} ({n_direct_pic_anchors} direct pic:pic tables + {n_txbx_fig_anchors} wide figs, "
        f"wrapTopAndBottom, width={FULL_SPAN_BOX_IN:.2f} in / 166mm), "
        f"chars={len(all_text):,}, Q2->Q3->Q1->Q4 unbroken 2-col flow & all #54 checks 100% verified!"
    )


def main() -> None:
    build_docx()
    verify_docx()


if __name__ == "__main__":
    main()
