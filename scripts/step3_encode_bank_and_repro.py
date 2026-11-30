"""Step 3: Build Push-T 25% official nested memory cache & run small-scale local AP-CEM reproduction.

Strictly separates new simulator rollouts (`source_type = "new_simulator_rollout"`) from public CSV reanalysis.
"""
import csv
import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("OMP_NUM_THREADS", "4")

REPO_AP = Path("repos/Aim-Short-to-Reach-Far/code/ap").resolve()
sys.path.insert(0, str(REPO_AP))

import hdf5plugin  # noqa: F401
import h5py
import numpy as np
import torch
from anchored_planning import environments
from anchored_planning.action_domain import project
from anchored_planning.evaluation_helpers import apply_prelude
from anchored_planning.gaussian_cem import BLOCK, SAMPLES, ELITES, SIGMA, STD_FLOOR, query_seed
from anchored_planning.model import load_model
from anchored_planning.native_adapter import NativeAdapter
from anchored_planning.observation_bank import ObservationBank

WEIGHTS = Path("/Users/juyeonkim/grad-project-cache/stable-wm/hf_pusht/weights.pt")
DATASET = Path("/Users/juyeonkim/grad-project-cache/stable-wm/datasets/pusht_expert_train.h5")
CACHE_PATH = Path("cache/pusht_bank_25pct_fp16.npy")
OUT_DIR = Path("results/local_repro")
OUT_DIR.mkdir(parents=True, exist_ok=True)
CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)

PROTOCOL = json.loads((REPO_AP / "protocols/main.json").read_text())
SCALERS = json.loads((REPO_AP / "protocols/scalers.json").read_text())


def get_nested_25pct_episodes():
    """Exact nested 25% memory subset rule from Aim-Short-to-Reach-Far/code/expanded/run_suite.py line 88."""
    active = np.array(sorted(PROTOCOL["bank_train_episodes"]["pusht"]), dtype=np.int64)
    ordering = np.random.default_rng(26091600).permutation(active)
    keep = np.sort(ordering[: int(len(active) * 0.25)])
    return keep


def build_cache_if_needed(model, device):
    keep_eps = get_nested_25pct_episodes()
    if CACHE_PATH.exists():
        print(f"Cache already exists at {CACHE_PATH}, verifying shape...")
        arr = np.load(CACHE_PATH, mmap_mode="r")
        print("Loaded cache shape:", arr.shape, arr.dtype)
        return keep_eps

    print(f"Encoding official 25% nested Push-T memory bank ({len(keep_eps)} episodes) to {CACHE_PATH}...")
    partial = CACHE_PATH.with_name(CACHE_PATH.name + ".partial")
    t0 = time.perf_counter()
    batch_size = 512
    encoded_frames = 0

    with h5py.File(DATASET, "r") as h:
        pixels = h["pixels"]
        lengths = np.asarray(h["ep_len"], np.int64)
        offsets = np.asarray(h["ep_offset"], np.int64)
        total_rows = len(pixels)
        total_to_encode = int(sum(lengths[e] for e in keep_eps))

        mem = np.lib.format.open_memmap(partial, mode="w+", dtype=np.float16, shape=(total_rows, 192))
        mem[:] = 0

        # Group contiguous episode slices or batch across episodes for fast sequential HDF5 reads
        buf_frames = []
        buf_ranges = []
        buf_count = 0

        def flush_buf():
            nonlocal encoded_frames, buf_frames, buf_ranges, buf_count
            if buf_count == 0:
                return
            arr = np.concatenate(buf_frames, axis=0)
            with torch.inference_mode():
                for b_start in range(0, len(arr), batch_size):
                    b_stop = min(b_start + batch_size, len(arr))
                    chunk = np.ascontiguousarray(arr[b_start:b_stop])
                    tensor = torch.from_numpy(chunk).permute(0, 3, 1, 2).unsqueeze(1).to(device)
                    with torch.autocast(device_type="mps", dtype=torch.float16, enabled=(device.type == "mps")):
                        emb = model.encode(tensor).float()[:, 0].cpu().numpy().astype(np.float16)
                    # Write back to mem
                    arr[b_start:b_stop, 0, 0, 0]  # no-op
                    if b_start == 0:
                        emb_list = [emb]
                    else:
                        emb_list.append(emb)
                all_emb = np.concatenate(emb_list, axis=0)
            pos = 0
            for g_start, g_len in buf_ranges:
                mem[g_start : g_start + g_len] = all_emb[pos : pos + g_len]
                pos += g_len
            encoded_frames += buf_count
            buf_frames = []
            buf_ranges = []
            buf_count = 0

        last_log = time.perf_counter()
        for ep in keep_eps:
            off = int(offsets[ep])
            ln = int(lengths[ep])
            buf_frames.append(np.asarray(pixels[off : off + ln]))
            buf_ranges.append((off, ln))
            buf_count += ln
            if buf_count >= 4096:
                flush_buf()
                now = time.perf_counter()
                if now - last_log >= 20.0 or encoded_frames == total_to_encode:
                    elapsed = now - t0
                    rate = encoded_frames / max(elapsed, 1e-6)
                    eta = (total_to_encode - encoded_frames) / max(rate, 1e-6)
                    print(
                        json.dumps({
                            "encoded_frames": encoded_frames,
                            "total_frames": total_to_encode,
                            "pct": round(100.0 * encoded_frames / total_to_encode, 1),
                            "img_per_sec": round(rate, 1),
                            "elapsed_s": round(elapsed, 1),
                            "eta_s": round(eta, 1),
                        }),
                        flush=True,
                    )
                    last_log = now
        flush_buf()
        mem.flush()
        del mem

    partial.replace(CACHE_PATH)
    elapsed_total = time.perf_counter() - t0
    meta = {
        "task": "pusht",
        "memory_fraction": 0.25,
        "memory_seed": 26091600,
        "episodes_encoded": int(len(keep_eps)),
        "frames_encoded": int(encoded_frames),
        "total_dataset_rows": int(total_rows),
        "dtype": "float16",
        "device": str(device),
        "elapsed_seconds": round(elapsed_total, 2),
    }
    CACHE_PATH.with_suffix(".json").write_text(json.dumps(meta, indent=2) + "\n")
    print("Cache build complete:", json.dumps(meta))
    return keep_eps


def make_noise(samples, dim, gen_cpu, device):
    return torch.randn(1, samples, 1, dim, generator=gen_cpu, dtype=torch.float32).to(device)


@torch.inference_mode()
def run_cem_configurable(native, rgb, current, target, gen_cpu, normalized_prior, normalized_bounds, raw_bounds, iterations):
    device = native.device
    prior = torch.as_tensor(normalized_prior, dtype=torch.float32, device=device).reshape(1, 1, BLOCK * native.action_dim).clone()
    lower = torch.as_tensor(np.tile(normalized_bounds[0], BLOCK), dtype=torch.float32, device=device)
    upper = torch.as_tensor(np.tile(normalized_bounds[1], BLOCK), dtype=torch.float32, device=device)

    def proj(v):
        return torch.minimum(torch.maximum(v, lower), upper)

    mean = prior.clone()
    std = torch.full_like(mean, SIGMA)
    pixels = native.pixels(rgb)
    work_calls = 0
    work_blocks = 0

    def score_fn(actions):
        nonlocal work_calls, work_blocks
        bounded = proj(actions)
        cnt = bounded.shape[1]
        info = dict(
            pixels=pixels[:, None].expand(-1, cnt, -1, -1, -1, -1),
            current_latent=current[:, None, None, :].expand(-1, cnt, -1, -1),
            subgoal_latent=target[:, None, :].expand(-1, cnt, -1),
        )
        vals = native.latent_cost.get_cost(info, bounded)
        work_calls += 1
        work_blocks += cnt
        return vals, bounded

    for _ in range(iterations):
        noise = make_noise(SAMPLES, BLOCK * native.action_dim, gen_cpu, device)
        candidates = noise * std[:, None] + mean[:, None]
        candidates[:, 0] = mean
        vals, _ = score_fn(candidates)
        elite_idx = torch.topk(vals, ELITES, dim=1, largest=False).indices
        elites = candidates[torch.arange(1, device=device)[:, None], elite_idx]
        mean = elites.mean(dim=1)
        std = elites.std(dim=1).clamp_min(STD_FLOOR)

    vals, eff = score_fn(torch.stack((prior, mean), dim=1))
    improved = bool((vals[0, 1] < vals[0, 0]).item())
    chosen = eff[:, 1] if improved else eff[:, 0]
    assert work_calls == iterations + 1 and work_blocks == SAMPLES * iterations + 2
    normalized = chosen[0, 0].cpu().numpy().reshape(BLOCK, native.action_dim)
    raw = native.scaler.inverse_transform(normalized).astype(np.float32)
    raw = np.clip(raw, raw_bounds[0], raw_bounds[1]).astype(np.float32)
    return raw, dict(
        predictor_calls=work_calls,
        predictor_blocks=work_blocks,
        prior_cost=float(vals[0, 0]),
        refined_cost=float(vals[0, 1]),
        selected_cost=float(vals.min()),
        improved=improved,
    )


def encode_retrieval_mps(model, frames, device):
    frames = np.ascontiguousarray(frames)
    tensor = torch.from_numpy(frames).permute(0, 3, 1, 2).unsqueeze(1).to(device)
    with torch.no_grad(), torch.autocast(device_type="mps", dtype=torch.float16, enabled=(device.type == "mps")):
        return model.encode(tensor).float()[:, 0].cpu().numpy().astype(np.float32)


def main():
    torch.set_num_threads(4)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    model = load_model(WEIGHTS, device)
    keep_eps = build_cache_if_needed(model, device)

    # Load published 25% memory_fraction outcomes for parity comparison
    pub_25 = {}
    pub_100_10 = {}
    pub_100_30 = {}
    with open("repos/Aim-Short-to-Reach-Far/data/intervention_episodes.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["task"] == "pusht" and r["condition"] == "clean":
                cfg = json.loads(r["configuration"])
                q = int(r["query_ordinal"])
                if r["study"] == "ablation" and cfg.get("arm") == "cem_observed" and cfg.get("memory_fraction") == 0.25:
                    pub_25[q] = int(r["success"])
                elif r["study"] == "budget" and cfg.get("arm") == "cem_observed" and cfg.get("iterations") == 10:
                    pub_100_10[q] = int(r["success"])
                elif r["study"] == "budget" and cfg.get("arm") == "cem_observed" and cfg.get("iterations") == 30:
                    pub_100_30[q] = int(r["success"])

    ctx = dict(task="pusht", device=device, model=model)
    native = NativeAdapter(None, ctx, "pusht", {"native_action_stats": SCALERS}, REPO_AP)
    facade = SimpleNamespace(np=np, runtime=environments)

    n_repro = 24
    rows = PROTOCOL["studies"]["pusht"]["confirm"][:n_repro]
    budget_steps = PROTOCOL["studies"]["pusht"]["budget"]  # 280

    with h5py.File(DATASET, "r") as h:
        lengths = np.asarray(h["ep_len"], np.int64)
        offsets = np.asarray(h["ep_offset"], np.int64)
        latents = np.load(CACHE_PATH, mmap_mode="r")
        # Keep bank on CPU or MPS: let's check memory! 520,071 x 3 x 192 x 4 bytes = 1.2 GB! Fits easily on MPS!
        bank = ObservationBank(dict(lengths=lengths, offsets=offsets), latents, keep_eps, 5, np.ones(3, np.float32), device)
        target_cache = {}

        def get_target_emb(idx):
            idx = int(idx)
            if idx not in target_cache:
                rgb_t = np.ascontiguousarray(h["pixels"][idx])
                target_cache[idx] = native.encode_rgb(rgb_t).detach().cpu()
            return target_cache[idx].to(device)

        repro_records = []
        for ordinal, row in enumerate(rows):
            states = {
                int(row["global_start"]): np.asarray(h["state"][int(row["global_start"])], np.float32),
                int(row["global_goal"]): np.asarray(h["state"][int(row["global_goal"])], np.float32),
            }
            goal_rgb = np.ascontiguousarray(h["pixels"][int(row["global_goal"])])
            goal_retr = encode_retrieval_mps(model, goal_rgb[None], device)

            for iters in (10, 30):
                env, obs, info, true_goal = environments._make_live({"task": "pusht", "arrays": {"states": states}}, row)
                try:
                    low, high = env.action_space.low.copy(), env.action_space.high.copy()
                    raw_bounds = np.stack((low, high)).astype(np.float32)
                    norm_bounds = native.scaler.transform(raw_bounds).astype(np.float32)
                    prior = np.zeros((BLOCK, native.action_dim), np.float32)
                    raw_prior = native.scaler.inverse_transform(prior).astype(np.float32)
                    eff_prior = np.clip(raw_prior, raw_bounds[0], raw_bounds[1]).astype(np.float32)
                    if not np.array_equal(eff_prior, raw_prior):
                        prior = native.scaler.transform(eff_prior).astype(np.float32)

                    obs, info, prelude, _ = apply_prelude(facade, "pusht", env, obs, info, true_goal, np.empty((0, 2), np.float32))
                    gen_cpu = torch.Generator(device="cpu").manual_seed(query_seed("pusht", ordinal))
                    success = prelude["success"]
                    stopped = prelude["terminal_without_success"]
                    steps_taken = 0
                    decisions = 0
                    pred_blocks = 0
                    t_ep = time.perf_counter()

                    while not success and not stopped and steps_taken < budget_steps:
                        rgb = np.ascontiguousarray(env.render())
                        cur_retr = encode_retrieval_mps(model, rgb[None], device)
                        rem = max(5, int(row["horizon"]) - steps_taken)
                        support, _ = bank.nearest_topk(cur_retr, goal_retr, rem, 8)
                        s1 = int(support[0, 0])
                        cur_score = native.encode_rgb(rgb)
                        tgt_score = get_target_emb(s1 + BLOCK)
                        proposed, det = run_cem_configurable(
                            native, rgb, cur_score, tgt_score, gen_cpu, prior, norm_bounds, raw_bounds, iters
                        )
                        if not det["improved"]:
                            proposed = eff_prior.copy()
                        decisions += 1
                        pred_blocks += det["predictor_blocks"]
                        for act in proposed:
                            obs, _, term, trunc, info = env.step(act.copy())
                            success = bool(environments._success_now("pusht", obs, info, true_goal, False, False))
                            stopped = bool((term or trunc) and not success)
                            steps_taken += 1
                            if success or stopped or steps_taken >= budget_steps:
                                break
                    dt_ep = time.perf_counter() - t_ep
                finally:
                    env.close()

                rec = {
                    "source_type": "new_simulator_rollout",
                    "task": "pusht",
                    "memory_fraction": 0.25,
                    "query_ordinal": ordinal,
                    "episode_id": int(row["episode"]),
                    "condition": "clean",
                    "iterations": iters,
                    "success": int(success),
                    "primitive_steps": steps_taken,
                    "decisions": decisions,
                    "prediction_blocks": pred_blocks,
                    "elapsed_sec": round(dt_ep, 3),
                    "published_mem25_iter30_succ": pub_25[ordinal],
                }
                repro_records.append(rec)
            target_cache.clear()
            r10, r30 = repro_records[-2], repro_records[-1]
            print(
                f"Query {ordinal:02d} (ep {row['episode']}): "
                f"local_10={r10['success']} ({r10['primitive_steps']} st, {r10['elapsed_sec']:.1f}s) | "
                f"local_30={r30['success']} ({r30['primitive_steps']} st, {r30['elapsed_sec']:.1f}s) | "
                f"pub_mem25_30={pub_25[ordinal]}",
                flush=True,
            )

    with open(OUT_DIR / "pusht_mem25_repro_24q.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(repro_records[0].keys()))
        w.writeheader()
        w.writerows(repro_records)

    r10_list = [r for r in repro_records if r["iterations"] == 10]
    r30_list = [r for r in repro_records if r["iterations"] == 30]
    s10 = sum(r["success"] for r in r10_list)
    s30 = sum(r["success"] for r in r30_list)
    spub = sum(r["published_mem25_iter30_succ"] for r in r30_list)
    agree = sum(r["success"] == r["published_mem25_iter30_succ"] for r in r30_list)
    b1 = sum(a["success"] == 1 and b["success"] == 1 for a, b in zip(r10_list, r30_list))
    o10 = sum(a["success"] == 1 and b["success"] == 0 for a, b in zip(r10_list, r30_list))
    o30 = sum(a["success"] == 0 and b["success"] == 1 for a, b in zip(r10_list, r30_list))
    b0 = sum(a["success"] == 0 and b["success"] == 0 for a, b in zip(r10_list, r30_list))

    summary = {
        "source_type": "new_simulator_rollout",
        "n_queries": n_repro,
        "memory_fraction": 0.25,
        "local_iter10_succ": s10,
        "local_iter10_rate_pct": round(100.0 * s10 / n_repro, 2),
        "local_iter30_succ": s30,
        "local_iter30_rate_pct": round(100.0 * s30 / n_repro, 2),
        "published_mem25_iter30_succ": spub,
        "published_mem25_iter30_rate_pct": round(100.0 * spub / n_repro, 2),
        "episode_agreement_local30_vs_pub30": f"{agree}/{n_repro}",
        "paired_10_vs_30": {"both_succ": b1, "only_10": o10, "only_30": o30, "both_fail": b0},
        "mean_blocks_10": round(sum(r["prediction_blocks"] for r in r10_list) / n_repro, 1),
        "mean_blocks_30": round(sum(r["prediction_blocks"] for r in r30_list) / n_repro, 1),
        "mean_wall_sec_10": round(sum(r["elapsed_sec"] for r in r10_list) / n_repro, 2),
        "mean_wall_sec_30": round(sum(r["elapsed_sec"] for r in r30_list) / n_repro, 2),
    }
    (OUT_DIR / "pusht_mem25_repro_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("LOCAL REPRO SUMMARY:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
