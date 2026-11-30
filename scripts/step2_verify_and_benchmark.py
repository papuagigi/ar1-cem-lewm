"""Step 2: Verify read-only Push-T official assets, episode splits, and MPS/CPU speed & parity."""
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("OMP_NUM_THREADS", "4")

REPO_AP = Path("repos/Aim-Short-to-Reach-Far/code/ap").resolve()
sys.path.insert(0, str(REPO_AP))

import hdf5plugin  # noqa: F401
import h5py
import numpy as np
import torch
from anchored_planning.model import load_model, _encode_pixels
from anchored_planning.native_adapter import NativeAdapter
from anchored_planning import environments

WEIGHTS = Path("/Users/juyeonkim/grad-project-cache/stable-wm/hf_pusht/weights.pt")
DATASET = Path("/Users/juyeonkim/grad-project-cache/stable-wm/datasets/pusht_expert_train.h5")
PROTOCOL = json.loads((REPO_AP / "protocols/main.json").read_text())
SCALERS = json.loads((REPO_AP / "protocols/scalers.json").read_text())


def main():
    torch.set_num_threads(4)
    print("PyTorch version:", torch.__version__, "MPS available:", torch.backends.mps.is_available())

    with h5py.File(DATASET, "r") as h:
        lengths = np.asarray(h["ep_len"], np.int64)
        offsets = np.asarray(h["ep_offset"], np.int64)
        n_rows = len(h["pixels"])
        n_eps = len(lengths)
        sample_frames = np.asarray(h["pixels"][:256])
        s0 = np.asarray(h["state"][0], np.float64)
        g0 = np.asarray(h["state"][140], np.float64)

    train_eps = set(PROTOCOL["bank_train_episodes"]["pusht"])
    confirm_eps = {q["episode"] for q in PROTOCOL["studies"]["pusht"]["confirm"]}
    removed_eps = set(PROTOCOL["removed_memory_episodes"]["pusht"])
    all_eps = set(range(n_eps))
    heldout_eps = sorted(all_eps - train_eps - confirm_eps - removed_eps)
    eligible_heldout = [e for e in heldout_eps if lengths[e] >= 150]

    train_frames = int(sum(lengths[e] for e in train_eps))
    # Check nested 25% memory subset size (seed 26091600 per IMPLEMENTATION.md)
    active = np.array(sorted(train_eps), dtype=np.int64)
    keep_25 = np.random.default_rng(26091600).permutation(active)[: int(len(active) * 0.25)]
    frames_25 = int(sum(lengths[e] for e in keep_25))
    keep_10 = np.random.default_rng(26091600).permutation(active)[: int(len(active) * 0.10)]
    frames_10 = int(sum(lengths[e] for e in keep_10))

    print(f"Dataset rows={n_rows}, episodes={n_eps}")
    print(f"Train bank episodes={len(train_eps)} ({train_frames:,} frames)")
    print(f"  25% bank={len(keep_25)} eps ({frames_25:,} frames), 10% bank={len(keep_10)} eps ({frames_10:,} frames)")
    print(f"AP confirm episodes={len(confirm_eps)}, disjoint unused heldout={len(heldout_eps)} (eligible len>=150: {len(eligible_heldout)})")

    # Benchmark CPU vs MPS encoding and predictor rollout
    model_cpu = load_model(WEIGHTS, torch.device("cpu"))
    t0 = time.perf_counter()
    emb_cpu = _encode_pixels(model_cpu, sample_frames[:32], torch.device("cpu")).cpu().numpy()
    dt_cpu = time.perf_counter() - t0
    print(f"CPU encode 32 frames: {dt_cpu:.3f}s ({32/dt_cpu:.1f} img/s)")

    mps_info = {}
    if torch.backends.mps.is_available():
        dev_mps = torch.device("mps")
        model_mps = load_model(WEIGHTS, dev_mps)
        # Warmup
        _ = _encode_pixels(model_mps, sample_frames[:16], dev_mps)
        torch.mps.synchronize()
        t0 = time.perf_counter()
        emb_mps_32 = _encode_pixels(model_mps, sample_frames[:32], dev_mps).cpu().numpy()
        torch.mps.synchronize()
        max_diff = float(np.max(np.abs(emb_cpu - emb_mps_32)))

        t1 = time.perf_counter()
        _ = _encode_pixels(model_mps, sample_frames, dev_mps)
        torch.mps.synchronize()
        dt_mps = time.perf_counter() - t1
        ips_mps = 256.0 / dt_mps
        print(f"MPS FP32 encode 256 frames: {dt_mps:.3f}s ({ips_mps:.1f} img/s), max_abs_diff vs CPU={max_diff:.2e}")

        # Test FP16 autocast speed & retrieval accuracy on MPS
        with torch.no_grad():
            px = torch.from_numpy(np.ascontiguousarray(sample_frames)).permute(0, 3, 1, 2).unsqueeze(1).to(dev_mps)
            with torch.autocast(device_type="mps", dtype=torch.float16):
                _ = model_mps.encode(px[:16])
            torch.mps.synchronize()
            t2 = time.perf_counter()
            with torch.autocast(device_type="mps", dtype=torch.float16):
                emb_fp16 = model_mps.encode(px).float()[:, 0].cpu().numpy()
            torch.mps.synchronize()
            dt_fp16 = time.perf_counter() - t2
            ips_fp16 = 256.0 / dt_fp16
            emb_fp32_all = _encode_pixels(model_mps, sample_frames, dev_mps).cpu().numpy()
            diff_fp16 = float(np.max(np.abs(emb_fp32_all - emb_fp16)))
            print(f"MPS FP16 autocast encode 256 frames: {dt_fp16:.3f}s ({ips_fp16:.1f} img/s), max_diff vs FP32={diff_fp16:.4f}")

        # Benchmark 1 CEM decision (30 iterations x 300 samples) on CPU vs MPS
        for dev_name, dev, mdl in [("cpu", torch.device("cpu"), model_cpu), ("mps", dev_mps, model_mps)]:
            ctx = dict(task="pusht", device=dev, model=mdl)
            nat = NativeAdapter(None, ctx, "pusht", {"native_action_stats": SCALERS}, REPO_AP)
            rgb = sample_frames[0]
            cur = nat.encode_rgb(rgb)
            tgt = nat.encode_rgb(sample_frames[5])
            px_t = nat.pixels(rgb)
            act = torch.zeros((1, 300, 1, 10), dtype=torch.float32, device=dev)
            info = dict(pixels=px_t[:, None].expand(-1, 300, -1, -1, -1, -1),
                        current_latent=cur[:, None, None, :].expand(-1, 300, -1, -1),
                        subgoal_latent=tgt[:, None, :].expand(-1, 300, -1))
            _ = nat.latent_cost.get_cost(dict(info), act)
            if dev_name == "mps":
                torch.mps.synchronize()
            t3 = time.perf_counter()
            for _ in range(30):
                info_i = dict(pixels=px_t[:, None].expand(-1, 300, -1, -1, -1, -1),
                              current_latent=cur[:, None, None, :].expand(-1, 300, -1, -1),
                              subgoal_latent=tgt[:, None, :].expand(-1, 300, -1))
                _ = nat.latent_cost.get_cost(info_i, act)
            if dev_name == "mps":
                torch.mps.synchronize()
            dt_cem = time.perf_counter() - t3
            print(f"{dev_name.upper()} 30-iter CEM predictor cost: {dt_cem*1000:.1f} ms/decision")
            mps_info[f"{dev_name}_cem30_ms"] = round(dt_cem * 1000, 2)

    # Test PushT simulator instantiation and 5-step execution
    row_dummy = {"global_start": 0, "global_goal": 140, "environment_seed": 26101391}
    env, obs, info, goal = environments._make_live(
        {"task": "pusht", "arrays": {"states": {0: s0, 140: g0}}}, row_dummy
    )
    frame0 = env.render()
    for _ in range(5):
        obs, _, term, trunc, info = env.step(env.action_space.sample())
    env.close()
    print("PushT simulator test OK! Rendered frame shape:", frame0.shape, "dtype:", frame0.dtype)

    summary = {
        "n_rows": n_rows,
        "n_episodes": n_eps,
        "train_bank_episodes": len(train_eps),
        "train_bank_frames": train_frames,
        "bank_25pct_episodes": len(keep_25),
        "bank_25pct_frames": frames_25,
        "bank_10pct_episodes": len(keep_10),
        "bank_10pct_frames": frames_10,
        "ap_confirm_episodes": len(confirm_eps),
        "unused_heldout_episodes": len(heldout_eps),
        "eligible_heldout_H140": len(eligible_heldout),
        "benchmarks": mps_info,
    }
    Path("results/asset_and_runtime_check.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
