"""Step 4: Development-set single-block counterfactual branching & iter-10 online signal validation.

Strictly uses ONLY unused held-out Push-T episodes (disjoint from bank_train_episodes and AP confirm).
Part A: Single-block counterfactual branching (10-iter vs 30-iter from identical state & iter 1..10 CEM prefix,
        followed by identical CEM-10 continuation with matched per-step RNG seeds).
Part B: Online signal discrimination test separating "state is hard" from "extending 10->30 improves outcome".
Part C: Full-episode dev evaluation of Fixed-10, Fixed-30, candidate signal-gated policies, and compute-matched
        uninformative allocation control.
"""
import csv
import json
import math
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("OMP_NUM_THREADS", "4")

REPO_AP = Path("repos/Aim-Short-to-Reach-Far/code/ap").resolve()
sys.path.insert(0, str(REPO_AP))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import warnings
warnings.filterwarnings("ignore", message=".*Casting input x to numpy array.*")

import hdf5plugin  # noqa: F401
import h5py
import numpy as np
import torch
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
from anchored_planning import environments
from anchored_planning.gaussian_cem import BLOCK, SAMPLES, ELITES, SIGMA, STD_FLOOR
from anchored_planning.model import load_model
from anchored_planning.native_adapter import NativeAdapter
from fast_bank import FastObservationBank as ObservationBank

WEIGHTS = Path("/Users/juyeonkim/grad-project-cache/stable-wm/hf_pusht/weights.pt")
DATASET = Path("/Users/juyeonkim/grad-project-cache/stable-wm/datasets/pusht_expert_train.h5")
CACHE_PATH = Path("cache/pusht_bank_25pct_fp16.npy")
OUT_DIR = Path("results/dev_diagnosis")
OUT_DIR.mkdir(parents=True, exist_ok=True)

PROTOCOL = json.loads((REPO_AP / "protocols/main.json").read_text())
SCALERS = json.loads((REPO_AP / "protocols/scalers.json").read_text())


def get_nested_25pct_episodes():
    active = np.array(sorted(PROTOCOL["bank_train_episodes"]["pusht"]), dtype=np.int64)
    ordering = np.random.default_rng(26091600).permutation(active)
    return np.sort(ordering[: int(len(active) * 0.25)])


def build_dev_and_eval_splits(lengths, offsets):
    """Create disjoint dev cohort (48 eps) and untouched eval reserve pool from unused held-out episodes."""
    train_eps = set(PROTOCOL["bank_train_episodes"]["pusht"])
    confirm_eps = {q["episode"] for q in PROTOCOL["studies"]["pusht"]["confirm"]}
    removed_eps = set(PROTOCOL["removed_memory_episodes"]["pusht"])
    all_eps = set(range(len(lengths)))
    unused = sorted(all_eps - train_eps - confirm_eps - removed_eps)
    eligible = [e for e in unused if int(lengths[e]) >= 150]
    rng = np.random.default_rng(20261201)
    perm = rng.permutation(eligible).tolist()
    dev_eps = perm[:48]
    eval_reserve = perm[48:]

    dev_rows = []
    for idx, ep in enumerate(dev_eps):
        off = int(offsets[ep])
        ln = int(lengths[ep])
        local_start = min(7, ln - 141)
        g_start = off + local_start
        g_goal = g_start + 140
        dev_rows.append({
            "ordinal": idx,
            "episode": int(ep),
            "local_start": int(local_start),
            "global_start": int(g_start),
            "global_goal": int(g_goal),
            "horizon": 140,
            "budget": 280,
            "environment_seed": 26200000 + idx,
        })

    split_meta = {
        "seed": 20261201,
        "eligible_unused_total": len(eligible),
        "dev_count": len(dev_rows),
        "eval_reserve_count": len(eval_reserve),
        "dev_rows": dev_rows,
        "eval_reserve_episodes": eval_reserve,
    }
    (OUT_DIR / "dev_eval_splits.json").write_text(json.dumps(split_meta, indent=2) + "\n")
    return dev_rows


def normalized_phys_err(goal, state):
    pos_err = float(np.linalg.norm(goal[:4] - state[:4])) / 20.0
    ang = abs(float(goal[4]) - float(state[4])) % (2.0 * math.pi)
    ang = min(ang, 2.0 * math.pi - ang) / (math.pi / 9.0)
    return max(pos_err, ang)


def encode_retrieval_mps(model, frames, device):
    frames = np.ascontiguousarray(frames)
    tensor = torch.from_numpy(frames).permute(0, 3, 1, 2).unsqueeze(1).to(device)
    with torch.no_grad(), torch.autocast(device_type="mps", dtype=torch.float16, enabled=(device.type == "mps")):
        return model.encode(tensor).float()[:, 0].cpu().numpy().astype(np.float32)


def make_noise(samples, dim, gen_cpu, device):
    return torch.randn(1, samples, 1, dim, generator=gen_cpu, dtype=torch.float32).to(device)


@torch.inference_mode()
def cem_split_10_and_30(native, rgb, current, target, seed_int, prior, norm_bounds, raw_bounds):
    """Run CEM iterations 1..10, extract causal iter-10 signals + u_10, then continue 11..30 to extract u_30."""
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

    def score_fn(actions):
        bounded = proj(actions)
        cnt = bounded.shape[1]
        info = dict(
            pixels=pixels[:, None].expand(-1, cnt, -1, -1, -1, -1),
            current_latent=current[:, None, None, :].expand(-1, cnt, -1, -1),
            subgoal_latent=target[:, None, :].expand(-1, cnt, -1),
        )
        return native.latent_cost.get_cost(info, bounded), bounded

    def to_raw(chosen_t):
        norm = chosen_t[0, 0].cpu().numpy().reshape(BLOCK, native.action_dim)
        raw = native.scaler.inverse_transform(norm).astype(np.float32)
        return np.clip(raw, raw_bounds[0], raw_bounds[1]).astype(np.float32)

    mean_5 = None
    cost_5_best = None
    cost_5_mean = None
    signals_10 = {}
    u10_raw = None
    cost_10_selected = None
    prior_cost_val = None
    clip_frac_10 = 0.0

    for it in range(30):
        noise = make_noise(SAMPLES, BLOCK * native.action_dim, gen_cpu, device)
        candidates = noise * std[:, None] + mean[:, None]
        candidates[:, 0] = mean
        vals, bounded = score_fn(candidates)
        if it == 9:
            clip_frac_10 = float((bounded != candidates).float().mean().item())
        elite_idx = torch.topk(vals, ELITES, dim=1, largest=False).indices
        elites = candidates[torch.arange(1, device=device)[:, None], elite_idx]
        elite_vals = vals[torch.arange(1, device=device)[:, None], elite_idx]
        mean = elites.mean(dim=1)
        std = elites.std(dim=1).clamp_min(STD_FLOOR)

        if it == 4:
            mean_5 = mean.detach().clone()
            cost_5_best = float(elite_vals.min().item())
            cost_5_mean = float(elite_vals.mean().item())
        elif it == 9:
            vals_10, eff_10 = score_fn(torch.stack((prior_t, mean), dim=1))
            prior_cost_val = float(vals_10[0, 0].item())
            refined_10_cost = float(vals_10[0, 1].item())
            imp_10 = bool(refined_10_cost < prior_cost_val)
            u10_raw = to_raw(eff_10[:, 1] if imp_10 else eff_10[:, 0])
            cost_10_selected = min(prior_cost_val, refined_10_cost)

            e_std = std[0, 0].detach().cpu().numpy()  # (10,)
            cost_10_best = float(elite_vals.min().item())
            cost_10_worst = float(elite_vals.max().item())
            cost_10_mean = float(elite_vals.mean().item())
            signals_10 = {
                "elite_std_mean_10": float(np.mean(e_std)),
                "elite_first_act_std_10": float(np.mean(e_std[:2])),
                "mean_shift_5_to_10": float(torch.norm(mean - mean_5).item()),
                "rel_cost_drop_5_to_10": float((cost_5_mean - cost_10_mean) / max(prior_cost_val, 1e-6)),
                "elite_cost_spread_10": float((cost_10_worst - cost_10_best) / max(cost_10_best, 1e-6)),
                "cost_ratio_10_over_prior": float(cost_10_selected / max(prior_cost_val, 1e-6)),
                "selected_cost_10": float(cost_10_selected),
                "prior_cost": float(prior_cost_val),
                "clip_frac_10": float(clip_frac_10),
            }

    vals_30, eff_30 = score_fn(torch.stack((prior_t, mean), dim=1))
    refined_30_cost = float(vals_30[0, 1].item())
    imp_30 = bool(refined_30_cost < float(vals_30[0, 0].item()))
    u30_raw = to_raw(eff_30[:, 1] if imp_30 else eff_30[:, 0])
    cost_30_selected = min(float(vals_30[0, 0].item()), refined_30_cost)

    return u10_raw, u30_raw, cost_10_selected, cost_30_selected, signals_10


@torch.inference_mode()
def run_cem_policy_step(native, rgb, current, target, seed_int, prior, eff_prior, norm_bounds, raw_bounds, mode, threshold=None, p_ext=None, rng_gate=None):
    """Run one CEM decision under Fixed-10, Fixed-30, Signal-Gated, or Compute-Matched Random."""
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

    def finalize():
        vals, eff = score_fn(torch.stack((prior_t, mean), dim=1))
        imp = bool((vals[0, 1] < vals[0, 0]).item())
        if not imp:
            return eff_prior.copy()
        norm = eff[:, 1][0, 0].cpu().numpy().reshape(BLOCK, native.action_dim)
        raw = native.scaler.inverse_transform(norm).astype(np.float32)
        return np.clip(raw, raw_bounds[0], raw_bounds[1]).astype(np.float32)

    extended = False
    mean_5 = None
    cost_5_mean = None

    for it in range(30):
        noise = make_noise(SAMPLES, BLOCK * native.action_dim, gen_cpu, device)
        candidates = noise * std[:, None] + mean[:, None]
        candidates[:, 0] = mean
        vals, _ = score_fn(candidates)
        elite_idx = torch.topk(vals, ELITES, dim=1, largest=False).indices
        elites = candidates[torch.arange(1, device=device)[:, None], elite_idx]
        elite_vals = vals[torch.arange(1, device=device)[:, None], elite_idx]
        mean = elites.mean(dim=1)
        std = elites.std(dim=1).clamp_min(STD_FLOOR)

        if it == 4:
            mean_5 = mean.detach().clone()
            cost_5_mean = float(elite_vals.mean().item())
        if it == 9:
            if mode == "fixed_10":
                return finalize(), work_blocks, False
            elif mode == "fixed_30":
                extended = True
            elif mode == "random_matched":
                if rng_gate.random() < p_ext:
                    extended = True
                else:
                    return finalize(), work_blocks, False
            elif mode.startswith("gate_"):
                sig_name = mode[len("gate_"):]
                e_std = std[0, 0].detach().cpu().numpy()
                if sig_name == "elite_std_mean_10":
                    val = float(np.mean(e_std))
                elif sig_name == "elite_first_act_std_10":
                    val = float(np.mean(e_std[:2]))
                elif sig_name == "mean_shift_5_to_10":
                    val = float(torch.norm(mean - mean_5).item())
                elif sig_name == "elite_cost_spread_10":
                    c_best = float(elite_vals.min().item())
                    c_worst = float(elite_vals.max().item())
                    val = float((c_worst - c_best) / max(c_best, 1e-6))
                else:
                    raise ValueError(sig_name)
                if val > threshold:
                    extended = True
                else:
                    return finalize(), work_blocks, False

    return finalize(), work_blocks, extended


def replay_prefix(row, states, actions_prefix):
    env, obs, info, true_goal = environments._make_live({"task": "pusht", "arrays": {"states": states}}, row)
    for act in actions_prefix:
        obs, _, term, trunc, info = env.step(act.copy())
    return env, obs, info, true_goal


def continue_from_env(env, true_goal, row, states, steps_taken, goal_retr, bank, model, native, get_target_emb, prior, eff_prior, norm_bounds, raw_bounds, device, base_seed):
    success = bool(environments._success_now("pusht", env._get_obs(), env._get_info(), true_goal, False, False))
    stopped = False
    budget_steps = int(row["budget"])
    while not success and not stopped and steps_taken < budget_steps:
        rgb = np.ascontiguousarray(env.render())
        cur_retr = encode_retrieval_mps(model, rgb[None], device)
        rem = max(5, int(row["horizon"]) - steps_taken)
        support, _ = bank.nearest_topk(cur_retr, goal_retr, rem, 8)
        s1 = int(support[0, 0])
        cur_score = native.encode_rgb(rgb)
        tgt_score = get_target_emb(s1 + BLOCK)
        step_seed = base_seed + 100 * (steps_taken // BLOCK)
        proposed, _, _ = run_cem_policy_step(
            native, rgb, cur_score, tgt_score, step_seed, prior, eff_prior, norm_bounds, raw_bounds, mode="fixed_10"
        )
        for act in proposed:
            obs, _, term, trunc, info = env.step(act.copy())
            success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
            stopped = bool((term or trunc) and not success)
            steps_taken += 1
            if success or stopped or steps_taken >= budget_steps:
                break
    return int(success), steps_taken


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=("ab", "c", "all"), default="ab")
    ap.add_argument("--n-branch-eps", type=int, default=28)
    cli_args = ap.parse_args()

    torch.set_num_threads(4)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    model = load_model(WEIGHTS, device)
    keep_eps = get_nested_25pct_episodes()
    ctx = dict(task="pusht", device=device, model=model)
    native = NativeAdapter(None, ctx, "pusht", {"native_action_stats": SCALERS}, REPO_AP)

    with h5py.File(DATASET, "r") as h:
        lengths = np.asarray(h["ep_len"], np.int64)
        offsets = np.asarray(h["ep_offset"], np.int64)
        dev_rows = build_dev_and_eval_splits(lengths, offsets)
        latents = np.load(CACHE_PATH, mmap_mode="r")
        bank = ObservationBank(dict(lengths=lengths, offsets=offsets), latents, keep_eps, 5, np.ones(3, np.float32), device)
        target_cache = {}

        def get_target_emb(idx):
            idx = int(idx)
            if idx not in target_cache:
                rgb_t = np.ascontiguousarray(h["pixels"][idx])
                target_cache[idx] = native.encode_rgb(rgb_t).detach().cpu()
            return target_cache[idx].to(device)

        # Compute action bounds once from PushT env
        tmp_env = environments.PushT(resolution=224, render_mode="rgb_array", relative=True)
        raw_bounds = np.stack((tmp_env.action_space.low.copy(), tmp_env.action_space.high.copy())).astype(np.float32)
        tmp_env.close()
        norm_bounds = native.scaler.transform(raw_bounds).astype(np.float32)
        prior = np.zeros((BLOCK, native.action_dim), np.float32)
        raw_prior = native.scaler.inverse_transform(prior).astype(np.float32)
        eff_prior = np.clip(raw_prior, raw_bounds[0], raw_bounds[1]).astype(np.float32)
        if not np.array_equal(eff_prior, raw_prior):
            prior = native.scaler.transform(eff_prior).astype(np.float32)

        # === PART A: Single-Block Counterfactual Branching on first N dev episodes ===
        n_b_eps = int(cli_args.n_branch_eps)
        if cli_args.part == "c":
            partAB_summary = json.loads((OUT_DIR / "partAB_diagnosis_summary.json").read_text())
            sig_table = partAB_summary["online_signals"]
            branch_rows_to_run = []
        else:
            print(f"=== PART A: Single-Block Counterfactual Branching ({n_b_eps} dev eps x up to 3 depths) ===", flush=True)
            branch_depths = (0, 35, 70)
            branch_records = []
            t_partA = time.perf_counter()
            branch_rows_to_run = dev_rows[:n_b_eps]

        for row in branch_rows_to_run:
            ordinal = row["ordinal"]
            states = {
                int(row["global_start"]): np.asarray(h["state"][int(row["global_start"])], np.float32),
                int(row["global_goal"]): np.asarray(h["state"][int(row["global_goal"])], np.float32),
            }
            goal_rgb = np.ascontiguousarray(h["pixels"][int(row["global_goal"])])
            goal_retr = encode_retrieval_mps(model, goal_rgb[None], device)

            # 1. Run baseline CEM-10 rollout to collect exact prefix actions
            env, obs, info, true_goal = environments._make_live({"task": "pusht", "arrays": {"states": states}}, row)
            saved_actions = []
            saved_obs_at = {}
            steps_taken = 0
            success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
            stopped = False
            base_seed = 26400000 + 1000 * ordinal
            try:
                while not success and not stopped and steps_taken < row["budget"]:
                    if steps_taken in branch_depths:
                        saved_obs_at[steps_taken] = (np.asarray(env._get_obs()).copy(), len(saved_actions))
                    rgb = np.ascontiguousarray(env.render())
                    cur_retr = encode_retrieval_mps(model, rgb[None], device)
                    rem = max(5, int(row["horizon"]) - steps_taken)
                    support, _ = bank.nearest_topk(cur_retr, goal_retr, rem, 8)
                    s1 = int(support[0, 0])
                    cur_score = native.encode_rgb(rgb)
                    tgt_score = get_target_emb(s1 + BLOCK)
                    step_seed = base_seed + 100 * (steps_taken // BLOCK)
                    proposed, _, _ = run_cem_policy_step(
                        native, rgb, cur_score, tgt_score, step_seed, prior, eff_prior, norm_bounds, raw_bounds, mode="fixed_10"
                    )
                    for act in proposed:
                        obs, _, term, trunc, info = env.step(act.copy())
                        saved_actions.append(act.copy())
                        success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
                        stopped = bool((term or trunc) and not success)
                        steps_taken += 1
                        if success or stopped or steps_taken >= row["budget"]:
                            break
            finally:
                env.close()

            # 2. Branch at each reached depth
            for t_branch in branch_depths:
                if t_branch not in saved_obs_at:
                    continue
                ref_obs, n_pref = saved_obs_at[t_branch]
                prefix_acts = saved_actions[:n_pref]

                # Restore exact state for branching
                env10, obs10, _, tg10 = replay_prefix(row, states, prefix_acts)
                assert np.array_equal(env10._get_obs(), ref_obs), "Prefix replay mismatch!"
                rgb_b = np.ascontiguousarray(env10.render())
                cur_retr = encode_retrieval_mps(model, rgb_b[None], device)
                rem = max(5, int(row["horizon"]) - t_branch)
                support, retr_dists = bank.nearest_topk(cur_retr, goal_retr, rem, 8)
                s1 = int(support[0, 0])
                cur_score = native.encode_rgb(rgb_b)
                tgt_score = get_target_emb(s1 + BLOCK)

                branch_seed = base_seed + 100 * (t_branch // BLOCK)
                u10, u30, c10_pred, c30_pred, sig10 = cem_split_10_and_30(
                    native, rgb_b, cur_score, tgt_score, branch_seed, prior, norm_bounds, raw_bounds
                )

                # Execute 1 block of u10 in env10
                st10 = t_branch
                s10_done = False
                for act in u10:
                    o10, _, term10, trunc10, inf10 = env10.step(act.copy())
                    st10 += 1
                    if environments._success_now("pusht", o10, inf10, tg10, False, False):
                        s10_done = True
                        break
                rgb10_next = np.ascontiguousarray(env10.render())
                z10_next = native.encode_rgb(rgb10_next)
                exact_cost_10 = float((z10_next - tgt_score).square().sum().item())
                phys_err_10 = normalized_phys_err(tg10, env10._get_obs())

                # Continue env10 to end
                if s10_done:
                    succ_10, final_st_10 = 1, st10
                else:
                    succ_10, final_st_10 = continue_from_env(
                        env10, tg10, row, states, st10, goal_retr, bank, model, native, get_target_emb,
                        prior, eff_prior, norm_bounds, raw_bounds, device, base_seed
                    )
                env10.close()

                # Execute 1 block of u30 in fresh identical env30
                env30, _, _, tg30 = replay_prefix(row, states, prefix_acts)
                assert np.array_equal(env30._get_obs(), ref_obs), "Prefix replay mismatch env30!"
                st30 = t_branch
                s30_done = False
                for act in u30:
                    o30, _, term30, trunc30, inf30 = env30.step(act.copy())
                    st30 += 1
                    if environments._success_now("pusht", o30, inf30, tg30, False, False):
                        s30_done = True
                        break
                rgb30_next = np.ascontiguousarray(env30.render())
                z30_next = native.encode_rgb(rgb30_next)
                exact_cost_30 = float((z30_next - tgt_score).square().sum().item())
                phys_err_30 = normalized_phys_err(tg30, env30._get_obs())

                # Continue env30 to end with identical continuation policy & matched RNG
                if s30_done:
                    succ_30, final_st_30 = 1, st30
                else:
                    succ_30, final_st_30 = continue_from_env(
                        env30, tg30, row, states, st30, goal_retr, bank, model, native, get_target_emb,
                        prior, eff_prior, norm_bounds, raw_bounds, device, base_seed
                    )
                env30.close()

                rec = {
                    "ordinal": ordinal,
                    "episode": row["episode"],
                    "t_branch": t_branch,
                    "remaining": rem,
                    "retrieval_dist": float(retr_dists[0, 0]),
                    "action_diff_l2": float(np.linalg.norm(u30 - u10)),
                    "first_act_diff_l2": float(np.linalg.norm(u30[0] - u10[0])),
                    "pred_cost_10": c10_pred,
                    "pred_cost_30": c30_pred,
                    "delta_pred_cost": c30_pred - c10_pred,
                    "exact_subgoal_cost_10": exact_cost_10,
                    "exact_subgoal_cost_30": exact_cost_30,
                    "delta_exact_subgoal_cost": exact_cost_30 - exact_cost_10,
                    "phys_err_1block_10": phys_err_10,
                    "phys_err_1block_30": phys_err_30,
                    "delta_phys_err_1block": phys_err_30 - phys_err_10,
                    "succ_10": succ_10,
                    "succ_30": succ_30,
                    "final_steps_10": final_st_10,
                    "final_steps_30": final_st_30,
                    **sig10,
                }
                branch_records.append(rec)
            target_cache.clear()
            if (ordinal + 1) % 4 == 0:
                print(f"  Branched {ordinal+1}/{n_b_eps} dev eps ({len(branch_records)} states, {time.perf_counter()-t_partA:.1f}s)", flush=True)

        if cli_args.part != "c":
            with open(OUT_DIR / "partA_single_block_branches.csv", "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(branch_records[0].keys()))
                w.writeheader()
                w.writerows(branch_records)

        # === PART B: Analyze 3 Outcome Levels & Online Signal Discrimination ===
        n_b = len(branch_records)
        d_pred = np.array([r["delta_pred_cost"] for r in branch_records])
        d_exact = np.array([r["delta_exact_subgoal_cost"] for r in branch_records])
        d_phys = np.array([r["delta_phys_err_1block"] for r in branch_records])
        act_diff = np.array([r["action_diff_l2"] for r in branch_records])
        s10_arr = np.array([r["succ_10"] for r in branch_records])
        s30_arr = np.array([r["succ_30"] for r in branch_records])

        both_succ = int(np.sum((s10_arr == 1) & (s30_arr == 1)))
        only_10 = int(np.sum((s10_arr == 1) & (s30_arr == 0)))
        only_30 = int(np.sum((s10_arr == 0) & (s30_arr == 1)))
        both_fail = int(np.sum((s10_arr == 0) & (s30_arr == 0)))

        pred_improved_mask = d_pred < -1e-4
        exact_worsened_when_pred_improved = int(np.sum(pred_improved_mask & (d_exact > 0)))
        exact_improved_when_pred_improved = int(np.sum(pred_improved_mask & (d_exact < 0)))

        signal_names = [
            "elite_std_mean_10",
            "elite_first_act_std_10",
            "mean_shift_5_to_10",
            "rel_cost_drop_5_to_10",
            "elite_cost_spread_10",
            "cost_ratio_10_over_prior",
            "selected_cost_10",
            "clip_frac_10",
            "retrieval_dist",
        ]
        y_hard = ((s10_arr == 0) & (s30_arr == 0)).astype(int)
        y_exact_better = (d_exact < 0).astype(int)
        y_recover = ((s10_arr == 0) & (s30_arr == 1)).astype(int)
        disc_mask = (s10_arr != s30_arr)

        sig_table = {}
        for sn in signal_names:
            x = np.array([r[sn] for r in branch_records])
            rho_exact, p_exact = spearmanr(x, -d_exact)  # positive = higher signal -> 30 improves exact subgoal more
            rho_act, _ = spearmanr(x, act_diff)
            auc_hard = float(roc_auc_score(y_hard, x)) if len(np.unique(y_hard)) == 2 else None
            auc_exact = float(roc_auc_score(y_exact_better, x)) if len(np.unique(y_exact_better)) == 2 else None
            auc_rec = float(roc_auc_score(y_recover, x)) if len(np.unique(y_recover)) == 2 else None
            auc_disc = (
                float(roc_auc_score((s30_arr[disc_mask] == 1).astype(int), x[disc_mask]))
                if np.sum(disc_mask) >= 2 and len(np.unique(s30_arr[disc_mask])) == 2
                else None
            )
            sig_table[sn] = {
                "auroc_state_is_hard_both_fail": round(auc_hard, 4) if auc_hard is not None else None,
                "auroc_exact_1block_improved": round(auc_exact, 4) if auc_exact is not None else None,
                "spearman_with_exact_1block_gain": round(float(rho_exact), 4),
                "spearman_p_exact": round(float(p_exact), 4),
                "spearman_with_action_shift": round(float(rho_act), 4),
                "auroc_30_recovery_all": round(auc_rec, 4) if auc_rec is not None else None,
                "auroc_30_vs_10_discordant": round(auc_disc, 4) if auc_disc is not None else None,
                "q50": round(float(np.median(x)), 5),
                "q75": round(float(np.quantile(x, 0.75)), 5),
            }

        partAB_summary = {
            "n_branched_states": n_b,
            "mean_action_diff_l2": round(float(np.mean(act_diff)), 4),
            "median_action_diff_l2": round(float(np.median(act_diff)), 4),
            "mean_delta_pred_cost": round(float(np.mean(d_pred)), 4),
            "mean_delta_exact_subgoal_cost": round(float(np.mean(d_exact)), 4),
            "median_delta_exact_subgoal_cost": round(float(np.median(d_exact)), 4),
            "mean_delta_phys_err_1block": round(float(np.mean(d_phys)), 4),
            "n_pred_improved": int(np.sum(pred_improved_mask)),
            "exact_worsened_despite_pred_improved": exact_worsened_when_pred_improved,
            "exact_improved_when_pred_improved": exact_improved_when_pred_improved,
            "closed_loop_single_block_branch": {
                "both_succ": both_succ,
                "only_10_loss": only_10,
                "only_30_recovery": only_30,
                "both_fail": both_fail,
                "hindsight_two_branch_note": "Diagnostic on 1-block branches only; not an upper bound over all policies",
                "hindsight_two_branch_rate_pct": round(100.0 * (both_succ + only_10 + only_30) / n_b, 2),
                "branch_10_rate_pct": round(100.0 * (both_succ + only_10) / n_b, 2),
                "branch_30_rate_pct": round(100.0 * (both_succ + only_30) / n_b, 2),
            },
            "online_signals": sig_table,
        }
        (OUT_DIR / "partAB_diagnosis_summary.json").write_text(json.dumps(partAB_summary, indent=2) + "\n")
        print("=== PART A & B SUMMARY ===", flush=True)
        print(json.dumps(partAB_summary, indent=2), flush=True)
        if cli_args.part == "ab":
            return

        # === PART C: Full-Episode Dev Comparison (48 dev episodes: Fixed-10, Fixed-30, Signal-Gated, Compute-Matched Random) ===
        # Pick the best theoretical/empirical convergence signal among {elite_std_mean_10, elite_first_act_std_10, mean_shift_5_to_10}
        # by exact 1-block gain Spearman r on Part A, and test its 75th-percentile threshold (~25% extension rate -> ~1.5x blocks vs 3.0x)!
        cand_sigs = ["elite_std_mean_10", "elite_first_act_std_10", "mean_shift_5_to_10", "elite_cost_spread_10"]
        best_sig = max(cand_sigs, key=lambda s: sig_table[s]["spearman_with_exact_1block_gain"])
        tau_q75 = sig_table[best_sig]["q75"]
        print(f"\n=== PART C: Full-Episode Dev Preview (48 dev eps) | Best signal={best_sig}, tau(q75)={tau_q75} ===", flush=True)

        ep_rows = []
        ext_counts_gate = []
        for mode_name in ("fixed_10", "fixed_30", f"gate_{best_sig}"):
            t_m = time.perf_counter()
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
                            norm_bounds, raw_bounds, mode=mode_name, threshold=tau_q75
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
                dt_ep = time.perf_counter() - t_ep
                ep_rows.append({
                    "mode": mode_name,
                    "ordinal": ordinal,
                    "episode": row["episode"],
                    "dev_half": "dev_branch_0_31" if ordinal < 32 else "dev_holdout_32_47",
                    "success": int(success),
                    "steps": steps_taken,
                    "decisions": decisions,
                    "extended_decisions": ext_decs,
                    "prediction_blocks": pred_blocks,
                    "elapsed_sec": round(dt_ep, 3),
                })
                if mode_name.startswith("gate_"):
                    ext_counts_gate.append((ext_decs, decisions))
                target_cache.clear()
            print(f"  Completed mode={mode_name} on 48 dev eps in {time.perf_counter()-t_m:.1f}s", flush=True)

        # Compute-matched uninformative random allocation control matching exact empirical extension rate p_ext!
        p_ext_emp = sum(a for a, _ in ext_counts_gate) / max(1, sum(b for _, b in ext_counts_gate))
        print(f"  Empirical extension rate of gate_{best_sig}: {100*p_ext_emp:.2f}% -> running random_matched control...", flush=True)
        t_r = time.perf_counter()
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
            rng_gate = np.random.default_rng(26600000 + ordinal)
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
                        norm_bounds, raw_bounds, mode="random_matched", p_ext=p_ext_emp, rng_gate=rng_gate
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
            dt_ep = time.perf_counter() - t_ep
            ep_rows.append({
                "mode": "random_matched",
                "ordinal": ordinal,
                "episode": row["episode"],
                "dev_half": "dev_branch_0_31" if ordinal < 32 else "dev_holdout_32_47",
                "success": int(success),
                "steps": steps_taken,
                "decisions": decisions,
                "extended_decisions": ext_decs,
                "prediction_blocks": pred_blocks,
                "elapsed_sec": round(dt_ep, 3),
            })
            target_cache.clear()
        print(f"  Completed random_matched on 48 dev eps in {time.perf_counter()-t_r:.1f}s", flush=True)

        with open(OUT_DIR / "partC_dev_episodes.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(ep_rows[0].keys()))
            w.writeheader()
            w.writerows(ep_rows)

        # Summarize Part C
        by_mode = {}
        for m in ("fixed_10", "fixed_30", f"gate_{best_sig}", "random_matched"):
            rows_m = [r for r in ep_rows if r["mode"] == m]
            n = len(rows_m)
            succ = sum(r["success"] for r in rows_m)
            by_mode[m] = {
                "n": n,
                "succ": succ,
                "rate_pct": round(100.0 * succ / n, 2),
                "mean_blocks": round(sum(r["prediction_blocks"] for r in rows_m) / n, 1),
                "mean_decisions": round(sum(r["decisions"] for r in rows_m) / n, 2),
                "ext_rate_pct": round(100.0 * sum(r["extended_decisions"] for r in rows_m) / max(1, sum(r["decisions"] for r in rows_m)), 2),
                "mean_wall_sec": round(sum(r["elapsed_sec"] for r in rows_m) / n, 2),
            }
        # Paired tables vs fixed_30 and vs fixed_10 and vs random_matched
        def pair_stats(ma, mb):
            ra = {r["ordinal"]: r["success"] for r in ep_rows if r["mode"] == ma}
            rb = {r["ordinal"]: r["success"] for r in ep_rows if r["mode"] == mb}
            b1 = sum(ra[k] == 1 and rb[k] == 1 for k in ra)
            oa = sum(ra[k] == 1 and rb[k] == 0 for k in ra)
            ob = sum(ra[k] == 0 and rb[k] == 1 for k in ra)
            b0 = sum(ra[k] == 0 and rb[k] == 0 for k in ra)
            return {"both_succ": b1, f"{ma}_only": oa, f"{mb}_only": ob, "both_fail": b0}

        gate_name = f"gate_{best_sig}"
        partC_summary = {
            "selected_dev_signal": best_sig,
            "threshold_q75": tau_q75,
            "p_ext_emp": round(p_ext_emp, 4),
            "modes": by_mode,
            "paired_fixed10_vs_fixed30": pair_stats("fixed_10", "fixed_30"),
            "paired_gate_vs_fixed30": pair_stats(gate_name, "fixed_30"),
            "paired_gate_vs_fixed10": pair_stats(gate_name, "fixed_10"),
            "paired_gate_vs_random_matched": pair_stats(gate_name, "random_matched"),
        }
        (OUT_DIR / "partC_dev_summary.json").write_text(json.dumps(partC_summary, indent=2) + "\n")
        print("=== PART C DEV SUMMARY ===", flush=True)
        print(json.dumps(partC_summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
