"""Step 5: Modular 48-episode development-set hypothesis testing loop on Push-T.

Reuses the exact 48 dev episodes (`dev_eval_splits.json`) and FastObservationBank (`cache/pusht_bank_25pct_fp16.npy`),
strictly leaving the 402 final evaluation reserve episodes completely untouched.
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
    make_noise,
)


@torch.inference_mode()
def run_policy_decision(
    native, rgb, current, target, seed_int, prior, eff_prior, norm_bounds, raw_bounds,
    policy_name, retrieval_dist, remaining_horizon, p_ext=None, rng_gate=None, step_idx=0
):
    """Execute one CEM decision under the named policy using only online signals available at decision time."""
    device = native.device
    gen_cpu = torch.Generator(device="cpu").manual_seed(int(seed_int))
    prior_t = torch.as_tensor(prior, dtype=torch.float32, device=device).reshape(1, 1, BLOCK * native.action_dim).clone()
    lower = torch.as_tensor(np.tile(norm_bounds[0], BLOCK), dtype=torch.float32, device=device)
    upper = torch.as_tensor(np.tile(norm_bounds[1], BLOCK), dtype=torch.float32, device=device)

    def proj(v):
        return torch.minimum(torch.maximum(v, lower), upper)

    mean = prior_t.clone()
    std = torch.full_like(mean, SIGMA)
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

    def finalize(m_vec):
        vals, eff = score_fn(torch.stack((prior_t, m_vec), dim=1))
        imp = bool((vals[0, 1] < vals[0, 0]).item())
        if not imp:
            return eff_prior.copy()
        norm = eff[:, 1][0, 0].cpu().numpy().reshape(BLOCK, native.action_dim)
        raw = native.scaler.inverse_transform(norm).astype(np.float32)
        return np.clip(raw, raw_bounds[0], raw_bounds[1]).astype(np.float32)

    extended = False
    mean_5 = None
    mean_10 = None
    cost_5_mean = None
    max_iters = 30
    if policy_name == "fixed_10":
        max_iters = 10
    elif policy_name == "fixed_15":
        max_iters = 15
    elif policy_name == "fixed_20":
        max_iters = 20

    # Trust-region damping variant: damp elite update in iterations 11..30 to prevent proxy over-optimization
    is_damped_30 = (policy_name == "damped_cem_30")
    is_blend_10_30 = (policy_name == "blend_10_30")

    for it in range(max_iters):
        noise = make_noise(SAMPLES, BLOCK * native.action_dim, gen_cpu, device)
        candidates = noise * std[:, None] + mean[:, None]
        candidates[:, 0] = mean
        vals, _ = score_fn(candidates)
        elite_idx = torch.topk(vals, ELITES, dim=1, largest=False).indices
        elites = candidates[torch.arange(1, device=device)[:, None], elite_idx]
        elite_vals = vals[torch.arange(1, device=device)[:, None], elite_idx]

        new_mean = elites.mean(dim=1)
        new_std = elites.std(dim=1).clamp_min(STD_FLOOR)
        if is_damped_30 and it >= 10:
            mean = 0.5 * mean + 0.5 * new_mean
            std = new_std
        else:
            mean = new_mean
            std = new_std

        if it == 4:
            mean_5 = mean.detach().clone()
            cost_5_mean = float(elite_vals.mean().item())
        elif it == 9:
            mean_10 = mean.detach().clone()
            if max_iters == 10:
                return finalize(mean), work_blocks, False

            shift_5_10 = float(torch.norm(mean - mean_5).item())
            e_std_10 = float(std[0, 0].mean().item())
            c10_mean = float(elite_vals.mean().item())

            if policy_name == "gate_trust_stable":
                # H2a: extend to 30 ONLY when retrieved memory is trustworthy (<= Part A q50) AND shift is stable (<= Part A q50)
                if (retrieval_dist <= 35.4912) and (shift_5_10 <= 0.9796):
                    extended = True
                else:
                    return finalize(mean), work_blocks, False
            elif policy_name == "gate_low_shift_q25":
                # H2b: pure sign-flip of H1 — extend to 30 ONLY when mean_shift_5_to_10 <= Part A q25 (0.4761)
                if shift_5_10 <= 0.4761:
                    extended = True
                else:
                    return finalize(mean), work_blocks, False
            elif policy_name == "gate_low_shift_q50":
                # H2c: extend to 30 when mean_shift_5_to_10 <= Part A q50 (0.9796)
                if shift_5_10 <= 0.9796:
                    extended = True
                else:
                    return finalize(mean), work_blocks, False
            elif policy_name == "gate_late_refinement":
                # H3a: extend to 30 ONLY in late fine-alignment stage (remaining_horizon <= 40)
                if remaining_horizon <= 40:
                    extended = True
                else:
                    return finalize(mean), work_blocks, False
            elif policy_name == "gate_goal_window":
                # H3b: extend to 30 ONLY in the goal-approach window (0.7*H <= t <= 1.2*H, i.e., 100 <= t <= 165 for H=140)
                t_env = step_idx * BLOCK
                if (remaining_horizon <= 40) and (t_env <= 165):
                    extended = True
                else:
                    return finalize(mean), work_blocks, False
            elif policy_name == "gate_trust_late":
                # H3b: extend to 30 when trustworthy retrieval (<= 35.4912) AND remaining_horizon <= 60
                if (retrieval_dist <= 35.4912) and (remaining_horizon <= 60):
                    extended = True
                else:
                    return finalize(mean), work_blocks, False
            elif policy_name == "periodic_1in4":
                # Periodic every 4th decision (25% extension rate, deterministic, signal-free)
                if (step_idx % 4) == 0:
                    extended = True
                else:
                    return finalize(mean), work_blocks, False
            elif policy_name == "periodic_1in5":
                if (step_idx % 5) == 0:
                    extended = True
                else:
                    return finalize(mean), work_blocks, False
            elif policy_name.startswith("random_matched"):
                if rng_gate.random() < p_ext:
                    extended = True
                else:
                    return finalize(mean), work_blocks, False
            elif policy_name in ("fixed_30", "damped_cem_30", "blend_10_30"):
                extended = True

    if is_blend_10_30 and mean_10 is not None:
        return finalize(0.5 * mean_10 + 0.5 * mean), work_blocks, extended
    return finalize(mean), work_blocks, extended


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policies", nargs="+", required=True)
    ap.add_argument("--p-ext", type=float, default=None, help="Extension probability if running random_matched")
    ap.add_argument("--tag", type=str, default="h2")
    args = ap.parse_args()

    torch.set_num_threads(4)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    model = load_model(WEIGHTS, device)
    keep_eps = get_nested_25pct_episodes()
    ctx = dict(task="pusht", device=device, model=model)
    native = NativeAdapter(None, ctx, "pusht", {"native_action_stats": SCALERS}, REPO_AP)

    splits = json.loads((OUT_DIR / "dev_eval_splits.json").read_text())
    dev_rows = splits["dev_rows"]  # 48 episodes

    # Load existing fixed_10 and fixed_30 dev baselines for exact paired comparison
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
                rng_gate = np.random.default_rng(26600000 + ordinal) if pol.startswith("random_matched") else None
                steps_taken = 0
                decisions = 0
                ext_decs = 0
                pred_blocks = 0
                success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
                stopped = False
                t_ep = time.perf_counter()
                try:
                    while not success and not stopped and steps_taken < row["budget"]:
                        rgb = np.ascontiguousarray(env.render())
                        cur_retr = encode_retrieval_mps(model, rgb[None], device)
                        rem = max(5, int(row["horizon"]) - steps_taken)
                        support, r_dists = bank.nearest_topk(cur_retr, goal_retr, rem, 8)
                        s1 = int(support[0, 0])
                        r_dist = float(r_dists[0, 0])
                        cur_score = native.encode_rgb(rgb)
                        tgt_score = get_target_emb(s1 + BLOCK)
                        step_seed = base_seed + 100 * (steps_taken // BLOCK)
                        proposed, wb, ext = run_policy_decision(
                            native, rgb, cur_score, tgt_score, step_seed, prior, eff_prior,
                            norm_bounds, raw_bounds, policy_name=pol, retrieval_dist=r_dist,
                            remaining_horizon=rem, p_ext=args.p_ext, rng_gate=rng_gate, step_idx=decisions
                        )
                        decisions += 1
                        ext_decs += int(ext)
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
                    "extended_decisions": ext_decs,
                    "prediction_blocks": pred_blocks,
                    "elapsed_sec": round(time.perf_counter() - t_ep, 3),
                })
                target_cache.clear()

            # Save per-episode CSV
            ep_csv = OUT_DIR / f"dev48_{pol}.csv"
            with open(ep_csv, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(ep_out[0].keys()))
                w.writeheader()
                w.writerows(ep_out)

            succ_n = sum(r["success"] for r in ep_out)
            ext_pct = 100.0 * sum(r["extended_decisions"] for r in ep_out) / max(1, sum(r["decisions"] for r in ep_out))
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
                "n": 48,
                "succ": succ_n,
                "rate_pct": round(100.0 * succ_n / 48.0, 2),
                "diff_vs_fixed30_pp": round(100.0 * (succ_n - 37) / 48.0, 2),
                "diff_vs_fixed10_pp": round(100.0 * (succ_n - 33) / 48.0, 2),
                "ext_rate_pct": round(ext_pct, 2),
                "mean_blocks": round(blk_mean, 1),
                "block_savings_vs_fixed30_pct": round(blk_save_pct, 2),
                "mean_wall_sec": round(wall_mean, 2),
                "total_wall_sec": round(time.perf_counter() - t0, 1),
                "paired_vs_fixed30": vs30,
                "paired_vs_fixed10": vs10,
            }
            all_summaries[pol] = summ
            print(
                f"  [{pol:22s}] {succ_n:2d}/48 ({summ['rate_pct']:5.2f}%, vs30={summ['diff_vs_fixed30_pp']:+5.2f}pp) | "
                f"ext={ext_pct:5.1f}% | blocks={blk_mean:8.1f} (save {blk_save_pct:5.1f}%) | "
                f"vs30={vs30} | time={summ['total_wall_sec']:.1f}s",
                flush=True,
            )

    (OUT_DIR / f"dev48_summary_{args.tag}.json").write_text(json.dumps(all_summaries, indent=2) + "\n")


if __name__ == "__main__":
    main()
