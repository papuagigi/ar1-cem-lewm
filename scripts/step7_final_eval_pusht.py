"""Step 7: Preregistered Independent Final Evaluation on 128 untouched Push-T episodes.

Evaluates 4 paired policies on 128 episodes sampled once from eval_reserve_episodes (seed=20261202):
  1. fixed_10       : Vanilla AP-CEM, 10 iterations (exact same-compute baseline)
  2. fixed_30       : Vanilla AP-CEM, 30 iterations (primary reference baseline)
  3. random_matched : Vanilla AP-CEM, random extension p=0.144 (compute-matched control)
  4. proposed       : Locked winning policy from dev48 (e.g., icem_mppi_10 or multi_anchor_icem_10)

Writes preregistration/final_eval_protocol.json BEFORE running any episode,
checkpoints each policy CSV to results/final_eval_pusht/, and computes
paired bootstrap 95% CIs, exact McNemar p-values, block savings, and wall-clock time.
"""
import argparse
import csv
import json
import math
import os
import platform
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
    OUT_DIR as DEV_OUT_DIR,
    SCALERS,
    get_nested_25pct_episodes,
    encode_retrieval_mps,
)
from step6_icem_mppi_dev import CONFIGS as ICEM_CONFIGS, run_icem_mppi_decision

PREREG_DIR = Path("preregistration")
FINAL_DIR = Path("results/final_eval_pusht")


@torch.inference_mode()
def run_vanilla_cem_decision(
    native, rgb, current, target, seed_int, prior, eff_prior, norm_bounds, raw_bounds, iterations
):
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

    for _ in range(iterations):
        noise = torch.randn(1, SAMPLES, 1, BLOCK * native.action_dim, generator=gen_cpu, dtype=torch.float32).to(device)
        candidates = noise * std[:, None] + mean[:, None]
        candidates[:, 0] = mean
        vals, _ = score_fn(candidates)
        _, elite_idx = torch.topk(vals, ELITES, dim=1, largest=False)
        elites = candidates[torch.arange(1, device=device)[:, None], elite_idx]
        mean = elites.mean(dim=1)
        std = elites.std(dim=1).clamp_min(STD_FLOOR)

    vals, eff = score_fn(torch.stack((prior_t, mean), dim=1))
    if not bool((vals[0, 1] < vals[0, 0]).item()):
        return eff_prior.copy(), work_blocks
    chosen_norm = eff[:, 1][0, 0].cpu().numpy().reshape(BLOCK, native.action_dim)
    raw = native.scaler.inverse_transform(chosen_norm).astype(np.float32)
    return np.clip(raw, raw_bounds[0], raw_bounds[1]).astype(np.float32), work_blocks


def exact_mcnemar_p(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = 2.0 * sum(math.comb(n, i) * (0.5 ** n) for i in range(k + 1))
    return min(1.0, float(p))


def paired_bootstrap_ci(a: np.ndarray, b: np.ndarray, n_boot: int = 10000, seed: int = 20261202):
    rng = np.random.default_rng(seed)
    diff = a - b
    n = len(diff)
    idx = rng.integers(0, n, size=(n_boot, n))
    means = diff[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(diff.mean()), float(lo), float(hi)


def build_eval_rows(h5_file, reserve_eps, n_eval: int, seed: int):
    rng = np.random.default_rng(seed)
    chosen = rng.choice(np.asarray(reserve_eps, dtype=np.int64), size=n_eval, replace=False)
    lengths = np.asarray(h5_file["ep_len"], np.int64)
    offsets = np.asarray(h5_file["ep_offset"], np.int64)
    rows = []
    for ordinal, ep in enumerate(chosen.tolist()):
        ep_len = int(lengths[ep])
        ep_off = int(offsets[ep])
        max_start = ep_len - 140 - 1
        start_step = int(rng.integers(0, max(1, min(10, max_start + 1))))
        goal_step = start_step + 140
        rows.append({
            "ordinal": ordinal,
            "episode": int(ep),
            "local_start": start_step,
            "goal_step": goal_step,
            "global_start": int(ep_off + start_step),
            "global_goal": int(ep_off + goal_step),
            "horizon": 140,
            "budget": 280,
            "environment_seed": 27200000 + ordinal,
        })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proposed-policy", type=str, required=True, choices=list(ICEM_CONFIGS.keys()))
    ap.add_argument("--n-eval", type=int, default=128)
    ap.add_argument("--seed", type=int, default=20261202)
    ap.add_argument("--policies", nargs="+", default=["fixed_10", "proposed", "random_matched", "fixed_30"])
    ap.add_argument("--skip-existing", action="store_true")
    args = ap.parse_args()

    PREREG_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(4)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")

    splits = json.loads((DEV_OUT_DIR / "dev_eval_splits.json").read_text())
    reserve_eps = splits["eval_reserve_episodes"]
    prereg_path = PREREG_DIR / "final_eval_protocol.json"

    with h5py.File(DATASET, "r") as h:
        if prereg_path.exists():
            protocol = json.loads(prereg_path.read_text())
            eval_rows = protocol["eval_rows"]
            assert protocol["proposed_policy"] == args.proposed_policy, "Preregistration mismatch!"
        else:
            eval_rows = build_eval_rows(h, reserve_eps, args.n_eval, args.seed)
            protocol = {
                "created_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "task": "pusht",
                "n_eval": args.n_eval,
                "split_seed": args.seed,
                "horizon": 140,
                "action_block": BLOCK,
                "replan_every": BLOCK,
                "budget": 280,
                "memory_fraction": 0.25,
                "proposed_policy": args.proposed_policy,
                "proposed_config": ICEM_CONFIGS[args.proposed_policy],
                "baselines": ["fixed_10", "fixed_30", "random_matched(p=0.144)"],
                "decision_criteria": {
                    "type_A_success_improvement": "proposed_rate >= fixed_30_rate + 2.0pp",
                    "type_B_efficiency_preservation": "proposed_rate >= fixed_30_rate - 2.1pp AND block_savings >= 40% AND proposed_rate >= random_matched_rate AND proposed_rate > fixed_10_rate",
                },
                "hardware": {
                    "platform": platform.platform(),
                    "machine": platform.machine(),
                    "device": str(device),
                    "torch_version": torch.__version__,
                    "torch_num_threads": 4,
                },
                "eval_rows": eval_rows,
            }
            prereg_path.write_text(json.dumps(protocol, indent=2) + "\n")
            print(f"[PREREGISTERED] Locked {args.n_eval} untouched Push-T episodes -> {prereg_path}", flush=True)

        model = load_model(WEIGHTS, device)
        keep_eps = get_nested_25pct_episodes()
        ctx = dict(task="pusht", device=device, model=model)
        native = NativeAdapter(None, ctx, "pusht", {"native_action_stats": SCALERS}, REPO_AP)

        tmp_env = environments.PushT(resolution=224, render_mode="rgb_array", relative=True)
        raw_bounds = np.stack((tmp_env.action_space.low.copy(), tmp_env.action_space.high.copy())).astype(np.float32)
        tmp_env.close()
        norm_bounds = native.scaler.transform(raw_bounds).astype(np.float32)
        prior = np.zeros((BLOCK, native.action_dim), np.float32)
        raw_prior = native.scaler.inverse_transform(prior).astype(np.float32)
        eff_prior = np.clip(raw_prior, raw_bounds[0], raw_bounds[1]).astype(np.float32)
        if not np.array_equal(eff_prior, raw_prior):
            prior = native.scaler.transform(eff_prior).astype(np.float32)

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
            csv_path = FINAL_DIR / f"eval128_{pol}.csv"
            if args.skip_existing and csv_path.exists():
                print(f"[SKIP] {pol} already exists at {csv_path}", flush=True)
                continue

            t_pol = time.perf_counter()
            ep_out = []
            cfg = ICEM_CONFIGS[args.proposed_policy] if pol == "proposed" else None

            for row in eval_rows:
                ordinal = row["ordinal"]
                states = {
                    int(row["global_start"]): np.asarray(h["state"][int(row["global_start"])], np.float32),
                    int(row["global_goal"]): np.asarray(h["state"][int(row["global_goal"])], np.float32),
                }
                goal_rgb = np.ascontiguousarray(h["pixels"][int(row["global_goal"])])
                goal_retr = encode_retrieval_mps(model, goal_rgb[None], device)
                env, obs, info, true_goal = environments._make_live({"task": "pusht", "arrays": {"states": states}}, row)
                base_seed = 27500000 + 1000 * ordinal
                rng_gate = np.random.default_rng(base_seed + 77)
                steps_taken = 0
                decisions = 0
                extended = 0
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
                        step_seed = base_seed + 100 * (steps_taken // BLOCK)

                        if pol == "proposed":
                            tk = int(cfg.get("topk_anchor", 1))
                            if tk <= 1:
                                tgt_score = get_target_emb(int(support[0, 0]) + BLOCK)
                            else:
                                d_k = np.asarray(dists[0, :tk], dtype=np.float32)
                                scale = max(float(np.std(d_k)), 1.0)
                                w_k = np.exp(-(d_k - float(d_k.min())) / scale)
                                w_k = w_k / float(w_k.sum())
                                tgt_score = torch.stack(
                                    [get_target_emb(int(support[0, k]) + BLOCK) * float(w_k[k]) for k in range(tk)],
                                    dim=0,
                                ).sum(dim=0)
                            proposed_act, wb, next_warm = run_icem_mppi_decision(
                                native, rgb, cur_score, tgt_score, step_seed, prior, eff_prior,
                                norm_bounds, raw_bounds,
                                iterations=cfg["iterations"], rho=cfg["rho"],
                                keep_elites=cfg["keep_elites"], temp_gamma=cfg["temp_gamma"],
                                alpha=cfg["alpha"], warm_mean=(warm_mean if cfg["use_warm"] else None),
                                init_sigma=cfg["init_sigma"],
                            )
                            warm_mean = next_warm
                        else:
                            tgt_score = get_target_emb(int(support[0, 0]) + BLOCK)
                            if pol == "fixed_10":
                                iters = 10
                            elif pol == "fixed_30":
                                iters = 30
                            elif pol == "random_matched":
                                ext = bool(rng_gate.random() < 0.144)
                                iters = 30 if ext else 10
                                if ext:
                                    extended += 1
                            else:
                                raise ValueError(pol)
                            proposed_act, wb = run_vanilla_cem_decision(
                                native, rgb, cur_score, tgt_score, step_seed, prior, eff_prior,
                                norm_bounds, raw_bounds, iterations=iters,
                            )

                        decisions += 1
                        pred_blocks += wb
                        for act in proposed_act:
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
                    "policy_name": (args.proposed_policy if pol == "proposed" else pol),
                    "ordinal": ordinal,
                    "episode": row["episode"],
                    "success": int(success),
                    "steps": steps_taken,
                    "decisions": decisions,
                    "extended_decisions": extended,
                    "prediction_blocks": pred_blocks,
                    "elapsed_sec": round(time.perf_counter() - t_ep, 3),
                })
                target_cache.clear()
                if (ordinal + 1) % 32 == 0:
                    s_so_far = sum(r["success"] for r in ep_out)
                    print(
                        f"  [{pol:14s}] {ordinal+1:3d}/{len(eval_rows)} | succ={s_so_far:3d}/{ordinal+1} "
                        f"({100.0*s_so_far/(ordinal+1):5.2f}%) | elapsed={time.perf_counter()-t_pol:.0f}s",
                        flush=True,
                    )

            with open(csv_path, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(ep_out[0].keys()))
                w.writeheader()
                w.writerows(ep_out)

            succ_n = sum(r["success"] for r in ep_out)
            blk_mean = float(np.mean([r["prediction_blocks"] for r in ep_out]))
            wall_mean = float(np.mean([r["elapsed_sec"] for r in ep_out]))
            print(
                f"[DONE {pol:14s}] {succ_n:3d}/{len(eval_rows)} ({100.0*succ_n/len(eval_rows):5.2f}%) | "
                f"mean_blocks={blk_mean:8.1f} | mean_wall={wall_mean:5.2f}s | total={time.perf_counter()-t_pol:.1f}s",
                flush=True,
            )

    # Aggregate paired statistics if all 4 CSVs exist
    all_pols = ["fixed_10", "fixed_30", "random_matched", "proposed"]
    loaded = {}
    for pol in all_pols:
        p = FINAL_DIR / f"eval128_{pol}.csv"
        if p.exists():
            rows = sorted(list(csv.DictReader(open(p))), key=lambda r: int(r["ordinal"]))
            loaded[pol] = rows

    summary = {"proposed_policy": args.proposed_policy, "policies": {}, "paired_comparisons": {}}
    f30_blocks = float(np.mean([int(r["prediction_blocks"]) for r in loaded["fixed_30"]])) if "fixed_30" in loaded else None

    for pol, rows in loaded.items():
        succ = np.array([int(r["success"]) for r in rows], dtype=np.float64)
        blks = np.array([int(r["prediction_blocks"]) for r in rows], dtype=np.float64)
        wall = np.array([float(r["elapsed_sec"]) for r in rows], dtype=np.float64)
        steps = np.array([int(r["steps"]) for r in rows], dtype=np.float64)
        summary["policies"][pol] = {
            "n": len(rows),
            "succ": int(succ.sum()),
            "rate_pct": round(100.0 * float(succ.mean()), 2),
            "mean_blocks": round(float(blks.mean()), 1),
            "median_blocks": round(float(np.median(blks)), 1),
            "block_savings_vs_fixed30_pct": (round(100.0 * (1.0 - float(blks.mean()) / f30_blocks), 2) if f30_blocks else None),
            "mean_wall_sec": round(float(wall.mean()), 2),
            "mean_steps": round(float(steps.mean()), 2),
        }

    pairs = [("proposed", "fixed_10"), ("proposed", "fixed_30"), ("proposed", "random_matched"), ("fixed_30", "fixed_10")]
    for a_name, b_name in pairs:
        if a_name in loaded and b_name in loaded:
            a = np.array([int(r["success"]) for r in loaded[a_name]], dtype=np.float64)
            b = np.array([int(r["success"]) for r in loaded[b_name]], dtype=np.float64)
            mean_d, lo, hi = paired_bootstrap_ci(a, b)
            a_only = int(((a == 1) & (b == 0)).sum())
            b_only = int(((a == 0) & (b == 1)).sum())
            summary["paired_comparisons"][f"{a_name}_vs_{b_name}"] = {
                "diff_pp": round(100.0 * mean_d, 2),
                "ci95_lo_pp": round(100.0 * lo, 2),
                "ci95_hi_pp": round(100.0 * hi, 2),
                "both_succ": int(((a == 1) & (b == 1)).sum()),
                "a_only": a_only,
                "b_only": b_only,
                "both_fail": int(((a == 0) & (b == 0)).sum()),
                "mcnemar_exact_p": round(exact_mcnemar_p(a_only, b_only), 6),
            }

    (FINAL_DIR / "final_eval_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
