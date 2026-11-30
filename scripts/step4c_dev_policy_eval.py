"""Step 4-C: Full-episode development comparison of Fixed-10, Fixed-30, Signal-Gated (10->30), and Compute-Matched Random.

Runs on the 48 unused held-out dev episodes (32 used in Part A/B + 16 untouched dev-holdout episodes),
strictly separate from the 402 untouched final evaluation reserve episodes.
"""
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
    run_cem_policy_step,
)


def main():
    torch.set_num_threads(4)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    model = load_model(WEIGHTS, device)
    keep_eps = get_nested_25pct_episodes()
    ctx = dict(task="pusht", device=device, model=model)
    native = NativeAdapter(None, ctx, "pusht", {"native_action_stats": SCALERS}, REPO_AP)

    splits = json.loads((OUT_DIR / "dev_eval_splits.json").read_text())
    dev_rows = splits["dev_rows"]  # 48 episodes
    partAB = json.loads((OUT_DIR / "partAB_diagnosis_summary.json").read_text())
    sig_table = partAB["online_signals"]

    # Best convergence signal from Part A/B among implemented online gates
    best_sig = "mean_shift_5_to_10"
    tau_q75 = float(sig_table[best_sig]["q75"])  # 1.6254

    tmp_env = environments.PushT(resolution=224, render_mode="rgb_array", relative=True)
    raw_bounds = np.stack((tmp_env.action_space.low.copy(), tmp_env.action_space.high.copy())).astype(np.float32)
    tmp_env.close()
    norm_bounds = native.scaler.transform(raw_bounds).astype(np.float32)
    prior = np.zeros((BLOCK, native.action_dim), np.float32)
    raw_prior = native.scaler.inverse_transform(prior).astype(np.float32)
    eff_prior = np.clip(raw_prior, raw_bounds[0], raw_bounds[1]).astype(np.float32)
    if not np.array_equal(eff_prior, raw_prior):
        prior = native.scaler.transform(eff_prior).astype(np.float32)

    print(f"=== PART C: 48 Dev Episodes | gate={best_sig} > {tau_q75} ===", flush=True)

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

        def eval_mode(mode_name, p_ext=None):
            rows_out = []
            t0 = time.perf_counter()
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
                rng_gate = np.random.default_rng(26600000 + ordinal) if mode_name == "random_matched" else None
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
                        support, _ = bank.nearest_topk(cur_retr, goal_retr, rem, 8)
                        s1 = int(support[0, 0])
                        cur_score = native.encode_rgb(rgb)
                        tgt_score = get_target_emb(s1 + BLOCK)
                        step_seed = base_seed + 100 * (steps_taken // BLOCK)
                        proposed, wb, ext = run_cem_policy_step(
                            native, rgb, cur_score, tgt_score, step_seed, prior, eff_prior,
                            norm_bounds, raw_bounds, mode=mode_name, threshold=tau_q75,
                            p_ext=p_ext, rng_gate=rng_gate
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
                rows_out.append({
                    "mode": mode_name,
                    "ordinal": ordinal,
                    "episode": row["episode"],
                    "dev_subset": "dev_branch_0_23" if ordinal < 24 else "dev_unseen_24_47",
                    "success": int(success),
                    "steps": steps_taken,
                    "decisions": decisions,
                    "extended_decisions": ext_decs,
                    "prediction_blocks": pred_blocks,
                    "elapsed_sec": round(time.perf_counter() - t_ep, 3),
                })
                target_cache.clear()
            succ_tot = sum(r["success"] for r in rows_out)
            ext_tot = sum(r["extended_decisions"] for r in rows_out)
            dec_tot = sum(r["decisions"] for r in rows_out)
            blk_mean = sum(r["prediction_blocks"] for r in rows_out) / len(rows_out)
            print(
                f"  {mode_name:24s}: {succ_tot:2d}/48 ({100*succ_tot/48:5.2f}%) | "
                f"ext={100*ext_tot/max(1,dec_tot):5.1f}% | blocks={blk_mean:8.1f} | "
                f"time={time.perf_counter()-t0:.1f}s",
                flush=True,
            )
            return rows_out

        gate_name = f"gate_{best_sig}"
        all_rows = []
        all_rows.extend(eval_mode("fixed_10"))
        all_rows.extend(eval_mode("fixed_30"))
        gate_rows = eval_mode(gate_name)
        all_rows.extend(gate_rows)
        p_ext_emp = sum(r["extended_decisions"] for r in gate_rows) / max(1, sum(r["decisions"] for r in gate_rows))
        all_rows.extend(eval_mode("random_matched", p_ext=p_ext_emp))

    with open(OUT_DIR / "partC_dev_episodes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)

    def summarize_subset(sub_rows):
        modes = {}
        for m in ("fixed_10", "fixed_30", gate_name, "random_matched"):
            rm = [r for r in sub_rows if r["mode"] == m]
            n = len(rm)
            s = sum(r["success"] for r in rm)
            modes[m] = {
                "n": n,
                "succ": s,
                "rate_pct": round(100.0 * s / n, 2),
                "mean_blocks": round(sum(r["prediction_blocks"] for r in rm) / n, 1),
                "ext_rate_pct": round(100.0 * sum(r["extended_decisions"] for r in rm) / max(1, sum(r["decisions"] for r in rm)), 2),
                "mean_wall_sec": round(sum(r["elapsed_sec"] for r in rm) / n, 2),
            }
        def pair(ma, mb):
            ra = {r["ordinal"]: r["success"] for r in sub_rows if r["mode"] == ma}
            rb = {r["ordinal"]: r["success"] for r in sub_rows if r["mode"] == mb}
            return {
                "both_succ": sum(ra[k] == 1 and rb[k] == 1 for k in ra),
                f"{ma}_only": sum(ra[k] == 1 and rb[k] == 0 for k in ra),
                f"{mb}_only": sum(ra[k] == 0 and rb[k] == 1 for k in ra),
                "both_fail": sum(ra[k] == 0 and rb[k] == 0 for k in ra),
            }
        return {
            "modes": modes,
            "paired_10_vs_30": pair("fixed_10", "fixed_30"),
            "paired_gate_vs_30": pair(gate_name, "fixed_30"),
            "paired_gate_vs_10": pair(gate_name, "fixed_10"),
            "paired_gate_vs_random": pair(gate_name, "random_matched"),
        }

    summary = {
        "gate_signal": best_sig,
        "threshold_q75": tau_q75,
        "p_ext_emp": round(p_ext_emp, 4),
        "all_48": summarize_subset(all_rows),
        "dev_branch_0_23": summarize_subset([r for r in all_rows if r["ordinal"] < 24]),
        "dev_unseen_24_47": summarize_subset([r for r in all_rows if r["ordinal"] >= 24]),
    }
    (OUT_DIR / "partC_dev_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("=== PART C SUMMARY ===", flush=True)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
