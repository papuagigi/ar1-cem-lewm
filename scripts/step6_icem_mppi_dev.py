"""Step 6 (Hypothesis 4): Temporally-correlated, elite-preserving, cost-weighted CEM (iCEM-MPPI) on frozen LeWM.

Keeps encoder, predictor, observed target latent state, action bounds, and 5-step replanning 100% IDENTICAL to AP-CEM.
Changes ONLY the CEM optimizer internals (grounded in iCEM [Pinneri et al., CoRL 2020] & TD-MPC2 [Hansen et al., 2024]):
  1. Temporally correlated AR(1) colored noise across the 5 action steps (rho = 0.75) instead of white noise
     -> coherent 5-step pushing motion and ~1.8x wider spatial reach per iteration without changing per-step variance.
  2. Elite retention across iterations (keep top-K=10 elites in next population) -> monotonic best-candidate preservation.
  3. Cost-weighted softmax (MPPI) elite update with momentum smoothing (alpha = 0.7) -> sharper convergence without collapse.
Evaluated at 10 iterations (66.7% fewer predicted blocks than fixed_30) and 15 iterations (50.0% fewer blocks).
"""
import argparse
import csv
import json
import math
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
from anchored_planning.gaussian_cem import BLOCK, SAMPLES, ELITES, SIGMA, STD_FLOOR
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


def sample_ar1_colored_noise(samples, block_steps, action_dim, rho, gen_cpu, device):
    """Sample unit-variance AR(1) temporally correlated Gaussian noise of shape (1, S, 1, block_steps * action_dim)."""
    eps = torch.randn(1, samples, block_steps, action_dim, generator=gen_cpu, dtype=torch.float32)
    if rho <= 0.0:
        return eps.reshape(1, samples, 1, block_steps * action_dim).to(device)
    scale = math.sqrt(1.0 - rho * rho)
    out = torch.empty_like(eps)
    out[:, :, 0, :] = eps[:, :, 0, :]
    for t in range(1, block_steps):
        out[:, :, t, :] = rho * out[:, :, t - 1, :] + scale * eps[:, :, t, :]
    return out.reshape(1, samples, 1, block_steps * action_dim).to(device)


@torch.inference_mode()
def run_icem_mppi_decision(
    native, rgb, current, target, seed_int, prior, eff_prior, norm_bounds, raw_bounds,
    iterations=10, rho=0.75, keep_elites=10, temp_gamma=2.0, alpha=0.8, warm_mean=None,
    pick_best_elite=False, init_sigma=SIGMA,
):
    device = native.device
    gen_cpu = torch.Generator(device="cpu").manual_seed(int(seed_int))
    prior_t = torch.as_tensor(prior, dtype=torch.float32, device=device).reshape(1, 1, BLOCK * native.action_dim).clone()
    lower = torch.as_tensor(np.tile(norm_bounds[0], BLOCK), dtype=torch.float32, device=device)
    upper = torch.as_tensor(np.tile(norm_bounds[1], BLOCK), dtype=torch.float32, device=device)

    def proj(v):
        return torch.minimum(torch.maximum(v, lower), upper)

    if warm_mean is not None:
        mean = proj(warm_mean.to(device).reshape(1, 1, BLOCK * native.action_dim)).clone()
    else:
        mean = prior_t.clone()
    std = torch.full_like(mean, init_sigma)
    pixels = native.pixels(rgb)
    work_blocks = 0

    def score_fn(actions):
        nonlocal work_blocks
        bounded = proj(actions)
        cnt = bounded.shape[1]
        info = dict(
            pixels=pixels[:, None].expand(-1, cnt, -1, -1, -1, -1),
            current_latent=current[:, None, None, :].expand(-1, cnt, -1, -1),
            subgoal_latent=target[:, None, :].expand(-1, cnt, -1),
        )
        work_blocks += cnt
        return native.latent_cost.get_cost(info, bounded), bounded

    kept = None
    best_cand = None
    best_val = float("inf")

    for it in range(iterations):
        noise = sample_ar1_colored_noise(SAMPLES, BLOCK, native.action_dim, rho, gen_cpu, device)
        candidates = noise * std[:, None] + mean[:, None]
        candidates[:, 0] = mean
        if kept is not None and keep_elites > 0:
            k = min(keep_elites, SAMPLES - 1)
            candidates[:, 1 : 1 + k] = kept[:, :k]

        vals, bounded = score_fn(candidates)
        elite_vals, elite_idx = torch.topk(vals, ELITES, dim=1, largest=False, sorted=True)
        elites = bounded[torch.arange(1, device=device)[:, None], elite_idx]
        kept = elites[:, :keep_elites].detach().clone()

        cur_best_v = float(elite_vals[0, 0].item())
        if cur_best_v < best_val:
            best_val = cur_best_v
            best_cand = bounded[0, int(elite_idx[0, 0].item())].detach().clone().reshape(1, 1, -1)

        if temp_gamma > 0.0:
            # Standardized cost-weighted softmax (MPPI) across top-30 elites
            c_min = elite_vals.min(dim=1, keepdim=True).values
            c_std = elite_vals.std(dim=1, keepdim=True).clamp_min(1e-6)
            logits = -temp_gamma * (elite_vals - c_min) / c_std
            w = torch.softmax(logits, dim=1).unsqueeze(-1).unsqueeze(-1)  # (1, E, 1, 1)
            new_mean = (w * elites).sum(dim=1)
            new_var = (w * (elites - new_mean[:, None]).square()).sum(dim=1)
            new_std = new_var.clamp_min(STD_FLOOR * STD_FLOOR).sqrt()
        else:
            new_mean = elites.mean(dim=1)
            new_std = elites.std(dim=1).clamp_min(STD_FLOOR)

        mean = alpha * new_mean + (1.0 - alpha) * mean
        std = (alpha * new_std + (1.0 - alpha) * std).clamp_min(STD_FLOOR)

    cand_final = best_cand if (pick_best_elite and best_cand is not None) else mean
    vals, eff = score_fn(torch.stack((prior_t, cand_final), dim=1))
    imp = bool((vals[0, 1] < vals[0, 0]).item())
    if not imp:
        chosen_raw = eff_prior.copy()
        next_warm = None
    else:
        chosen_norm = eff[:, 1][0, 0].cpu().numpy().reshape(BLOCK, native.action_dim)
        raw = native.scaler.inverse_transform(chosen_norm).astype(np.float32)
        chosen_raw = np.clip(raw, raw_bounds[0], raw_bounds[1]).astype(np.float32)
        # Shift last action forward as warm-start hint if requested
        last_act = eff[:, 1][0, 0].reshape(BLOCK, native.action_dim)[-1:].repeat(BLOCK, 1)
        next_warm = last_act.reshape(1, 1, -1).detach().clone()

    return chosen_raw, work_blocks, next_warm


CONFIGS = {
    # 8 iterations (73.3% compute savings vs fixed_30)
    "icem_mppi_8": dict(iterations=8, rho=0.75, keep_elites=10, temp_gamma=2.0, alpha=0.8, use_warm=False, init_sigma=0.5, topk_anchor=1),
    # 10 iterations (66.7% compute savings vs fixed_30!)
    "icem_mppi_10": dict(iterations=10, rho=0.75, keep_elites=10, temp_gamma=2.0, alpha=0.8, use_warm=False, init_sigma=0.5, topk_anchor=1),
    # 10 iterations + top-4 distance-weighted multi-anchor consensus target (0 extra predictor blocks!)
    "multi_anchor_icem_10": dict(iterations=10, rho=0.75, keep_elites=10, temp_gamma=2.0, alpha=0.8, use_warm=False, init_sigma=0.5, topk_anchor=4),
    # 15 iterations (50.0% compute savings vs fixed_30!)
    "icem_mppi_15": dict(iterations=15, rho=0.75, keep_elites=10, temp_gamma=2.0, alpha=0.8, use_warm=False, init_sigma=0.5, topk_anchor=1),
    # 10 iterations with wider initial std & warm start
    "icem_warm_10": dict(iterations=10, rho=0.75, keep_elites=10, temp_gamma=2.0, alpha=0.8, use_warm=True, init_sigma=0.5, topk_anchor=1),
    # Pure colored noise + wider sigma at 10 iters (ablation)
    "colored_cem_10": dict(iterations=10, rho=0.75, keep_elites=0, temp_gamma=0.0, alpha=1.0, use_warm=False, init_sigma=0.5, topk_anchor=1),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policies", nargs="+", default=["icem_mppi_10", "icem_mppi_15"])
    ap.add_argument("--tag", type=str, default="h4_icem")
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
            cfg = CONFIGS[pol]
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
                warm_mean = None
                success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
                stopped = False
                t_ep = time.perf_counter()
                try:
                    while not success and not stopped and steps_taken < row["budget"]:
                        rgb = np.ascontiguousarray(env.render())
                        cur_retr = encode_retrieval_mps(model, rgb[None], device)
                        rem = max(5, int(row["horizon"]) - steps_taken)
                        support, dists = bank.nearest_topk(cur_retr, goal_retr, rem, 8)
                        cur_score = native.encode_rgb(rgb)
                        tk = int(cfg.get("topk_anchor", 1))
                        if tk <= 1:
                            s1 = int(support[0, 0])
                            tgt_score = get_target_emb(s1 + BLOCK)
                        else:
                            d_k = np.asarray(dists[0, :tk], dtype=np.float32)
                            scale = max(float(np.std(d_k)), 1.0)
                            w_k = np.exp(-(d_k - float(d_k.min())) / scale)
                            w_k = w_k / float(w_k.sum())
                            tgt_list = [get_target_emb(int(support[0, k]) + BLOCK) * float(w_k[k]) for k in range(tk)]
                            tgt_score = torch.stack(tgt_list, dim=0).sum(dim=0)
                        step_seed = base_seed + 100 * (steps_taken // BLOCK)
                        proposed, wb, next_warm = run_icem_mppi_decision(
                            native, rgb, cur_score, tgt_score, step_seed, prior, eff_prior,
                            norm_bounds, raw_bounds,
                            iterations=cfg["iterations"], rho=cfg["rho"],
                            keep_elites=cfg["keep_elites"], temp_gamma=cfg["temp_gamma"],
                            alpha=cfg["alpha"], warm_mean=(warm_mean if cfg["use_warm"] else None),
                            init_sigma=cfg["init_sigma"],
                        )
                        warm_mean = next_warm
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
            vs10 = {
                "both_succ": sum(p_map[k] == 1 and base_10[k] == 1 for k in p_map),
                "pol_only": sum(p_map[k] == 1 and base_10[k] == 0 for k in p_map),
                "fixed10_only": sum(p_map[k] == 0 and base_10[k] == 1 for k in p_map),
                "both_fail": sum(p_map[k] == 0 and base_10[k] == 0 for k in p_map),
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
                "paired_vs_fixed10": vs10,
            }
            all_summaries[pol] = summ
            print(
                f"  [{pol:16s}] {succ_n:2d}/48 ({summ['rate_pct']:5.2f}%, vs30={summ['diff_vs_fixed30_pp']:+5.2f}pp, vs10={summ['diff_vs_fixed10_pp']:+5.2f}pp) | "
                f"blocks={blk_mean:8.1f} (save {blk_save_pct:5.1f}%) | vs30={vs30} | time={summ['total_wall_sec']:.1f}s",
                flush=True,
            )

    (OUT_DIR / f"dev48_summary_{args.tag}.json").write_text(json.dumps(all_summaries, indent=2) + "\n")


if __name__ == "__main__":
    main()
