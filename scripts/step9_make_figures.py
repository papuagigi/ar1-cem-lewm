"""Step 9: Generate publication-grade figures (PNG 220 DPI) for the graduation thesis."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.family"] = ["AppleGothic", "Apple SD Gothic Neo", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

FIG_DIR = Path("reports/figures")
FIG_DIR.mkdir(parents=True, exist_ok=True)


def make_fig1_causal_and_signals():
    part_ab = json.loads(Path("results/dev_diagnosis/partAB_diagnosis_summary.json").read_text())
    auroc = part_ab["online_signals"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=220)

    # Panel A: Dev48 Inverted-U & Gating Comparison
    labels_a = [
        "고정 10회\n(fixed_10)",
        "고정 30회\n(fixed_30)",
        "무작위 연장\n(random)",
        "H1 게이팅\n(고이동)",
        "H2b 반전\n(저이동)",
        "색잡음 10회\n(colored_10)",
        "iCEM 15회\n(icem_15)",
        "색잡음 20회\n(colored_20)",
    ]
    rates_a = [68.75, 77.08, 75.00, 64.58, 70.83, 77.08, 66.67, 62.50]
    colors_a = ["#94a3b8", "#334155", "#64748b", "#ef4444", "#f97316", "#2563eb", "#dc2626", "#991b1b"]

    x = np.arange(len(labels_a))
    bars = ax1.bar(x, rates_a, color=colors_a, width=0.60, edgecolor="#1e293b", linewidth=0.7)
    ax1.axhline(77.08, color="#334155", linestyle="--", linewidth=1.0, alpha=0.7, label="고정 30회 기준선 (77.08%)")
    ax1.set_ylim(50, 86)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels_a, fontsize=7.6)
    ax1.set_ylabel("개발셋 성공률 (%, n=48 episode)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) 개발셋(n=48) 가설 탐색 및 과최적화 역-U자 곡선", fontsize=10.5, fontweight="bold", pad=10)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    for b, v in zip(bars, rates_a):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.9, f"{v:.1f}%", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax1.legend(loc="upper right", fontsize=8.0, frameon=True)

    # Panel B: Online Signal Double Dissociation (Part B, n=72)
    sig_keys = ["retrieval_dist", "rel_cost_drop_5_to_10", "mean_shift_5_to_10", "elite_std_mean_10"]
    sig_names = [
        "기억 검색 거리\n(retrieval_dist)",
        "비용 감소율\n(rel_cost_drop)",
        "행동 이동 거리\n(mean_shift)",
        "엘리트 표준편차\n(elite_std)",
    ]
    hard_vals = [auroc[k]["auroc_state_is_hard_both_fail"] for k in sig_keys]
    gain_vals = [auroc[k]["auroc_exact_1block_improved"] for k in sig_keys]

    x2 = np.arange(len(sig_keys))
    w = 0.34
    b1 = ax2.bar(x2 - w / 2, hard_vals, width=w, color="#475569", edgecolor="#0f172a", linewidth=0.7, label="상태 난이도 예측 (both_fail AUROC)")
    b2 = ax2.bar(x2 + w / 2, gain_vals, width=w, color="#0284c7", edgecolor="#0f172a", linewidth=0.7, label="1-block 개선 예측 (1-block gain AUROC)")
    ax2.axhline(0.5, color="#94a3b8", linestyle="--", linewidth=0.9, label="무작위 기준 (0.50)")
    ax2.set_ylim(0.35, 1.05)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(sig_names, fontsize=8.5)
    ax2.set_ylabel("AUROC (n=72 분기 상태)", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) 10회 시점 온라인 신호의 이중 해리 (Double Dissociation)", fontsize=10.5, fontweight="bold", pad=10)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    for b, v in zip(b1, hard_vals):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    for b, v in zip(b2, gain_vals):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax2.legend(loc="lower right", fontsize=8.0, frameon=True)

    plt.tight_layout(pad=1.5)
    out = FIG_DIR / "fig1_causal_and_signals.png"
    plt.savefig(out, dpi=220)
    plt.close(fig)
    print(f"Saved {out}")


def make_fig2_pusht_128_main():
    s = json.loads(Path("results/final_eval_pusht/final_eval_summary.json").read_text())
    pols = s["policies"]
    p_comp = s["paired_comparisons"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=220)

    order = ["fixed_10", "random_matched", "fixed_30", "proposed"]
    names = [
        "고정 10회 반복\n(fixed_10)",
        "무작위 연장 대조\n(random_matched)",
        "고정 30회 반복\n(fixed_30)",
        "색잡음 10회 (제안)\n(colored_cem_10)",
    ]
    rates = [pols[k]["rate_pct"] for k in order]
    succs = [pols[k]["succ"] for k in order]
    blks = [pols[k]["mean_blocks"] / 1000.0 for k in order]
    colors = ["#94a3b8", "#64748b", "#334155", "#2563eb"]

    # Wilson 95% CI half-width for visual error bars
    n = 128.0
    z = 1.96
    err_lo, err_hi = [], []
    for r in rates:
        p = r / 100.0
        denom = 1 + z * z / n
        center = (p + z * z / (2 * n)) / denom
        half = (z * np.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / denom
        err_lo.append(max(0.0, r - (center - half) * 100.0))
        err_hi.append(max(0.0, (center + half) * 100.0 - r))

    x = np.arange(len(order))
    bars = ax1.bar(x, rates, yerr=[err_lo, err_hi], capsize=4, color=colors, width=0.56, edgecolor="#0f172a", linewidth=0.8)
    ax1.set_ylim(38, 92)
    ax1.set_xticks(x)
    ax1.set_xticklabels(names, fontsize=8.8)
    ax1.set_ylabel("성공률 (%, n=128 독립 episode)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) Push-T 독립 128개 episode 성공률 비교 (95% Wilson CI)", fontsize=10.5, fontweight="bold", pad=10)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    for b, r, sc in zip(bars, rates, succs):
        ax1.text(b.get_x() + b.get_width() / 2, r + 9.2, f"{r:.2f}%\n({sc}/128)", ha="center", va="bottom", fontsize=8.2, fontweight="bold")

    # Significance bracket between fixed_10 (x=0) and proposed (x=3)
    y_br = 85.5
    ax1.plot([0, 0, 3, 3], [y_br - 1.4, y_br, y_br, y_br - 1.4], color="#1d4ed8", linewidth=1.3)
    pval = p_comp["proposed_vs_fixed_10"]["mcnemar_exact_p"]
    ax1.text(1.5, y_br + 0.8, f"+12.50%p (McNemar p = {pval:.4f})", ha="center", va="bottom", fontsize=8.5, color="#1d4ed8", fontweight="bold")

    # Panel B: Compute-Success Pareto Frontier
    markers = ["o", "s", "D", "*"]
    sizes = [110, 110, 120, 260]
    for i, k in enumerate(order):
        ax2.scatter(blks[i], rates[i], s=sizes[i], c=colors[i], marker=markers[i], edgecolors="#0f172a", linewidths=0.9, zorder=5)

    ax2.annotate(
        "색잡음 10회 (제안)\n67.97% | 110.6k blocks\n(-66.7% 계산 절감, 2.27× 가속)",
        xy=(blks[3], rates[3]), xytext=(145, 72.0),
        arrowprops=dict(arrowstyle="->", color="#2563eb", lw=1.4),
        fontsize=8.5, fontweight="bold", color="#1e3a8a",
        bbox=dict(boxstyle="round,pad=0.35", fc="#eff6ff", ec="#2563eb", lw=0.9),
    )
    ax2.annotate("고정 30회\n67.97% | 332.3k", xy=(blks[2], rates[2]), xytext=(275, 62.5),
                 arrowprops=dict(arrowstyle="->", color="#334155", lw=1.1), fontsize=8.2, color="#1e293b")
    ax2.annotate("무작위 연장\n60.94% | 152.2k", xy=(blks[1], rates[1]), xytext=(170, 57.5),
                 arrowprops=dict(arrowstyle="->", color="#64748b", lw=1.0), fontsize=8.0, color="#334155")
    ax2.annotate("고정 10회\n55.47% | 122.4k", xy=(blks[0], rates[0]), xytext=(135, 52.0),
                 arrowprops=dict(arrowstyle="->", color="#64748b", lw=1.0), fontsize=8.0, color="#334155")

    ax2.axhline(67.97, color="#94a3b8", linestyle="--", linewidth=0.9, alpha=0.7)
    ax2.set_xlim(80, 365)
    ax2.set_ylim(50, 77)
    ax2.set_xlabel("평균 예측 action block 수 (천 개, 낮을수록 효율적)", fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("성공률 (%, 높을수록 우수)", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) 계산량–성공률 파레토 전선 (Push-T, n=128)", fontsize=10.5, fontweight="bold", pad=10)
    ax2.grid(True, linestyle=":", alpha=0.5)

    plt.tight_layout(pad=1.5)
    out = FIG_DIR / "fig2_pusht_128_main.png"
    plt.savefig(out, dpi=220)
    plt.close(fig)
    print(f"Saved {out}")


def make_fig3_tworoom_scope():
    tr_path = Path("results/final_eval_tworoom/tworoom_scope_summary.json")
    if not tr_path.exists():
        print("TwoRoom summary not ready yet; skipping fig3.")
        return
    ps = json.loads(Path("results/final_eval_pusht/final_eval_summary.json").read_text())["policies"]
    tr = json.loads(tr_path.read_text())["policies"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.5), dpi=220)

    tasks = ["Push-T\n(물체 밀기, n=128)", "TwoRoom\n(2D 방 통과, n=64)"]
    x = np.arange(len(tasks))
    w = 0.25

    r10 = [ps["fixed_10"]["rate_pct"], tr["fixed_10"]["rate_pct"]]
    rcol = [ps["proposed"]["rate_pct"], tr["colored_cem_10"]["rate_pct"]]
    r30 = [ps["fixed_30"]["rate_pct"], tr["fixed_30"]["rate_pct"]]

    b1 = ax1.bar(x - w, r10, width=w, color="#94a3b8", edgecolor="#0f172a", label="고정 10회 (fixed_10)")
    b2 = ax1.bar(x, rcol, width=w, color="#2563eb", edgecolor="#0f172a", label="색잡음 10회 (colored_cem_10)")
    b3 = ax1.bar(x + w, r30, width=w, color="#334155", edgecolor="#0f172a", label="고정 30회 (fixed_30)")
    ax1.set_ylim(0, 114)
    ax1.set_xticks(x)
    ax1.set_xticklabels(tasks, fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("성공률 (%)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) 과제 간 성공률 일반화 및 적용 범위 비교", fontsize=10.5, fontweight="bold", pad=10)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    for bars in (b1, b2, b3):
        for b in bars:
            v = b.get_height()
            ax1.text(b.get_x() + b.get_width() / 2, v + 1.8, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.4, fontweight="bold")
    ax1.legend(loc="upper left", fontsize=8.2, frameon=True)

    # Panel B: Compute (Mean Predicted Action Blocks in thousands)
    k10 = [ps["fixed_10"]["mean_blocks"] / 1000.0, tr["fixed_10"]["mean_blocks"] / 1000.0]
    kcol = [ps["proposed"]["mean_blocks"] / 1000.0, tr["colored_cem_10"]["mean_blocks"] / 1000.0]
    k30 = [ps["fixed_30"]["mean_blocks"] / 1000.0, tr["fixed_30"]["mean_blocks"] / 1000.0]

    b1 = ax2.bar(x - w, k10, width=w, color="#94a3b8", edgecolor="#0f172a", label="고정 10회 (fixed_10)")
    b2 = ax2.bar(x, kcol, width=w, color="#2563eb", edgecolor="#0f172a", label="색잡음 10회 (colored_cem_10)")
    b3 = ax2.bar(x + w, k30, width=w, color="#334155", edgecolor="#0f172a", label="고정 30회 (fixed_30)")
    ax2.set_ylim(0, max(k30) * 1.18)
    ax2.set_xticks(x)
    ax2.set_xticklabels(tasks, fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("평균 예측 action block 수 (천 개)", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) 과제 간 예측 계산량 절감 비교", fontsize=10.5, fontweight="bold", pad=10)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    for bars in (b1, b2, b3):
        for b in bars:
            v = b.get_height()
            ax2.text(b.get_x() + b.get_width() / 2, v + 4.0, f"{v:.1f}k", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
    ax2.legend(loc="upper right", fontsize=8.2)

    plt.tight_layout(pad=1.5)
    out = FIG_DIR / "fig3_tworoom_scope.png"
    plt.savefig(out, dpi=220)
    plt.close(fig)
    print(f"Saved {out}")


if __name__ == "__main__":
    make_fig1_causal_and_signals()
    make_fig2_pusht_128_main()
    make_fig3_tworoom_scope()
