"""Step 1: Paired re-tabulation of public Anchored Planning per-episode CSVs.

Strictly separates published CSV re-aggregation from new simulator rollouts.
Outputs:
- results/public_reanalysis/paired_budget_turnovers.csv
- results/public_reanalysis/paired_main_controllers.csv
- results/public_reanalysis/query_repeatability_test.json
- results/public_reanalysis/provenance_manifest.json
"""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path("repos/Aim-Short-to-Reach-Far")
DATA_DIR = REPO_ROOT / "data"
OUT_DIR = Path("results/public_reanalysis")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def run():
    # 1. Load budget study episodes
    budget = defaultdict(dict)
    with open(DATA_DIR / "intervention_episodes.csv", newline="") as f:
        for row in csv.DictReader(f):
            if row["study"] == "budget":
                cfg = json.loads(row["configuration"])
                key = (row["task"], cfg["arm"], int(cfg["iterations"]), row["condition"])
                budget[key][int(row["query_ordinal"])] = (
                    int(row["success"]),
                    int(row["primitive_steps"]),
                    int(row["prediction_blocks"]),
                )

    budget_rows = []
    for task in ["pusht", "tworoom", "cube", "reacher"]:
        for arm in ["cem_observed", "cem_learned", "cem_final"]:
            for cond in ["clean", "prefix_a", "prefix_b"]:
                for it_a, it_b in [(1, 10), (2, 10), (5, 10), (10, 30), (5, 30)]:
                    da = budget[(task, arm, it_a, cond)]
                    db = budget[(task, arm, it_b, cond)]
                    n = len(da)
                    both_succ = only_a = only_b = both_fail = 0
                    blocks_a = blocks_b = steps_a = steps_b = 0
                    q_only_a, q_only_b = [], []
                    for q in sorted(da):
                        sa, sta, ba = da[q]
                        sb, stb, bb = db[q]
                        blocks_a += ba
                        blocks_b += bb
                        steps_a += sta
                        steps_b += stb
                        if sa == 1 and sb == 1:
                            both_succ += 1
                        elif sa == 1 and sb == 0:
                            only_a += 1
                            q_only_a.append(q)
                        elif sa == 0 and sb == 1:
                            only_b += 1
                            q_only_b.append(q)
                        else:
                            both_fail += 1
                    budget_rows.append({
                        "source_type": "public_csv_reanalysis",
                        "task": task,
                        "arm": arm,
                        "condition": cond,
                        "iter_a": it_a,
                        "iter_b": it_b,
                        "n_episodes": n,
                        "succ_a": both_succ + only_a,
                        "succ_b": both_succ + only_b,
                        "rate_a_pct": round(100.0 * (both_succ + only_a) / n, 4),
                        "rate_b_pct": round(100.0 * (both_succ + only_b) / n, 4),
                        "diff_b_minus_a_pp": round(100.0 * (only_b - only_a) / n, 4),
                        "both_succ": both_succ,
                        "only_a_succ": only_a,
                        "only_b_succ": only_b,
                        "both_fail": both_fail,
                        "turnover_total": only_a + only_b,
                        "mean_pred_blocks_a": round(blocks_a / n, 2),
                        "mean_pred_blocks_b": round(blocks_b / n, 2),
                        "block_ratio_b_over_a": round(blocks_b / max(1, blocks_a), 4),
                        "mean_steps_a": round(steps_a / n, 2),
                        "mean_steps_b": round(steps_b / n, 2),
                        "only_a_queries": ";".join(map(str, q_only_a)),
                        "only_b_queries": ";".join(map(str, q_only_b)),
                    })

    with open(OUT_DIR / "paired_budget_turnovers.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(budget_rows[0].keys()))
        w.writeheader()
        w.writerows(budget_rows)

    # 2. Permutation test for cross-condition repeatability of 10_only and 30_only queries
    rng = random.Random(20261130)
    repeatability = {}
    for task in ["pusht", "tworoom"]:
        conds = ["clean", "prefix_a", "prefix_b"]
        sets_10only = []
        sets_30only = []
        for c in conds:
            d10 = budget[(task, "cem_observed", 10, c)]
            d30 = budget[(task, "cem_observed", 30, c)]
            sets_10only.append({q for q in range(128) if d10[q][0] == 1 and d30[q][0] == 0})
            sets_30only.append({q for q in range(128) if d10[q][0] == 0 and d30[q][0] == 1})
        obs_pair_10 = (
            len(sets_10only[0] & sets_10only[1])
            + len(sets_10only[0] & sets_10only[2])
            + len(sets_10only[1] & sets_10only[2])
        )
        obs_pair_30 = (
            len(sets_30only[0] & sets_30only[1])
            + len(sets_30only[0] & sets_30only[2])
            + len(sets_30only[1] & sets_30only[2])
        )
        obs_total_same_dir = obs_pair_10 + obs_pair_30
        sizes_10 = [len(s) for s in sets_10only]
        sizes_30 = [len(s) for s in sets_30only]
        n_perm = 50000
        ge_count = 0
        universe = list(range(128))
        for _ in range(n_perm):
            sim = 0
            s10_p, s30_p = [], []
            for k in range(3):
                perm = rng.sample(universe, sizes_10[k] + sizes_30[k])
                s10_p.append(set(perm[: sizes_10[k]]))
                s30_p.append(set(perm[sizes_10[k] :]))
            sim += (
                len(s10_p[0] & s10_p[1])
                + len(s10_p[0] & s10_p[2])
                + len(s10_p[1] & s10_p[2])
                + len(s30_p[0] & s30_p[1])
                + len(s30_p[0] & s30_p[2])
                + len(s30_p[1] & s30_p[2])
            )
            if sim >= obs_total_same_dir:
                ge_count += 1
        repeatability[task] = {
            "counts_10only_per_condition": dict(zip(conds, sizes_10)),
            "counts_30only_per_condition": dict(zip(conds, sizes_30)),
            "observed_pairwise_same_direction_overlaps": obs_total_same_dir,
            "observed_10only_pairwise_overlaps": obs_pair_10,
            "observed_30only_pairwise_overlaps": obs_pair_30,
            "permutation_p_value": (ge_count + 1) / (n_perm + 1),
            "repeated_10only_queries": sorted(
                q for q in range(128) if sum(q in s for s in sets_10only) >= 2
            ),
            "repeated_30only_queries": sorted(
                q for q in range(128) if sum(q in s for s in sets_30only) >= 2
            ),
        }

    (OUT_DIR / "query_repeatability_test.json").write_text(
        json.dumps(repeatability, indent=2) + "\n"
    )

    # 3. Main controllers paired recount
    main_ep = defaultdict(lambda: defaultdict(dict))
    with open(DATA_DIR / "main_episodes.csv", newline="") as f:
        for row in csv.DictReader(f):
            main_ep[row["task"]][row["controller"]][(int(row["query_ordinal"]), row["condition"])] = (
                int(row["success"]),
                int(row["primitive_steps"]),
                int(row["prediction_blocks"]),
            )
    main_rows = []
    pairs = [
        ("AP-CEM", "CEM (final goal)"),
        ("AP-CEM", "LeWM planner"),
        ("AP-CEM", "CEM (learned target)"),
        ("AP-CEM", "AP-rank"),
        ("AP-CEM", "Direct"),
        ("AP-rank", "Direct"),
    ]
    for task in ["pusht", "tworoom", "cube", "reacher"]:
        for ca, cb in pairs:
            for cond in ["clean", "prefix_a", "prefix_b"]:
                b1 = oa = ob = b0 = 0
                for q in range(128):
                    sa = main_ep[task][ca][(q, cond)][0]
                    sb = main_ep[task][cb][(q, cond)][0]
                    if sa and sb:
                        b1 += 1
                    elif sa and not sb:
                        oa += 1
                    elif not sa and sb:
                        ob += 1
                    else:
                        b0 += 1
                main_rows.append({
                    "source_type": "public_csv_reanalysis",
                    "task": task,
                    "controller_a": ca,
                    "controller_b": cb,
                    "condition": cond,
                    "n_episodes": 128,
                    "both_succ": b1,
                    "only_a_succ": oa,
                    "only_b_succ": ob,
                    "both_fail": b0,
                    "rate_a_pct": round(100.0 * (b1 + oa) / 128, 4),
                    "rate_b_pct": round(100.0 * (b1 + ob) / 128, 4),
                })
    with open(OUT_DIR / "paired_main_controllers.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(main_rows[0].keys()))
        w.writeheader()
        w.writerows(main_rows)

    provenance = {
        "papers": {
            "lewm": {"arxiv": "2603.19312v3", "repo": "https://github.com/lucas-maes/le-wm", "commit": "8edfeb336732b5f3ce7b8b210d0ba370a09e2cac", "license": "CC BY 4.0 (paper), MIT (code)"},
            "anchored_planning": {"arxiv": "2609.30036v4", "repo": "https://github.com/daybraeklaxry/Aim-Short-to-Reach-Far", "commit": "984327424ca7a2e52c75a8279197750d9d0b7c8e", "license": "CC BY 4.0 (paper), MIT (code)"},
            "metro_wm": {"arxiv": "2609.31868v3", "repo": "https://github.com/SamsungLabs/metro-wm", "license": "CC BY-NC-SA 4.0 (paper)"},
        },
        "readonly_local_assets": {
            "pusht_weights": {
                "path": "/Users/juyeonkim/grad-project-cache/stable-wm/hf_pusht/weights.pt",
                "hf_repo": "quentinll/lewm-pusht",
                "hf_commit": "22b330c28c27ead4bfd1888615af1340e3fe9052",
                "sha256": "48938400ae3464c9680731287f583a9cb516f55a8ec64ea13a91be47fb15b607",
                "bytes": 72290721,
                "verified_match": True,
            },
            "pusht_config": {
                "path": "/Users/juyeonkim/grad-project-cache/stable-wm/hf_pusht/config.json",
                "sha256": "2564086e961e7b5c7c04dffc451091115b389a590645ff19653c64fd0bc16e09",
                "bytes": 1313,
            },
            "pusht_dataset_h5": {
                "path": "/Users/juyeonkim/grad-project-cache/stable-wm/datasets/pusht_expert_train.h5",
                "hf_repo": "datasets/quentinll/lewm-pusht",
                "hf_commit": "655cd446b9929369d7d406001da85c15d1457850",
                "bytes": 46300921856,
            },
        },
    }
    (OUT_DIR / "provenance_manifest.json").write_text(json.dumps(provenance, indent=2) + "\n")
    print("Repeatability test:", json.dumps(repeatability, indent=2))


if __name__ == "__main__":
    run()
