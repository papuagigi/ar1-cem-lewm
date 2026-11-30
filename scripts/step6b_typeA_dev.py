"""Step 6b (Type A Search): Closed-Loop Multi-Horizon Retrieval + Colored-Noise CEM on dev48.

Empirical discovery from dev48:
  - colored_cem_10 solves 32/48 episodes before t=140 (vs fixed_30's 27/48),
    but succeeds 0/11 times after t=165 (steps 165..280, 41% of budget!).
  - Root cause: AP-CEM uses an open-loop clock `rem = max(5, H - steps_taken)`, which
    hard-clamps delta=5 for ALL steps t >= 135. When an agent falls behind schedule,
    no demonstration connects (current, goal) in 5 steps, causing permanent stalling.

Tests 3 clean, frozen-model, observation-only Type A hypotheses on dev48 (target: >= 38/48):
  1. adaptive_horizon_late_colored_10 : When rem <= 20, pick delta* in {5, 15, 30, 60, 100}
     minimizing standardized retrieval distance (0 extra predictor blocks).
  2. adaptive_horizon_full_colored_10 : At every step, pick delta* in {rem, 5, 15, 30, 60, 100}
     minimizing standardized retrieval distance (0 extra predictor blocks).
  3. colored_cem_20                   : Pure AR(1) colored noise (rho=0.75, sigma=0.5) at 20 iters
     (33% fewer blocks than fixed_30, testing whether pure colored noise scales past 37/48).
"""
import argparse
import csv
import json
import os
import sys
import time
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
import numpy as np
import torch
from anchored_planning import environments
from anchored_planning.gaussian_cem import BLOCK
from anchored_planning.model import load_model
from anchored_planning.native_adapter import NativeAdapter
from fast_bank import FastObservationBank
from step4_dev_branch_and_signals import (
    WEIGHTS,
    DATASET,
    CACHE_PATH,
    OUT_DIR,
    SCALERS,
    get_nested_25pct_episodes,
    encode_retrieval_mps,
)
from step6_icem_mppi_dev import run_icem_mppi_decision

TYPEA_CONFIGS = {
    "adaptive_horizon_late_colored_10": dict(
        iterations=10, rho=0.75, keep_elites=0, temp_gamma=0.0, alpha=1.0, init_sigma=0.5,
        horizon_mode="late", grid=(5, 15, 30, 60, 100),
    ),
    "adaptive_horizon_full_colored_10": dict(
        iterations=10, rho=0.75, keep_elites=0, temp_gamma=0.0, alpha=1.0, init_sigma=0.5,
        horizon_mode="full", grid=(5, 15, 30, 60, 100),
    ),
    "colored_cem_20": dict(
        iterations=20, rho=0.75, keep_elites=0, temp_gamma=0.0, alpha=1.0, init_sigma=0.5,
        horizon_mode="open_loop", grid=(),
    ),
    "adaptive_horizon_late_colored_20": dict(
        iterations=20, rho=0.75, keep_elites=0, temp_gamma=0.0, alpha=1.0, init_sigma=0.5,
        horizon_mode="late", grid=(5, 15, 30, 60, 100),
    ),
}


def retrieve_anchor(bank, cur_retr, goal_retr, rem, horizon_mode, grid):
    if horizon_mode == "open_loop" or (horizon_mode == "late" and rem > 20):
        support, dists = bank.nearest_topk(cur_retr, goal_retr, rem, 8)
        return int(support[0, 0]), rem, float(dists[0, 0])

    # Multi-horizon closed-loop search over candidate deltas
    candidates = sorted(set([rem] + [int(d) for d in grid]))
    best_s1 = None
    best_d = rem
    best_dist = float("inf")
    for d in candidates:
        support, dists = bank.nearest_topk(cur_retr, goal_retr, d, 1)
        dist_val = float(dists[0, 0])
        if dist_val < best_dist:
            best_dist = dist_val
            best_s1 = int(support[0, 0])
            best_d = d
    return best_s1, best_d, best_dist


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--policies",
        nargs="+",
        default=["adaptive_horizon_late_colored_10", "adaptive_horizon_full_colored_10", "colored_cem_20"],
    )
    ap.add_argument("--tag", type=str, default="h6_typeA")
    args = ap.parse_args()

    torch.set_num_threads(4)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    model = load_model(WEIGHTS, device)
    keep_eps = get_nested_25pct_episodes()
    ctx = dict(task="pusht", device=device, model=model)
    native = NativeAdapter(None, ctx, "pusht", {"native_action_stats": SCALERS}, REPO_AP)

    splits = json.loads((OUT_DIR / "dev_eval_splits.json").read_text())
    dev_rows = splits["dev_rows"]

    base_rows = list(csv.DictReader(open(OUT_DIR / "partC_dev_episodes.csv")))
    base_10 = {int(r["ordinal"]): int(r["success"]) for r in base_rows if r["mode"] == "fixed_10"}
    base_30 = {int(r["ordinal"]): int(r["success"]) for r in base_rows if r["mode"] == "fixed_30"}
    blocks_30_mean = float(np.mean([int(r["prediction_blocks"]) for r in base_rows if r["mode"] == "fixed_30"]))

    tmp_env = environments.PushT(resolution=224, render_mode="rgb_array", relative=True)
    raw_bounds = np.stack((tmp_env.action_space.low.copy(), tmp_env.action_space.high.copy())).astype(np.float32)
    tmp_env.close()
    norm_bounds = native.scaler.transform(raw_bounds).astype(np.float32)
    prior = np.zeros((BLOCK, native.action_dim), np.float32)
    raw_prior = native.scaler.inverse_transform(prior).astype(np.float32)
    eff_prior = np.clip(raw_prior, raw_bounds[0], raw_bounds[1]).astype(np.float32)
    if not np.array_equal(eff_prior, raw_prior):
        prior = native.scaler.transform(eff_prior).astype(np.float32)

    all_summaries = {}
    with h5py.File(DATASET, "r") as h:
        lengths = np.asarray(h["ep_len"], np.int64)
        offsets = np.asarray(h["ep_offset"], np.int64)
        latents = np.load(CACHE_PATH, mmap_mode="r")
        bank = FastObservationBank(dict(lengths=lengths, offsets=offsets), latents, keep_eps, 5, np.ones(3, np.float32), device)
        target_cache = {}

        def get_target_emb(idx):
            idx = int(idx)
            if idx not in target_cache:
                rgb_t = np.ascontiguousarray(h["pixels"][idx])
                target_cache[idx] = native.encode_rgb(rgb_t).detach().cpu()
            return target_cache[idx].to(device)

        for pol in args.policies:
            cfg = TYPEA_CONFIGS[pol]
            t0 = time.perf_counter()
            ep_out = []
            for row in dev_rows:
                ordinal = row["ordinal"]
                states = {
                    int(row["global_start"]): np.asarray(h["state"][int(row["global_start"])], np.float32),
                    int(row["global_goal"]): np.asarray(h["state"][int(row["global_goal"])], np.float32),
                }
                goal_rgb = np.ascontiguousarray(h["pixels"][int(row["global_goal"])])
                goal_retr = encode_retrieval_mps(model, goal_rgb[None], device)
                env, obs, info, true_goal = environments._make_live({"task": "pusht", "arrays": {"states": states}}, row)
                base_seed = 26500000 + 1000 * ordinal
                steps_taken = 0
                decisions = 0
                pred_blocks = 0
                horizon_overrides = 0
                success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
                stopped = False
                t_ep = time.perf_counter()
                try:
                    while not success and not stopped and steps_taken < row["budget"]:
                        rgb = np.ascontiguousarray(env.render())
                        cur_retr = encode_retrieval_mps(model, rgb[None], device)
                        rem = max(5, int(row["horizon"]) - steps_taken)
                        s1, chosen_d, _ = retrieve_anchor(
                            bank, cur_retr, goal_retr, rem, cfg["horizon_mode"], cfg["grid"]
                        )
                        if chosen_d != rem:
                            horizon_overrides += 1
                        cur_score = native.encode_rgb(rgb)
                        tgt_score = get_target_emb(s1 + BLOCK)
                        step_seed = base_seed + 100 * (steps_taken // BLOCK)
                        proposed, wb, _ = run_icem_mppi_decision(
                            native, rgb, cur_score, tgt_score, step_seed, prior, eff_prior,
                            norm_bounds, raw_bounds,
                            iterations=cfg["iterations"], rho=cfg["rho"],
                            keep_elites=cfg["keep_elites"], temp_gamma=cfg["temp_gamma"],
                            alpha=cfg["alpha"], warm_mean=None, init_sigma=cfg["init_sigma"],
                        )
                        decisions += 1
                        pred_blocks += wb
                        for act in proposed:
                            obs, _, term, trunc, info = env.step(act.copy())
                            success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
                            stopped = bool((term or trunc) and not success)
                            steps_taken += 1
                            if success or stopped or steps_taken >= row["budget"]:
                                break
                finally:
                    env.close()

                ep_out.append({
                    "mode": pol,
                    "ordinal": ordinal,
                    "episode": row["episode"],
                    "success": int(success),
                    "steps": steps_taken,
                    "decisions": decisions,
                    "horizon_overrides": horizon_overrides,
                    "prediction_blocks": pred_blocks,
                    "elapsed_sec": round(time.perf_counter() - t_ep, 3),
                })
                target_cache.clear()

            with open(OUT_DIR / f"dev48_{pol}.csv", "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(ep_out[0].keys()))
                w.writeheader()
                w.writerows(ep_out)

            succ_n = sum(r["success"] for r in ep_out)
            blk_mean = float(np.mean([r["prediction_blocks"] for r in ep_out]))
            blk_save_pct = 100.0 * (1.0 - blk_mean / blocks_30_mean)
            wall_mean = float(np.mean([r["elapsed_sec"] for r in ep_out]))
            p_map = {r["ordinal"]: r["success"] for r in ep_out}
            vs30 = {
                "both_succ": sum(p_map[k] == 1 and base_30[k] == 1 for k in p_map),
                "pol_only": sum(p_map[k] == 1 and base_30[k] == 0 for k in p_map),
                "fixed30_only": sum(p_map[k] == 0 and base_30[k] == 1 for k in p_map),
                "both_fail": sum(p_map[k] == 0 and base_30[k] == 0 for k in p_map),
            }
            summ = {
                "policy": pol,
                "config": cfg,
                "n": 48,
                "succ": succ_n,
                "rate_pct": round(100.0 * succ_n / 48.0, 2),
                "diff_vs_fixed30_pp": round(100.0 * (succ_n - 37) / 48.0, 2),
                "diff_vs_fixed10_pp": round(100.0 * (succ_n - 33) / 48.0, 2),
                "mean_blocks": round(blk_mean, 1),
                "block_savings_vs_fixed30_pct": round(blk_save_pct, 2),
                "mean_wall_sec": round(wall_mean, 2),
                "total_wall_sec": round(time.perf_counter() - t0, 1),
                "paired_vs_fixed30": vs30,
            }
            all_summaries[pol] = summ
            print(
                f"  [{pol:32s}] {succ_n:2d}/48 ({summ['rate_pct']:5.2f}%, vs30={summ['diff_vs_fixed30_pp']:+5.2f}pp) | "
                f"blocks={blk_mean:8.1f} (save {blk_save_pct:5.1f}%) | vs30={vs30} | time={summ['total_wall_sec']:.1f}s",
                flush=True,
            )

    (OUT_DIR / f"dev48_summary_{args.tag}.json").write_text(json.dumps(all_summaries, indent=2) + "\n")


if __name__ == "__main__":
    main()
