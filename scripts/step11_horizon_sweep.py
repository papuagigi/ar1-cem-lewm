"""Step 11: Paired Horizon (H, 목표 거리 step) Sweep on Push-T and TwoRoom.

Evaluates `fixed_10`, `colored_cem_10`, and `fixed_30` across 5 horizons on the exact same
held-out episodes (disjoint from bank_train_episodes):
  - Push-T  (n=32 eps with ep_len >= 190): H in [25, 50, 100, 140, 180], budget = 2 * H
  - TwoRoom (n=32 eps with ep_len >= 101): H in [20, 40, 60, 80, 100],  budget = 2 * H

Saves per-episode CSVs and aggregated JSON to results/horizon_sweep/.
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
    WEIGHTS as PUSHT_WEIGHTS,
    DATASET as PUSHT_DATASET,
    CACHE_PATH as PUSHT_CACHE,
    OUT_DIR as DEV_OUT_DIR,
    PROTOCOL,
    SCALERS,
    get_nested_25pct_episodes as get_pusht_25pct,
    encode_retrieval_mps,
)
from step6_icem_mppi_dev import CONFIGS as ICEM_CONFIGS, run_icem_mppi_decision
from step7_final_eval_pusht import run_vanilla_cem_decision
from step8_tworoom_scope_eval import (
    TWOROOM_WEIGHTS,
    TWOROOM_DATASET,
    TWOROOM_CACHE,
    get_tworoom_nested_25pct_episodes,
)

OUT_DIR = Path("results/horizon_sweep")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def run_task_sweep(task: str, horizons: list[int], n_eps: int, policies: list[str], device):
    cfg_colored = ICEM_CONFIGS["colored_cem_10"]
    if task == "pusht":
        weights, dataset, cache_path = PUSHT_WEIGHTS, PUSHT_DATASET, PUSHT_CACHE
        keep_eps = get_pusht_25pct()
    else:
        weights, dataset, cache_path = TWOROOM_WEIGHTS, TWOROOM_DATASET, TWOROOM_CACHE
        keep_eps = get_tworoom_nested_25pct_episodes()

    model = load_model(weights, device)
    ctx = dict(task=task, device=device, model=model)
    native = NativeAdapter(None, ctx, task, {"native_action_stats": SCALERS}, REPO_AP)

    if task == "pusht":
        tmp_env = environments.PushT(resolution=224, render_mode="rgb_array", relative=True)
    else:
        tmp_env = environments._make_env("tworoom")
    raw_bounds = np.stack((tmp_env.action_space.low.copy(), tmp_env.action_space.high.copy())).astype(np.float32)
    tmp_env.close()
    norm_bounds = native.scaler.transform(raw_bounds).astype(np.float32)
    prior = np.zeros((BLOCK, native.action_dim), np.float32)
    raw_prior = native.scaler.inverse_transform(prior).astype(np.float32)
    eff_prior = np.clip(raw_prior, raw_bounds[0], raw_bounds[1]).astype(np.float32)
    if not np.array_equal(eff_prior, raw_prior):
        prior = native.scaler.transform(eff_prior).astype(np.float32)

    max_h = max(horizons)
    summary = {"task": task, "n_eps": n_eps, "horizons": horizons, "results": {}}

    with h5py.File(dataset, "r") as h:
        lengths = np.asarray(h["ep_len"], np.int64)
        offsets = np.asarray(h["ep_offset"], np.int64)
        latents = np.load(cache_path, mmap_mode="r")
        bank = FastObservationBank(dict(lengths=lengths, offsets=offsets), latents, keep_eps, 5, np.ones(3, np.float32), device)
        target_cache = {}

        def get_target_emb(idx):
            idx = int(idx)
            if idx not in target_cache:
                rgb_t = np.ascontiguousarray(h["pixels"][idx])
                target_cache[idx] = native.encode_rgb(rgb_t).detach().cpu()
            return target_cache[idx].to(device)

        rng = np.random.default_rng(20261203 if task == "pusht" else 20261204)
        if task == "pusht":
            splits = json.loads((DEV_OUT_DIR / "dev_eval_splits.json").read_text())
            pool = [ep for ep in splits["eval_reserve_episodes"] if int(lengths[ep]) >= max_h + 10]
            chosen_eps = rng.choice(np.asarray(pool, dtype=np.int64), size=n_eps, replace=False).tolist()
            state_key = "state"
        else:
            tr_train = set(PROTOCOL["bank_train_episodes"]["tworoom"])
            pool = [i for i in range(len(lengths)) if i not in tr_train and int(lengths[i]) >= max_h + 1]
            chosen_eps = rng.choice(np.asarray(pool, dtype=np.int64), size=n_eps, replace=False).tolist()
            state_key = "pos_agent"

        all_ep_rows = []
        for H in horizons:
            budget = 2 * H
            summary["results"][str(H)] = {}
            for pol in policies:
                t_pol = time.perf_counter()
                succ_list, blk_list, wall_list, step_list = [], [], [], []
                for ordinal, ep in enumerate(chosen_eps):
                    ep_off = int(offsets[ep])
                    start_step = 0
                    goal_step = start_step + H
                    g_start = ep_off + start_step
                    g_goal = ep_off + goal_step
                    row = {
                        "ordinal": ordinal,
                        "episode": int(ep),
                        "global_start": g_start,
                        "global_goal": g_goal,
                        "horizon": H,
                        "budget": budget,
                        "environment_seed": (29000000 if task == "pusht" else 29500000) + 1000 * H + ordinal,
                    }
                    states = {
                        g_start: np.asarray(h[state_key][g_start], np.float32),
                        g_goal: np.asarray(h[state_key][g_goal], np.float32),
                    }
                    goal_rgb = np.ascontiguousarray(h["pixels"][g_goal])
                    goal_retr = encode_retrieval_mps(model, goal_rgb[None], device)
                    env, obs, info, true_goal = environments._make_live({"task": task, "arrays": {"states": states}}, row)
                    base_seed = (30000000 if task == "pusht" else 31000000) + 10000 * H + 100 * ordinal
                    steps_taken = 0
                    pred_blocks = 0
                    if task == "pusht":
                        success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
                    else:
                        success = bool(environments._success("tworoom", info, obs, 16.0, true_goal))
                    stopped = False
                    t_ep = time.perf_counter()
                    try:
                        while not success and not stopped and steps_taken < budget:
                            rgb = np.ascontiguousarray(env.render())
                            cur_retr = encode_retrieval_mps(model, rgb[None], device)
                            rem = max(5, H - steps_taken)
                            support, _ = bank.nearest_topk(cur_retr, goal_retr, rem, 8)
                            cur_score = native.encode_rgb(rgb)
                            tgt_score = get_target_emb(int(support[0, 0]) + BLOCK)
                            step_seed = base_seed + (steps_taken // BLOCK)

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

                            pred_blocks += wb
                            for act in proposed_act:
                                obs, _, term, trunc, info = env.step(act.copy())
                                if task == "pusht":
                                    success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
                                else:
                                    success = bool(environments._success("tworoom", info, obs, 16.0, true_goal))
                                stopped = bool((term or trunc) and not success)
                                steps_taken += 1
                                if success or stopped or steps_taken >= budget:
                                    break
                    finally:
                        env.close()

                    ep_sec = round(time.perf_counter() - t_ep, 3)
                    succ_list.append(int(success))
                    blk_list.append(pred_blocks)
                    wall_list.append(ep_sec)
                    step_list.append(steps_taken)
                    all_ep_rows.append({
                        "task": task, "horizon": H, "budget": budget, "policy": pol,
                        "ordinal": ordinal, "episode": int(ep),
                        "success": int(success), "steps": steps_taken,
                        "prediction_blocks": pred_blocks, "elapsed_sec": ep_sec,
                    })
                    target_cache.clear()

                s_n = sum(succ_list)
                rate = round(100.0 * s_n / n_eps, 2)
                m_blk = round(float(np.mean(blk_list)), 1)
                m_wall = round(float(np.mean(wall_list)), 2)
                summary["results"][str(H)][pol] = {
                    "succ": s_n, "n": n_eps, "rate_pct": rate,
                    "mean_blocks": m_blk, "mean_wall_sec": m_wall,
                    "mean_steps": round(float(np.mean(step_list)), 2),
                }
                print(
                    f"[{task:7s} H={H:3d} {pol:14s}] {s_n:2d}/{n_eps} ({rate:5.2f}%) | "
                    f"blocks={m_blk:8.1f} | wall={m_wall:5.2f}s | total={time.perf_counter()-t_pol:.1f}s",
                    flush=True,
                )

        csv_path = OUT_DIR / f"horizon_sweep_{task}.csv"
        with open(csv_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(all_ep_rows[0].keys()))
            w.writeheader()
            w.writerows(all_ep_rows)
        (OUT_DIR / f"horizon_sweep_{task}_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        print(f"Saved {csv_path} & summary JSON.", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", nargs="+", default=["pusht", "tworoom"], choices=["pusht", "tworoom"])
    ap.add_argument("--n-eps", type=int, default=32)
    args = ap.parse_args()

    torch.set_num_threads(4)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    policies = ["fixed_10", "colored_cem_10", "fixed_30"]

    for t in args.tasks:
        horizons = [25, 50, 100, 140, 180] if t == "pusht" else [20, 40, 60, 80, 100]
        run_task_sweep(t, horizons, args.n_eps, policies, device)


if __name__ == "__main__":
    main()
