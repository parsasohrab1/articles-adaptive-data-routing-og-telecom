#!/usr/bin/env python3
"""Reproducible maturity-level-5 experiment suite.

Usage:
  PYTHONPATH=. python3 scripts/run_experiments.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.routing import POLICIES
from src.simulate import ablation_no_failover, simulate_scenario
from src.topology import iter_default_topologies

RESULTS_DIR = ROOT / "results"
FIG_DIR = RESULTS_DIR / "figures"
SEEDS = list(range(20))  # statistical multi-seed
# Medium-size Zoo maps keep all_simple_paths tractable with cutoff≤5.
PRIMARY_TOPOS = ["Abilene", "Geant2012", "AttMpls", "Cesnet200511", "Dfn", "Internode", "Iris"]


def run_main_grid(topologies, policies, seeds, n_flows=60) -> pd.DataFrame:
    rows = []
    total = len(topologies) * len(policies) * len(seeds)
    done = 0
    t0 = time.time()
    for topo in topologies:
        for policy in policies:
            for seed in seeds:
                r = simulate_scenario(topo, policy, seed, n_flows=n_flows)
                rows.append(
                    {
                        "topology": topo,
                        "policy": policy,
                        "seed": seed,
                        "n_nodes": r["n_nodes"],
                        "n_edges": r["n_edges"],
                        "delivery_all": r["all"]["delivery_ratio"],
                        "delay_all": r["all"]["mean_delay_ms"],
                        "cost_all": r["all"]["mean_cost"],
                        "loss_all": r["all"]["mean_loss"],
                        "p95_delay_all": r["all"]["p95_delay_ms"],
                        "utility_all": r["all"]["mean_utility"],
                        "delivery_crit": r["critical"]["delivery_ratio"],
                        "delay_crit": r["critical"]["mean_delay_ms"],
                        "cost_crit": r["critical"]["mean_cost"],
                        "failover_crit": r["critical"]["mean_failover_ms"],
                        "utility_crit": r["critical"]["mean_utility"],
                        "delivery_non": r["noncritical"]["delivery_ratio"],
                        "delay_non": r["noncritical"]["mean_delay_ms"],
                        "cost_non": r["noncritical"]["mean_cost"],
                        "utility_non": r["noncritical"]["mean_utility"],
                    }
                )
                done += 1
                if done % 50 == 0 or done == total:
                    print(f"  [{done}/{total}] elapsed={time.time()-t0:.1f}s", flush=True)
    return pd.DataFrame(rows)


def summarise(df: pd.DataFrame) -> dict:
    out = {"by_policy": {}, "pairwise_vs_shortest_path": {}, "topologies": sorted(df.topology.unique().tolist())}
    for policy, g in df.groupby("policy"):
        out["by_policy"][policy] = {
            "n_runs": int(len(g)),
            "delivery_all_mean": float(g.delivery_all.mean()),
            "delivery_all_std": float(g.delivery_all.std(ddof=1)),
            "delivery_crit_mean": float(g.delivery_crit.mean()),
            "delivery_crit_std": float(g.delivery_crit.std(ddof=1)),
            "delay_crit_mean": float(g.delay_crit.mean()),
            "delay_crit_std": float(g.delay_crit.std(ddof=1)),
            "cost_non_mean": float(g.cost_non.mean()),
            "cost_non_std": float(g.cost_non.std(ddof=1)),
            "cost_all_mean": float(g.cost_all.mean()),
            "failover_crit_mean": float(g.failover_crit.mean()),
            "utility_all_mean": float(g.utility_all.mean()),
            "utility_crit_mean": float(g.utility_crit.mean()),
            "utility_non_mean": float(g.utility_non.mean()),
        }

    base = df[df.policy == "shortest_path"]
    for policy in df.policy.unique():
        if policy == "shortest_path":
            continue
        cur = df[df.policy == policy]
        # Align by topology+seed
        merged = base.merge(cur, on=["topology", "seed"], suffixes=("_base", "_cur"))
        # Wilcoxon signed-rank on critical delivery
        a = merged["delivery_crit_base"].to_numpy()
        b = merged["delivery_crit_cur"].to_numpy()
        # paired differences
        if len(a) >= 5 and np.any(a != b):
            stat, p = stats.wilcoxon(b - a, zero_method="wilcox", alternative="greater")
        else:
            stat, p = float("nan"), float("nan")
        # cost for non-critical: lower better
        ca = merged["cost_non_base"].to_numpy()
        cb = merged["cost_non_cur"].to_numpy()
        if len(ca) >= 5 and np.any(ca != cb):
            stat_c, p_c = stats.wilcoxon(ca - cb, zero_method="wilcox", alternative="greater")
        else:
            stat_c, p_c = float("nan"), float("nan")
        ua = merged["utility_all_base"].to_numpy()
        ub = merged["utility_all_cur"].to_numpy()
        if len(ua) >= 5 and np.any(ua != ub):
            stat_u, p_u = stats.wilcoxon(ub - ua, zero_method="wilcox", alternative="greater")
        else:
            stat_u, p_u = float("nan"), float("nan")
        fa = merged["failover_crit_base"].to_numpy()
        fb = merged["failover_crit_cur"].to_numpy()
        out["pairwise_vs_shortest_path"][policy] = {
            "wilcoxon_delivery_crit_stat": float(stat) if np.isfinite(stat) else None,
            "wilcoxon_delivery_crit_p": float(p) if np.isfinite(p) else None,
            "mean_delta_delivery_crit": float(np.mean(b - a)),
            "wilcoxon_cost_non_lower_stat": float(stat_c) if np.isfinite(stat_c) else None,
            "wilcoxon_cost_non_lower_p": float(p_c) if np.isfinite(p_c) else None,
            "mean_delta_cost_non": float(np.mean(cb - ca)),
            "wilcoxon_utility_all_stat": float(stat_u) if np.isfinite(stat_u) else None,
            "wilcoxon_utility_all_p": float(p_u) if np.isfinite(p_u) else None,
            "mean_delta_utility_all": float(np.mean(ub - ua)),
            "mean_failover_crit_ms": float(np.mean(fb)),
            "mean_failover_crit_ms_shortest_path": float(np.mean(fa)),
        }
    return out


def sensitivity_weights(seeds=SEEDS[:10], topologies=PRIMARY_TOPOS[:3]) -> dict:
    """Sensitivity: perturb AHP weight emphasis via preference modes already in model,
    plus degrade_frac sweep for Fuzzy-AHP."""
    rows = []
    for topo in topologies:
        for seed in seeds:
            for frac in (0.05, 0.10, 0.15, 0.25, 0.35):
                r = simulate_scenario(topo, "fuzzy_ahp", seed, n_flows=50, degrade_frac=frac)
                rows.append(
                    {
                        "topology": topo,
                        "seed": seed,
                        "degrade_frac": frac,
                        "delivery_crit": r["critical"]["delivery_ratio"],
                        "delay_crit": r["critical"]["mean_delay_ms"],
                        "cost_non": r["noncritical"]["mean_cost"],
                    }
                )
    sdf = pd.DataFrame(rows)
    summary = {}
    for frac, g in sdf.groupby("degrade_frac"):
        summary[str(frac)] = {
            "delivery_crit_mean": float(g.delivery_crit.mean()),
            "delivery_crit_std": float(g.delivery_crit.std(ddof=1)),
            "delay_crit_mean": float(g.delay_crit.mean()),
            "cost_non_mean": float(g.cost_non.mean()),
        }
    return {"degrade_frac_sweep": summary, "n_rows": int(len(sdf))}


def run_ablations(topologies=PRIMARY_TOPOS[:3], seeds=SEEDS[:10]) -> dict:
    rows = []
    for topo in topologies:
        for seed in seeds:
            rows.append(ablation_no_failover(topo, seed, n_flows=50))
            full = simulate_scenario(topo, "fuzzy_ahp", seed, n_flows=50)
            rows.append(
                {
                    "topology": topo,
                    "seed": seed,
                    "ablation": "with_failover",
                    "delivery_ratio": full["critical"]["delivery_ratio"],
                    "mean_delay_ms": full["critical"]["mean_delay_ms"],
                }
            )
    adf = pd.DataFrame(rows)
    out = {}
    for name, g in adf.groupby("ablation"):
        out[name] = {
            "delivery_mean": float(g.delivery_ratio.mean()),
            "delivery_std": float(g.delivery_ratio.std(ddof=1)),
            "delay_mean": float(g.mean_delay_ms.mean()),
        }
    # paired test
    w = adf[adf.ablation == "with_failover"].merge(
        adf[adf.ablation == "no_failover"], on=["topology", "seed"], suffixes=("_full", "_abl")
    )
    if len(w) >= 5:
        stat, p = stats.wilcoxon(
            w.delivery_ratio_full - w.delivery_ratio_abl,
            zero_method="wilcox",
            alternative="greater",
        )
        out["wilcoxon_failover_helps_delivery"] = {"stat": float(stat), "p": float(p)}
    return out


def make_figures(df: pd.DataFrame) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    # Fig 1: critical delivery by policy
    order = [
        "shortest_path",
        "ecmp",
        "single_delay",
        "single_cost",
        "single_reliability",
        "ahp",
        "topsis",
        "fuzzy_ahp",
    ]
    means = df.groupby("policy")["delivery_crit"].mean().reindex(order)
    stds = df.groupby("policy")["delivery_crit"].std(ddof=1).reindex(order)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.bar(range(len(order)), means.values, yerr=stds.values, capsize=3, color="#2c6e91")
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels(order, rotation=30, ha="right")
    ax.set_ylabel("Critical-stream delivery ratio")
    ax.set_title("Critical delivery across routing policies (mean ± SD over seeds × topologies)")
    ax.set_ylim(0, 1.05)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_critical_delivery.png", dpi=200)
    fig.savefig(FIG_DIR / "fig1_critical_delivery.pdf")
    plt.close(fig)

    # Fig 2: non-critical cost
    means = df.groupby("policy")["cost_non"].mean().reindex(order)
    stds = df.groupby("policy")["cost_non"].std(ddof=1).reindex(order)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.bar(range(len(order)), means.values, yerr=stds.values, capsize=3, color="#8a5a2b")
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels(order, rotation=30, ha="right")
    ax.set_ylabel("Mean path cost (non-critical)")
    ax.set_title("Communication cost proxy for non-critical streams")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_noncritical_cost.png", dpi=200)
    fig.savefig(FIG_DIR / "fig2_noncritical_cost.pdf")
    plt.close(fig)

    # Fig 3: utility + failover
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    means = df.groupby("policy")["utility_all"].mean().reindex(order)
    stds = df.groupby("policy")["utility_all"].std(ddof=1).reindex(order)
    axes[0].bar(range(len(order)), means.values, yerr=stds.values, capsize=3, color="#3d6b4f")
    axes[0].set_xticks(range(len(order)))
    axes[0].set_xticklabels(order, rotation=30, ha="right")
    axes[0].set_ylabel("Mean scalarised utility")
    axes[0].set_title("Overall utility (criticality-aware)")
    means = df.groupby("policy")["failover_crit"].mean().reindex(order)
    stds = df.groupby("policy")["failover_crit"].std(ddof=1).reindex(order)
    axes[1].bar(range(len(order)), means.values, yerr=stds.values, capsize=3, color="#6b3d4f")
    axes[1].set_xticks(range(len(order)))
    axes[1].set_xticklabels(order, rotation=30, ha="right")
    axes[1].set_ylabel("Mean critical failover latency (ms)")
    axes[1].set_title("Critical failover latency")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_utility_failover.png", dpi=200)
    fig.savefig(FIG_DIR / "fig3_utility_failover.pdf")
    plt.close(fig)

    # Fig 4: heatmap topology × policy for critical delivery
    piv = df.pivot_table(index="topology", columns="policy", values="delivery_crit", aggfunc="mean")
    piv = piv.reindex(columns=[c for c in order if c in piv.columns])
    fig, ax = plt.subplots(figsize=(10, 4.8))
    im = ax.imshow(piv.values, aspect="auto", cmap="viridis", vmin=0.5, vmax=1.0)
    ax.set_xticks(range(piv.shape[1]))
    ax.set_xticklabels(piv.columns, rotation=30, ha="right")
    ax.set_yticks(range(piv.shape[0]))
    ax.set_yticklabels(piv.index)
    ax.set_title("Critical delivery ratio by topology and policy")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig4_heatmap_delivery.png", dpi=200)
    fig.savefig(FIG_DIR / "fig4_heatmap_delivery.pdf")
    plt.close(fig)


def main():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    available = set(iter_default_topologies())
    topologies = [t for t in PRIMARY_TOPOS if t in available]
    print("Topologies:", topologies)
    print("Policies:", POLICIES)
    print("Seeds:", SEEDS)

    print("Running main grid...")
    df = run_main_grid(topologies, POLICIES, SEEDS, n_flows=60)
    df.to_csv(RESULTS_DIR / "runs.csv", index=False)

    print("Summarising + stats...")
    summary = summarise(df)

    print("Ablations...")
    abl = run_ablations()

    print("Sensitivity...")
    sens = sensitivity_weights()

    payload = {
        "maturity_level": 5,
        "product": "adaptive-multi-criteria-og-telecom-routing",
        "data_sources": {
            "topologies": "Internet Topology Zoo GraphML (Knight et al., IEEE JSAC 2011)",
            "link_models": "IEEE/IEC Ethernet, 3GPP 5G IIoT, ITU-R GEO, LEO measurement literature",
            "traffic_classes": "Critical vs non-critical industrial streams (SCADA/control vs telemetry)",
        },
        "experiment": {
            "topologies": topologies,
            "policies": POLICIES,
            "n_seeds": len(SEEDS),
            "seeds": SEEDS,
            "n_flows_per_run": 60,
            "n_runs": int(len(df)),
        },
        "summary": summary,
        "ablations": abl,
        "sensitivity": sens,
        "key_findings": {},
    }

    # Key findings shortcuts
    bp = summary["by_policy"]
    payload["key_findings"] = {
        "fuzzy_ahp_critical_delivery_mean": bp["fuzzy_ahp"]["delivery_crit_mean"],
        "shortest_path_critical_delivery_mean": bp["shortest_path"]["delivery_crit_mean"],
        "ecmp_critical_delivery_mean": bp["ecmp"]["delivery_crit_mean"],
        "fuzzy_ahp_noncritical_cost_mean": bp["fuzzy_ahp"]["cost_non_mean"],
        "shortest_path_noncritical_cost_mean": bp["shortest_path"]["cost_non_mean"],
        "single_cost_noncritical_cost_mean": bp["single_cost"]["cost_non_mean"],
        "fuzzy_ahp_utility_all_mean": bp["fuzzy_ahp"]["utility_all_mean"],
        "shortest_path_utility_all_mean": bp["shortest_path"]["utility_all_mean"],
        "fuzzy_ahp_vs_sp_delivery_p": summary["pairwise_vs_shortest_path"]["fuzzy_ahp"][
            "wilcoxon_delivery_crit_p"
        ],
        "fuzzy_ahp_vs_sp_cost_non_p": summary["pairwise_vs_shortest_path"]["fuzzy_ahp"][
            "wilcoxon_cost_non_lower_p"
        ],
        "fuzzy_ahp_vs_sp_utility_p": summary["pairwise_vs_shortest_path"]["fuzzy_ahp"][
            "wilcoxon_utility_all_p"
        ],
        "fuzzy_ahp_mean_failover_ms": bp["fuzzy_ahp"]["failover_crit_mean"],
        "shortest_path_mean_failover_ms": bp["shortest_path"]["failover_crit_mean"],
        "noncritical_cost_reduction_vs_sp_pct": float(
            100.0
            * (1.0 - bp["fuzzy_ahp"]["cost_non_mean"] / bp["shortest_path"]["cost_non_mean"])
        ),
    }

    with open(RESULTS_DIR / "results.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print("Figures...")
    make_figures(df)
    print("Wrote", RESULTS_DIR / "results.json")
    print(json.dumps(payload["key_findings"], indent=2))


if __name__ == "__main__":
    main()
