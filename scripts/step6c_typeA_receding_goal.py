"""Step 6c (Type A Search): Receding-Horizon MPC (exec_steps=3) & True-Goal Regularization on colored_cem_10.

Two clean, frozen-model, literature-grounded interventions targeting Type A (>= 38/48 on dev48):
  1. receding3_colored_10          : Plan 5-step block with colored_cem_10, execute first 3 steps (receding-horizon MPC).
                                     Gives 1.67x faster closed-loop visual feedback during contact while still saving ~45% blocks vs fixed_30.
  2. goal_reg_colored_10           : Add true final-goal latent regularization (lambda_goal * ||z_pred - z_goal||^2) to subgoal cost
                                     with ZERO extra predictor rollouts, directly mitigating Proxy-Target Over-Optimization.
  3. receding3_goal_reg_colored_10 : Combine receding-horizon execution (exec_steps=3) + true-goal regularization.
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
from anchored_planning.gaussian_cem import BLOCK, SAMPLES, ELITES, STD_FLOOR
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
from step6_icem_mppi_dev import sample_ar1_colored_noise


@torch.inference_mode()
def run_colored_cem_goalreg_decision(
    native, rgb, current, subgoal, true_goal_emb, seed_int, prior, eff_prior,
    norm_bounds, raw_bounds, iterations=10, rho=0.75, init_sigma=0.5, lambda_goal=0.0,
):
    device = native.device
    gen_cpu = torch.Generator(device="cpu").manual_seed(int(seed_int))
    prior_t = torch.as_tensor(prior, dtype=torch.float32, device=device).reshape(1, 1, BLOCK * native.action_dim).clone()
    lower = torch.as_tensor(np.tile(norm_bounds[0], BLOCK), dtype=torch.float32, device=device)
    upper = torch.as_tensor(np.tile(norm_bounds[1], BLOCK), dtype=torch.float32, device=device)

    def proj(v):
        return torch.minimum(torch.maximum(v, lower), upper)

    mean = prior_t.clone()
    std = torch.full_like(mean, init_sigma)
    pixels = native.pixels(rgb)
    work_blocks = 0
    official = native.latent_cost.official
    cached_view = native.latent_cost.cached_view

    def score_fn(actions):
        nonlocal work_blocks
        bounded = proj(actions)
        cnt = bounded.shape[1]
        info = dict(
            pixels=pixels[:, None].expand(-1, cnt, -1, -1, -1, -1),
            current_latent=current[:, None, None, :].expand(-1, cnt, -1, -1),
        )
        work_blocks += cnt
        rollout = official.rollout.__func__(cached_view, info, bounded)
        rollout["goal_emb"] = subgoal[:, None, :].expand(-1, cnt, -1)[:, :, None, :]
        cost = official.criterion(rollout)
        if lambda_goal > 0.0 and true_goal_emb is not None:
            rollout["goal_emb"] = true_goal_emb[:, None, :].expand(-1, cnt, -1)[:, :, None, :]
            cost = cost + float(lambda_goal) * official.criterion(rollout)
        return cost, bounded

    for _ in range(iterations):
        noise = sample_ar1_colored_noise(SAMPLES, BLOCK, native.action_dim, rho, gen_cpu, device)
        candidates = noise * std[:, None] + mean[:, None]
        candidates[:, 0] = mean
        vals, bounded = score_fn(candidates)
        _, elite_idx = torch.topk(vals, ELITES, dim=1, largest=False)
        elites = bounded[torch.arange(1, device=device)[:, None], elite_idx]
        mean = elites.mean(dim=1)
        std = elites.std(dim=1).clamp_min(STD_FLOOR)

    vals, eff = score_fn(torch.stack((prior_t, mean), dim=1))
    if not bool((vals[0, 1] < vals[0, 0]).item()):
        return eff_prior.copy(), work_blocks
    chosen_norm = eff[:, 1][0, 0].cpu().numpy().reshape(BLOCK, native.action_dim)
    raw = native.scaler.inverse_transform(chosen_norm).astype(np.float32)
    return np.clip(raw, raw_bounds[0], raw_bounds[1]).astype(np.float32), work_blocks


H7_CONFIGS = {
    "receding3_colored_10": dict(iterations=10, rho=0.75, init_sigma=0.5, exec_steps=3, lam_base=0.0, lam_late=0.0),
    "goal_reg_colored_10": dict(iterations=10, rho=0.75, init_sigma=0.5, exec_steps=5, lam_base=0.10, lam_late=0.35),
    "receding3_goal_reg_colored_10": dict(iterations=10, rho=0.75, init_sigma=0.5, exec_steps=3, lam_base=0.10, lam_late=0.35),
    "receding2_colored_10": dict(iterations=10, rho=0.75, init_sigma=0.5, exec_steps=2, lam_base=0.0, lam_late=0.0),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--policies",
        nargs="+",
        default=["receding3_colored_10", "goal_reg_colored_10", "receding3_goal_reg_colored_10"],
    )
    ap.add_argument("--tag", type=str, default="h7_typeA")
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
            cfg = H7_CONFIGS[pol]
            exec_steps = int(cfg["exec_steps"])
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
                true_goal_emb = native.encode_rgb(goal_rgb)
                env, obs, info, true_goal = environments._make_live({"task": "pusht", "arrays": {"states": states}}, row)
                base_seed = 26500000 + 1000 * ordinal
                steps_taken = 0
                decisions = 0
                pred_blocks = 0
                success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
                stopped = False
                t_ep = time.perf_counter()
                try:
                    while not success and not stopped and steps_taken < row["budget"]:
                        rgb = np.ascontiguousarray(env.render())
                        cur_retr = encode_retrieval_mps(model, rgb[None], device)
                        rem = max(5, int(row["horizon"]) - steps_taken)
                        support, _ = bank.nearest_topk(cur_retr, goal_retr, rem, 8)
                        s1 = int(support[0, 0])
                        cur_score = native.encode_rgb(rgb)
                        tgt_score = get_target_emb(s1 + BLOCK)
                        lam = cfg["lam_late"] if rem <= 25 else cfg["lam_base"]
                        step_seed = base_seed + 100 * decisions
                        proposed, wb = run_colored_cem_goalreg_decision(
                            native, rgb, cur_score, tgt_score, true_goal_emb, step_seed, prior, eff_prior,
                            norm_bounds, raw_bounds,
                            iterations=cfg["iterations"], rho=cfg["rho"],
                            init_sigma=cfg["init_sigma"], lambda_goal=lam,
                        )
                        decisions += 1
                        pred_blocks += wb
                        for act in proposed[:exec_steps]:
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
                "mean_blocks": round(blk_mean, 1),
                "block_savings_vs_fixed30_pct": round(blk_save_pct, 2),
                "mean_wall_sec": round(wall_mean, 2),
                "total_wall_sec": round(time.perf_counter() - t0, 1),
                "paired_vs_fixed30": vs30,
            }
            all_summaries[pol] = summ
            print(
                f"  [{pol:29s}] {succ_n:2d}/48 ({summ['rate_pct']:5.2f}%, vs30={summ['diff_vs_fixed30_pp']:+5.2f}pp) | "
                f"blocks={blk_mean:8.1f} (save {blk_save_pct:5.1f}%) | vs30={vs30} | time={summ['total_wall_sec']:.1f}s",
                flush=True,
            )

    (OUT_DIR / f"dev48_summary_{args.tag}.json").write_text(json.dumps(all_summaries, indent=2) + "\n")


if __name__ == "__main__":
    main()
