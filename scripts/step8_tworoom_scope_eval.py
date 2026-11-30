"""Step 8: Secondary Scope & Boundary Verification on TwoRoom (64 held-out official confirm episodes).

Applies the EXACT locked Push-T policy `colored_cem_10` (AR(1) rho=0.75, init_sigma=0.5, 10 iters)
with ZERO hyperparameter retuning to TwoRoom (frozen quentinll/lewm-tworooms weights, 25% memory bank),
paired against `fixed_10` and `fixed_30`.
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
from step4_dev_branch_and_signals import PROTOCOL, SCALERS, encode_retrieval_mps
from step6_icem_mppi_dev import CONFIGS as ICEM_CONFIGS, run_icem_mppi_decision
from step7_final_eval_pusht import run_vanilla_cem_decision, exact_mcnemar_p, paired_bootstrap_ci

TWOROOM_WEIGHTS = Path("data_ro/tworoom/weights.pt")
TWOROOM_DATASET = Path("data_ro/tworoom/tworoom.h5")
TWOROOM_CACHE = Path("cache/tworoom_bank_25pct_fp16.npy")
OUT_DIR = Path("results/final_eval_tworoom")


def get_tworoom_nested_25pct_episodes():
    active = np.array(sorted(PROTOCOL["bank_train_episodes"]["tworoom"]), dtype=np.int64)
    ordering = np.random.default_rng(26091600).permutation(active)
    return np.sort(ordering[: int(len(active) * 0.25)])


def build_tworoom_bank_cache(model, device, keep_eps):
    if TWOROOM_CACHE.exists():
        print(f"[CACHE] Reusing existing {TWOROOM_CACHE}", flush=True)
        return
    TWOROOM_CACHE.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    with h5py.File(TWOROOM_DATASET, "r") as h:
        lengths = np.asarray(h["ep_len"], np.int64)
        offsets = np.asarray(h["ep_offset"], np.int64)
        total_rows = int(h["pixels"].shape[0])
        latents = np.zeros((total_rows, 192), dtype=np.float16)
        bs = 256
        encoded = 0
        for idx_i, ep in enumerate(keep_eps):
            off = int(offsets[ep])
            ln = int(lengths[ep])
            imgs = np.asarray(h["pixels"][off : off + ln], dtype=np.uint8)
            for s in range(0, ln, bs):
                emb = encode_retrieval_mps(model, imgs[s : s + bs], device)
                latents[off + s : off + s + len(emb)] = emb.astype(np.float16)
            encoded += ln
            if (idx_i + 1) % 400 == 0 or (idx_i + 1) == len(keep_eps):
                print(
                    f"  [BANK] {idx_i+1}/{len(keep_eps)} eps ({encoded} frames) in {time.perf_counter()-t0:.1f}s",
                    flush=True,
                )
    np.save(TWOROOM_CACHE, latents)
    print(f"[CACHE] Saved {TWOROOM_CACHE} in {time.perf_counter()-t0:.1f}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-eval", type=int, default=64)
    ap.add_argument("--policies", nargs="+", default=["fixed_10", "colored_cem_10", "fixed_30"])
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(4)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")

    model = load_model(TWOROOM_WEIGHTS, device)
    keep_eps = get_tworoom_nested_25pct_episodes()
    build_tworoom_bank_cache(model, device, keep_eps)

    ctx = dict(task="tworoom", device=device, model=model)
    native = NativeAdapter(None, ctx, "tworoom", {"native_action_stats": SCALERS}, REPO_AP)

    tmp_env = environments._make_env("tworoom")
    raw_bounds = np.stack((tmp_env.action_space.low.copy(), tmp_env.action_space.high.copy())).astype(np.float32)
    tmp_env.close()
    norm_bounds = native.scaler.transform(raw_bounds).astype(np.float32)
    prior = np.zeros((BLOCK, native.action_dim), np.float32)
    raw_prior = native.scaler.inverse_transform(prior).astype(np.float32)
    eff_prior = np.clip(raw_prior, raw_bounds[0], raw_bounds[1]).astype(np.float32)
    if not np.array_equal(eff_prior, raw_prior):
        prior = native.scaler.transform(eff_prior).astype(np.float32)

    confirm_rows = PROTOCOL["studies"]["tworoom"]["confirm"][: args.n_eval]
    cfg_colored = ICEM_CONFIGS["colored_cem_10"]

    with h5py.File(TWOROOM_DATASET, "r") as h:
        lengths = np.asarray(h["ep_len"], np.int64)
        offsets = np.asarray(h["ep_offset"], np.int64)
        latents = np.load(TWOROOM_CACHE, mmap_mode="r")
        bank = FastObservationBank(dict(lengths=lengths, offsets=offsets), latents, keep_eps, 5, np.ones(3, np.float32), device)
        target_cache = {}

        def get_target_emb(idx):
            idx = int(idx)
            if idx not in target_cache:
                rgb_t = np.ascontiguousarray(h["pixels"][idx])
                target_cache[idx] = native.encode_rgb(rgb_t).detach().cpu()
            return target_cache[idx].to(device)

        for pol in args.policies:
            t_pol = time.perf_counter()
            ep_out = []
            for ordinal, row in enumerate(confirm_rows):
                horizon = int(row["horizon"])
                budget = 2 * horizon  # 200 env steps (2x horizon, matching Push-T 280 = 2x140)
                states = {
                    int(row["global_start"]): np.asarray(h["pos_agent"][int(row["global_start"])], np.float32),
                    int(row["global_goal"]): np.asarray(h["pos_agent"][int(row["global_goal"])], np.float32),
                }
                goal_rgb = np.ascontiguousarray(h["pixels"][int(row["global_goal"])])
                goal_retr = encode_retrieval_mps(model, goal_rgb[None], device)
                env, obs, info, true_goal = environments._make_live({"task": "tworoom", "arrays": {"states": states}}, row)
                base_seed = 28500000 + 1000 * ordinal
                steps_taken = 0
                decisions = 0
                pred_blocks = 0
                success = bool(environments._success("tworoom", info, obs, 16.0, true_goal))
                stopped = False
                t_ep = time.perf_counter()
                try:
                    while not success and not stopped and steps_taken < budget:
                        rgb = np.ascontiguousarray(env.render())
                        cur_retr = encode_retrieval_mps(model, rgb[None], device)
                        rem = max(5, horizon - steps_taken)
                        support, _ = bank.nearest_topk(cur_retr, goal_retr, rem, 8)
                        cur_score = native.encode_rgb(rgb)
                        tgt_score = get_target_emb(int(support[0, 0]) + BLOCK)
                        step_seed = base_seed + 100 * (steps_taken // BLOCK)

                        if pol == "colored_cem_10":
                            proposed_act, wb, _ = run_icem_mppi_decision(
                                native, rgb, cur_score, tgt_score, step_seed, prior, eff_prior,
                                norm_bounds, raw_bounds,
                                iterations=cfg_colored["iterations"], rho=cfg_colored["rho"],
                                keep_elites=cfg_colored["keep_elites"], temp_gamma=cfg_colored["temp_gamma"],
                                alpha=cfg_colored["alpha"], warm_mean=None, init_sigma=cfg_colored["init_sigma"],
                            )
                        else:
                            iters = 10 if pol == "fixed_10" else 30
                            proposed_act, wb = run_vanilla_cem_decision(
                                native, rgb, cur_score, tgt_score, step_seed, prior, eff_prior,
                                norm_bounds, raw_bounds, iterations=iters,
                            )

                        decisions += 1
                        pred_blocks += wb
                        for act in proposed_act:
                            obs, _, term, trunc, info = env.step(act.copy())
                            success = bool(environments._success("tworoom", info, obs, 16.0, true_goal))
                            stopped = bool((term or trunc) and not success)
                            steps_taken += 1
                            if success or stopped or steps_taken >= budget:
                                break
                finally:
                    env.close()

                ep_out.append({
                    "mode": pol,
                    "ordinal": ordinal,
                    "episode": int(row["episode"]),
                    "record_id": row["record_id"],
                    "success": int(success),
                    "steps": steps_taken,
                    "decisions": decisions,
                    "prediction_blocks": pred_blocks,
                    "elapsed_sec": round(time.perf_counter() - t_ep, 3),
                })
                target_cache.clear()
                if (ordinal + 1) % 16 == 0:
                    s_so = sum(r["success"] for r in ep_out)
                    print(
                        f"  [TwoRoom {pol:14s}] {ordinal+1:2d}/{len(confirm_rows)} | succ={s_so:2d}/{ordinal+1} "
                        f"({100.0*s_so/(ordinal+1):5.2f}%) | elapsed={time.perf_counter()-t_pol:.0f}s",
                        flush=True,
                    )

            with open(OUT_DIR / f"tworoom_{pol}.csv", "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(ep_out[0].keys()))
                w.writeheader()
                w.writerows(ep_out)

    loaded = {}
    for pol in args.policies:
        p = OUT_DIR / f"tworoom_{pol}.csv"
        if p.exists():
            loaded[pol] = sorted(list(csv.DictReader(open(p))), key=lambda r: int(r["ordinal"]))

    summary = {"task": "tworoom", "n_eval": args.n_eval, "policies": {}, "paired_comparisons": {}}
    f30_blks = float(np.mean([int(r["prediction_blocks"]) for r in loaded["fixed_30"]])) if "fixed_30" in loaded else None
    for pol, rows in loaded.items():
        succ = np.array([int(r["success"]) for r in rows], dtype=np.float64)
        blks = np.array([int(r["prediction_blocks"]) for r in rows], dtype=np.float64)
        wall = np.array([float(r["elapsed_sec"]) for r in rows], dtype=np.float64)
        summary["policies"][pol] = {
            "n": len(rows),
            "succ": int(succ.sum()),
            "rate_pct": round(100.0 * float(succ.mean()), 2),
            "mean_blocks": round(float(blks.mean()), 1),
            "block_savings_vs_fixed30_pct": (round(100.0 * (1.0 - float(blks.mean()) / f30_blks), 2) if f30_blks else None),
            "mean_wall_sec": round(float(wall.mean()), 2),
        }

    for a_name, b_name in [("colored_cem_10", "fixed_10"), ("colored_cem_10", "fixed_30"), ("fixed_30", "fixed_10")]:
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

    (OUT_DIR / "tworoom_scope_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
