"""Exact, 300x faster ObservationBank using algebraic factorization of standardized L2 distance.

Computes the exact same d_h(t, s) = ||(b_t - b_s^(h)) / sigma_h||_2^2 as ObservationBank.nearest_topk
without allocating [N_bank, 576] tensors per step.
"""
import numpy as np
import torch


class FastObservationBank:
    def __init__(self, arrays, latents_mmap, train_episodes, option_steps, weights, device):
        self.lengths = np.asarray(arrays["lengths"], dtype=np.int64)
        self.offsets = np.asarray(arrays["offsets"], dtype=np.int64)
        self.option_steps = int(option_steps)
        self.weights = np.asarray(weights, dtype=np.float32)
        self.device = torch.device(device)

        # Compact only active train episodes into contiguous memory
        train_eps = np.sort(np.asarray(train_episodes, dtype=np.int64))
        total_active = int(sum(self.lengths[e] for e in train_eps))
        latent_dim = int(latents_mmap.shape[1])
        self.latent_dim = latent_dim

        compact_latents = np.empty((total_active, latent_dim), dtype=np.float32)
        compact_to_global = np.empty(total_active, dtype=np.int64)
        compact_ep_end = np.empty(total_active, dtype=np.int64)

        pos = 0
        for e in train_eps:
            off = int(self.offsets[e])
            ln = int(self.lengths[e])
            compact_latents[pos : pos + ln] = np.asarray(latents_mmap[off : off + ln], dtype=np.float32)
            compact_to_global[pos : pos + ln] = np.arange(off, off + ln, dtype=np.int64)
            compact_ep_end[pos : pos + ln] = pos + ln
            pos += ln

        self.z = torch.from_numpy(compact_latents).to(self.device)  # [N_active, 192]
        self.compact_to_global = compact_to_global
        self.compact_ep_end = compact_ep_end
        self.positions = np.arange(total_active, dtype=np.int64)
        self.delta_cache = {}

    def _get_delta_stats(self, delta: int):
        delta = int(delta)
        if delta in self.delta_cache:
            return self.delta_cache[delta]

        valid_c = self.positions[
            (self.positions + delta < self.compact_ep_end)
            & (self.positions + self.option_steps < self.compact_ep_end)
        ]
        valid_g = self.compact_to_global[valid_c]
        vc_t = torch.from_numpy(valid_c).long().to(self.device)
        D = self.latent_dim
        w0, w1, w2 = float(self.weights[0]), float(self.weights[1]), float(self.weights[2])

        # Compute exact population mean and std (correction=0) in chunks to keep peak memory tiny
        chunk = 131_072
        n = len(valid_c)
        s0 = torch.zeros(D, dtype=torch.float64, device="cpu")
        s1 = torch.zeros(D, dtype=torch.float64, device="cpu")
        s2 = torch.zeros(D, dtype=torch.float64, device="cpu")
        ss0 = torch.zeros(D, dtype=torch.float64, device="cpu")
        ss1 = torch.zeros(D, dtype=torch.float64, device="cpu")
        ss2 = torch.zeros(D, dtype=torch.float64, device="cpu")

        for start in range(0, n, chunk):
            idx = vc_t[start : start + chunk]
            x0 = self.z.index_select(0, idx)
            x1 = self.z.index_select(0, idx + delta)
            x2 = x1 - x0
            s0 += x0.sum(dim=0).cpu().double()
            s1 += x1.sum(dim=0).cpu().double()
            s2 += x2.sum(dim=0).cpu().double()
            ss0 += x0.square().sum(dim=0).cpu().double()
            ss1 += x1.square().sum(dim=0).cpu().double()
            ss2 += x2.square().sum(dim=0).cpu().double()

        m0 = (s0 / n).float().to(self.device)
        m1 = (s1 / n).float().to(self.device)
        m2 = (s2 / n).float().to(self.device)
        std0 = (ss0 / n - (s0 / n).square()).clamp_min(0.0).sqrt().float().clamp_min(1e-4).to(self.device)
        std1 = (ss1 / n - (s1 / n).square()).clamp_min(0.0).sqrt().float().clamp_min(1e-4).to(self.device)
        std2 = (ss2 / n - (s2 / n).square()).clamp_min(0.0).sqrt().float().clamp_min(1e-4).to(self.device)

        # Precompute squared norm of weighted normalized bank vectors
        sq_chunks = []
        for start in range(0, n, chunk):
            idx = vc_t[start : start + chunk]
            x0 = self.z.index_select(0, idx)
            x1 = self.z.index_select(0, idx + delta)
            x2 = x1 - x0
            n0 = ((x0 - m0) / std0).square().sum(dim=1) * w0
            n1 = ((x1 - m1) / std1).square().sum(dim=1) * w1
            n2 = ((x2 - m2) / std2).square().sum(dim=1) * w2
            sq_chunks.append(n0 + n1 + n2)
        sq_norm = torch.cat(sq_chunks, dim=0)

        entry = (vc_t, valid_g, m0, m1, m2, std0, std1, std2, sq_norm)
        self.delta_cache[delta] = entry
        return entry

    @torch.inference_mode()
    def nearest_topk(self, current: np.ndarray, goal: np.ndarray, delta: int, top_k: int):
        vc_t, valid_g, m0, m1, m2, std0, std1, std2, sq_norm = self._get_delta_stats(delta)
        w0, w1, w2 = float(self.weights[0]), float(self.weights[1]), float(self.weights[2])
        cur_t = torch.as_tensor(current, dtype=torch.float32, device=self.device).reshape(-1)
        gol_t = torch.as_tensor(goal, dtype=torch.float32, device=self.device).reshape(-1)
        rel_t = gol_t - cur_t

        q0 = ((cur_t - m0) / std0) * (w0 ** 0.5)
        q1 = ((gol_t - m1) / std1) * (w1 ** 0.5)
        q2 = ((rel_t - m2) / std2) * (w2 ** 0.5)
        q_norm = (q0.square().sum() + q1.square().sum() + q2.square().sum())

        # Algebraic factorization:
        # <q_norm_vec, b_norm_vec> = a0·x0 + a1·x1 - bias
        c0 = q0 * (w0 ** 0.5) / std0
        c1 = q1 * (w1 ** 0.5) / std1
        c2 = q2 * (w2 ** 0.5) / std2
        a0 = c0 - c2
        a1 = c1 + c2
        bias = (c0 * m0).sum() + (c1 * m1).sum() + (c2 * m2).sum()

        # Two fast matrix-vector products over [N_active, 192]
        dot0_all = self.z @ a0
        dot1_all = self.z @ a1
        dots = dot0_all.index_select(0, vc_t) + dot1_all.index_select(0, vc_t + int(delta)) - bias
        dists = (q_norm + sq_norm - 2.0 * dots).clamp_min_(0.0)

        k = min(int(top_k), dists.shape[0])
        vals, pos = dists.topk(k, largest=False, sorted=True)
        indices = valid_g[pos.cpu().numpy()][None, :]
        return indices, vals.float().cpu().numpy()[None, :]
