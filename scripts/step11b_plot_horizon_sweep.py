"""Step 11b: Plot paired horizon sweep curves for Push-T (H=25..180) and TwoRoom (H=20..100)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.family"] = ["AppleGothic", "Apple SD Gothic Neo", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

OUT_DIR = Path("results/horizon_sweep")
FIG_PATH = Path("reports/figures/fig5_horizon_sweep.png")


def main():
    ps = json.loads((OUT_DIR / "horizon_sweep_pusht_summary.json").read_text())
    tr = json.loads((OUT_DIR / "horizon_sweep_tworoom_summary.json").read_text())

    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.2), dpi=220)
    styles = {
        "fixed_10": ("고정 10회 (fixed_10)", "#64748b", "o", "--"),
        "fixed_30": ("고정 30회 (fixed_30)", "#1e293b", "D", "-."),
        "colored_cem_10": ("색잡음 10회 (colored_cem_10)", "#2563eb", "*", "-"),
    }

    for col_idx, (data, title_prefix) in enumerate([(ps, "Push-T (물체 밀기, n=32)"), (tr, "TwoRoom (2D 방 통과, n=32)")]):
        hs = data["horizons"]
        res = data["results"]

        # Row 0: Success Rate vs Horizon H
        ax_s = axes[0, col_idx]
        for pol in ["fixed_10", "fixed_30", "colored_cem_10"]:
            lbl, c, m, ls = styles[pol]
            ys = [res[str(h)][pol]["rate_pct"] for h in hs]
            ms = 10 if pol == "colored_cem_10" else 6.5
            lw = 2.4 if pol == "colored_cem_10" else 1.6
            ax_s.plot(hs, ys, label=lbl, color=c, marker=m, markersize=ms, linestyle=ls, linewidth=lw)
            for hx, hy in zip(hs, ys):
                offset = 3.2 if pol == "colored_cem_10" else (-5.5 if pol == "fixed_10" else 1.8)
                ax_s.text(hx, hy + offset, f"{hy:.0f}%", ha="center", va="bottom", fontsize=7.6, color=c, fontweight="bold")
        ax_s.set_title(f"{title_prefix}: 목표 거리(H)별 성공률", fontsize=10.5, fontweight="bold", pad=8)
        ax_s.set_xlabel("목표 거리 H (env step, 예산 = 2H)", fontsize=9.2, fontweight="bold")
        ax_s.set_ylabel("성공률 (%)", fontsize=9.2, fontweight="bold")
        ax_s.set_ylim(0, 112)
        ax_s.set_xticks(hs)
        ax_s.grid(True, linestyle=":", alpha=0.5)
        ax_s.legend(loc="lower left", fontsize=8.2, frameon=True)

        # Row 1: Predicted Action Blocks vs Horizon H
        ax_b = axes[1, col_idx]
        for pol in ["fixed_10", "fixed_30", "colored_cem_10"]:
            lbl, c, m, ls = styles[pol]
            ys = [res[str(h)][pol]["mean_blocks"] / 1000.0 for h in hs]
            ms = 10 if pol == "colored_cem_10" else 6.5
            lw = 2.4 if pol == "colored_cem_10" else 1.6
            ax_b.plot(hs, ys, label=lbl, color=c, marker=m, markersize=ms, linestyle=ls, linewidth=lw)
        ax_b.set_title(f"{title_prefix}: 목표 거리(H)별 평균 예측 action block", fontsize=10.5, fontweight="bold", pad=8)
        ax_b.set_xlabel("목표 거리 H (env step, 예산 = 2H)", fontsize=9.2, fontweight="bold")
        ax_b.set_ylabel("평균 예측 action block 수 (천 개)", fontsize=9.2, fontweight="bold")
        ax_b.set_xticks(hs)
        ax_b.grid(True, linestyle=":", alpha=0.5)
        ax_b.legend(loc="upper left", fontsize=8.2, frameon=True)

    plt.tight_layout(pad=1.6)
    plt.savefig(FIG_PATH, dpi=220)
    plt.close(fig)
    print(f"Saved {FIG_PATH}")


if __name__ == "__main__":
    main()
