"""Step 9b: Render representative paired Push-T trajectories (actual simulator frames) for Fig 4.

Renders two episodes from the preregistered 128-episode Push-T independent evaluation:
  - Case A (Ordinal 105): colored_cem_10 SUCCEEDS in 103 steps while BOTH fixed_10 and fixed_30 FAIL (280 steps).
  - Case B (Ordinal 1):   Shared failure boundary where colored_cem_10, fixed_10, and fixed_30 all FAIL (280 steps).
"""
import json
import os
import sys
import warnings
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("OMP_NUM_THREADS", "4")
warnings.filterwarnings("ignore", message=".*Casting input x to numpy array.*")

REPO_AP = Path("repos/Aim-Short-to-Reach-Far/code/ap").resolve()
sys.path.insert(0, str(REPO_AP))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import hdf5plugin  # noqa: F401
import h5py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from anchored_planning import environments
from anchored_planning.gaussian_cem import BLOCK
from anchored_planning.model import load_model
from anchored_planning.native_adapter import NativeAdapter
from fast_bank import FastObservationBank
from step4_dev_branch_and_signals import (
    WEIGHTS, DATASET, CACHE_PATH, SCALERS, get_nested_25pct_episodes, encode_retrieval_mps
)
from step6_icem_mppi_dev import CONFIGS as ICEM_CONFIGS, run_icem_mppi_decision
from step7_final_eval_pusht import run_vanilla_cem_decision

plt.rcParams["font.family"] = ["AppleGothic", "Apple SD Gothic Neo", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

FIG_DIR = Path("reports/figures")
FIG_DIR.mkdir(parents=True, exist_ok=True)


def run_episode_with_frames(h, model, native, bank, row, pol, prior, eff_prior, norm_bounds, raw_bounds, device):
    ordinal = row["ordinal"]
    states = {
        int(row["global_start"]): np.asarray(h["state"][int(row["global_start"])], np.float32),
        int(row["global_goal"]): np.asarray(h["state"][int(row["global_goal"])], np.float32),
    }
    goal_rgb = np.ascontiguousarray(h["pixels"][int(row["global_goal"])])
    goal_retr = encode_retrieval_mps(model, goal_rgb[None], device)
    env, obs, info, true_goal = environments._make_live({"task": "pusht", "arrays": {"states": states}}, row)
    base_seed = 27500000 + 1000 * ordinal
    cfg = ICEM_CONFIGS["colored_cem_10"]

    steps_taken = 0
    success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
    stopped = False
    frames = {0: np.ascontiguousarray(env.render())}
    try:
        while not success and not stopped and steps_taken < row["budget"]:
            rgb = np.ascontiguousarray(env.render())
            cur_retr = encode_retrieval_mps(model, rgb[None], device)
            rem = max(5, int(row["horizon"]) - steps_taken)
            support, _ = bank.nearest_topk(cur_retr, goal_retr, rem, 8)
            cur_score = native.encode_rgb(rgb)
            tgt_rgb = np.ascontiguousarray(h["pixels"][int(support[0, 0]) + BLOCK])
            tgt_score = native.encode_rgb(tgt_rgb)
            step_seed = base_seed + 100 * (steps_taken // BLOCK)

            if pol == "colored_cem_10":
                proposed, _, _ = run_icem_mppi_decision(
                    native, rgb, cur_score, tgt_score, step_seed, prior, eff_prior,
                    norm_bounds, raw_bounds,
                    iterations=cfg["iterations"], rho=cfg["rho"],
                    keep_elites=cfg["keep_elites"], temp_gamma=cfg["temp_gamma"],
                    alpha=cfg["alpha"], warm_mean=None, init_sigma=cfg["init_sigma"],
                )
            else:
                iters = 10 if pol == "fixed_10" else 30
                proposed, _ = run_vanilla_cem_decision(
                    native, rgb, cur_score, tgt_score, step_seed, prior, eff_prior,
                    norm_bounds, raw_bounds, iterations=iters,
                )

            for act in proposed:
                obs, _, term, trunc, info = env.step(act.copy())
                success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
                stopped = bool((term or trunc) and not success)
                steps_taken += 1
                if steps_taken in (50, 100, 140) or success or stopped or steps_taken >= row["budget"]:
                    frames[steps_taken] = np.ascontiguousarray(env.render())
                if success or stopped or steps_taken >= row["budget"]:
                    break
    finally:
        env.close()
    return frames, goal_rgb, success, steps_taken


def main():
    torch.set_num_threads(4)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    model = load_model(WEIGHTS, device)
    keep_eps = get_nested_25pct_episodes()
    ctx = dict(task="pusht", device=device, model=model)
    native = NativeAdapter(None, ctx, "pusht", {"native_action_stats": SCALERS}, REPO_AP)

    proto = json.loads(Path("preregistration/final_eval_protocol.json").read_text())
    rows_by_ord = {r["ordinal"]: r for r in proto["eval_rows"]}

    tmp_env = environments.PushT(resolution=224, render_mode="rgb_array", relative=True)
    raw_bounds = np.stack((tmp_env.action_space.low.copy(), tmp_env.action_space.high.copy())).astype(np.float32)
    tmp_env.close()
    norm_bounds = native.scaler.transform(raw_bounds).astype(np.float32)
    prior = np.zeros((BLOCK, native.action_dim), np.float32)
    raw_prior = native.scaler.inverse_transform(prior).astype(np.float32)
    eff_prior = np.clip(raw_prior, raw_bounds[0], raw_bounds[1]).astype(np.float32)
    if not np.array_equal(eff_prior, raw_prior):
        prior = native.scaler.transform(eff_prior).astype(np.float32)

    with h5py.File(DATASET, "r") as h:
        lengths = np.asarray(h["ep_len"], np.int64)
        offsets = np.asarray(h["ep_offset"], np.int64)
        latents = np.load(CACHE_PATH, mmap_mode="r")
        bank = FastObservationBank(dict(lengths=lengths, offsets=offsets), latents, keep_eps, 5, np.ones(3, np.float32), device)

        # Case A: Ordinal 105 (colored_cem_10 wins in 103 steps; fixed_10 fails at 280)
        rA = rows_by_ord[105]
        fA_col, goalA, sA_col, stA_col = run_episode_with_frames(h, model, native, bank, rA, "colored_cem_10", prior, eff_prior, norm_bounds, raw_bounds, device)
        fA_f10, _, sA_f10, stA_f10 = run_episode_with_frames(h, model, native, bank, rA, "fixed_10", prior, eff_prior, norm_bounds, raw_bounds, device)

        # Case B: Ordinal 1 (both fail at 280)
        rB = rows_by_ord[1]
        fB_col, goalB, sB_col, stB_col = run_episode_with_frames(h, model, native, bank, rB, "colored_cem_10", prior, eff_prior, norm_bounds, raw_bounds, device)

    fig, axes = plt.subplots(3, 4, figsize=(11.2, 8.6), dpi=200)

    def pick_mid(frames_dict, target_t):
        ks = sorted(frames_dict.keys())
        return min(ks, key=lambda k: abs(k - target_t))

    # Row 0: Case A colored_cem_10 (SUCCESS)
    t_midA_c = pick_mid(fA_col, 50)
    row0 = [
        (fA_col[0], f"시작 (t=0)"),
        (fA_col[t_midA_c], f"중간 (t={t_midA_c})"),
        (fA_col[stA_col], f"종료: 성공 (t={stA_col})"),
        (goalA, "목표 이미지 (Goal)"),
    ]
    # Row 1: Case A fixed_10 (FAIL)
    t_midA_10 = pick_mid(fA_f10, 100)
    row1 = [
        (fA_f10[0], f"시작 (t=0)"),
        (fA_f10[t_midA_10], f"중간 (t={t_midA_10})"),
        (fA_f10[stA_f10], f"종료: 실패 (t={stA_f10})"),
        (goalA, "목표 이미지 (Goal)"),
    ]
    # Row 2: Case B colored_cem_10 (SHARED FAIL)
    t_midB = pick_mid(fB_col, 140)
    row2 = [
        (fB_col[0], f"시작 (t=0)"),
        (fB_col[t_midB], f"중간 (t={t_midB})"),
        (fB_col[stB_col], f"종료: 실패 (t={stB_col})"),
        (goalB, "목표 이미지 (Goal)"),
    ]

    row_titles = [
        f"[사례 A: 성공] 색잡음 10회\n(Ep #{rA['episode']}, Ord 105)",
        f"[사례 A: 실패] 고정 10회\n(Ep #{rA['episode']}, Ord 105)",
        f"[사례 B: 공통 한계]\n(Ep #{rB['episode']}, Ord 1)",
    ]
    row_colors = ["#1d4ed8", "#b91c1c", "#475569"]

    for r_idx, (items, rtitle, rcol) in enumerate(zip([row0, row1, row2], row_titles, row_colors)):
        for c_idx, (img, cap) in enumerate(items):
            ax = axes[r_idx, c_idx]
            ax.imshow(img)
            ax.set_title(cap, fontsize=8.8, fontweight="bold", color=(rcol if c_idx == 2 else "#0f172a"))
            ax.set_xticks([])
            ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_edgecolor(rcol if c_idx == 2 else "#cbd5e1")
                sp.set_linewidth(2.0 if c_idx == 2 else 0.8)
        axes[r_idx, 0].set_ylabel(rtitle.split("—")[0].strip(), fontsize=7.8, fontweight="bold", color=rcol)

    fig.suptitle("Push-T 독립 128개 평가 대표 짝지은 궤적 비교 (실제 시뮬레이터 렌더링)", fontsize=11.5, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    out = FIG_DIR / "fig4_pusht_trajectories.png"
    plt.savefig(out, dpi=200)
    plt.close(fig)
    print(f"Saved {out} | CaseA col={sA_col}({stA_col}), f10={sA_f10}({stA_f10}) | CaseB col={sB_col}({stB_col})")


if __name__ == "__main__":
    main()
