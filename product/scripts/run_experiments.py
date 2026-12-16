#!/usr/bin/env python3
"""Maturity level 5 shared-risk protection study on Topology Zoo graphs.

Usage:
  PYTHONPATH=. python3 scripts/run_experiments.py
  PYTHONPATH=. python3 scripts/run_experiments.py --quick
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.protect import (  # noqa: E402
    POLICIES,
    TARGET_UTIL,
    evaluate_failure,
    install_routes,
    prepare_instance,
    run_policy_on_failures,
    shared_beam_graph,
)
from src.topology import annotate_field_overlay, iter_default_topologies, load_graphml

RESULTS_DIR = ROOT / "results"
FIG_DIR = RESULTS_DIR / "figures"
PRIMARY_TOPOS = ["Abilene", "Geant2012", "AttMpls", "Cesnet200511", "Dfn", "Internode", "Iris"]
SEEDS = list(range(20))

DISPLAY = [
    "shortest_path",
    "ecmp",
    "single_cost",
    "ahp",
    "topsis",
    "fuzzy_ahp",
    "link_disjoint",
    "srcap_no_backup",
    "srcap_no_reserve",
    "srcap",
]


def _clean(value):
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_clean(v) for v in value]
    if isinstance(value, (np.floating, float)):
        number = float(value)
        return number if np.isfinite(number) else None
    if isinstance(value, (np.integer,)):
        return int(value)
    return value


def holm(pvalues: dict) -> dict:
    """Holm step-down adjusted p-values, keyed like the input."""
    pairs = [(name, p) for name, p in pvalues.items() if p is not None and np.isfinite(p)]
    pairs.sort(key=lambda item: item[1])
    m = len(pairs)
    adjusted = {name: None for name in pvalues}
    running = 0.0
    for rank, (name, p) in enumerate(pairs):
        step = min(1.0, (m - rank) * float(p))
        running = max(running, step)
        adjusted[name] = running
    return adjusted


def _wilcoxon_greater(diff: np.ndarray):
    diff = diff[np.isfinite(diff)]
    if len(diff) < 5 or not np.any(diff != 0):
        return None, None
    _stat, p = stats.wilcoxon(diff, zero_method="wilcox", alternative="greater")
    return float(_stat), float(p)


def run_grid(topologies, policies, seeds) -> pd.DataFrame:
    rows = []
    total = len(topologies) * len(seeds)
    done = 0
    t0 = time.time()
    for topo in topologies:
        for seed in seeds:
            rng = np.random.default_rng(seed)
            g0 = load_graphml(topo)
            g = annotate_field_overlay(g0, rng)
            flows, failures, cache, n_flows = prepare_instance(g, rng)
            n_remote = sum(1 for _n, data in g.nodes(data=True) if data.get("role") == "remote")
            n_slots = int(sum(int(g[u][v]["capacity_slots"]) for u, v in g.edges()))
            for policy in policies:
                outcome = run_policy_on_failures(g, flows, policy, failures, seed, cache=cache)
                rows.append(
                    {
                        "topology": topo,
                        "policy": policy,
                        "seed": seed,
                        "n_nodes": g.number_of_nodes(),
                        "n_edges": g.number_of_edges(),
                        "n_remote": n_remote,
                        "n_slots": n_slots,
                        "n_flows": n_flows,
                        "n_critical": outcome["n_critical"],
                        "n_failures": len(failures),
                        **{k: outcome[k] for k in outcome if k not in ("n_flows", "n_critical")},
                    }
                )
            done += 1
            if done % 10 == 0 or done == total:
                print(f"  [{done}/{total} scenarios] elapsed={time.time()-t0:.1f}s", flush=True)
    return pd.DataFrame(rows)


def summarise(df: pd.DataFrame) -> dict:
    by_policy = {}
    for policy, group in df.groupby("policy"):
        by_policy[policy] = {
            "n_runs": int(len(group)),
            "crit_survival_mean": float(group.crit_survival.mean()),
            "crit_survival_std": float(group.crit_survival.std(ddof=1)),
            "crit_admission_mean": float(group.crit_admission.mean()),
            "hit_survival_mean": float(group.hit_survival.mean()),
            "hit_survival_std": float(group.hit_survival.std(ddof=1)),
            "hit_total": int(group["hit"].sum()),
            "hit_saved_total": int(group.hit_saved.sum()),
            "non_admission_mean": float(group.non_admission.mean()),
            "non_survival_mean": float(group.non_survival.mean()),
            "non_cost_mean": float(group.non_cost.mean()),
            "crit_cost_mean": float(group.crit_cost.mean()),
            "backup_srg_overlap_mean": float(group.mean_backup_srg_overlap.mean()),
            "crit_survival_geo_mean": float(group.crit_survival_geo.mean()),
            "crit_survival_leo_mean": float(group.crit_survival_leo.mean()),
            "crit_survival_ran_mean": float(group.crit_survival_ran.mean()),
            "hit_survival_ran_mean": float(group.hit_survival_ran.mean()),
            "hit_survival_leo_mean": float(group.hit_survival_leo.mean()),
            "hit_survival_geo_mean": float(group.hit_survival_geo.mean()),
        }
        saved = by_policy[policy]["hit_saved_total"]
        total = by_policy[policy]["hit_total"]
        by_policy[policy]["hit_survival_pooled"] = (saved / total) if total else None

    focus = "srcap"
    base = df[df.policy == focus]
    pairwise = {}
    raw_survival = {}
    raw_hit = {}
    for policy in df.policy.unique():
        if policy == focus:
            continue
        other = df[df.policy == policy]
        merged = base.merge(other, on=["topology", "seed"], suffixes=("_srcap", "_other"))
        surv_stat, surv_p = _wilcoxon_greater(
            merged["crit_survival_srcap"].to_numpy() - merged["crit_survival_other"].to_numpy()
        )
        hit_stat, hit_p = _wilcoxon_greater(
            merged["hit_survival_srcap"].to_numpy() - merged["hit_survival_other"].to_numpy()
        )
        raw_survival[policy] = surv_p
        raw_hit[policy] = hit_p
        pairwise[policy] = {
            "n_pairs": int(len(merged)),
            "mean_delta_crit_survival": float(
                (merged["crit_survival_srcap"] - merged["crit_survival_other"]).mean()
            ),
            "wilcoxon_crit_survival_stat": surv_stat,
            "wilcoxon_crit_survival_p_greater": surv_p,
            "mean_delta_hit_survival": float(
                (merged["hit_survival_srcap"] - merged["hit_survival_other"]).mean()
            ),
            "wilcoxon_hit_survival_stat": hit_stat,
            "wilcoxon_hit_survival_p_greater": hit_p,
            "mean_delta_non_admission": float(
                (merged["non_admission_srcap"] - merged["non_admission_other"]).mean()
            ),
            "mean_delta_non_cost": float((merged["non_cost_srcap"] - merged["non_cost_other"]).mean()),
            "mean_delta_crit_admission": float(
                (merged["crit_admission_srcap"] - merged["crit_admission_other"]).mean()
            ),
        }
    holm_survival = holm(raw_survival)
    holm_hit = holm(raw_hit)
    for policy, record in pairwise.items():
        record["holm_crit_survival_p"] = holm_survival.get(policy)
        record["holm_hit_survival_p"] = holm_hit.get(policy)
    return {"by_policy": by_policy, "srcap_vs": pairwise, "topologies": sorted(df.topology.unique())}


def sensitivity(topologies, seeds) -> dict:
    """Offered-load sweep for the three rules the novelty claim turns on."""
    policies = ["fuzzy_ahp", "link_disjoint", "srcap"]
    loads = (0.50, 0.70, 0.90)
    rows = []
    for topo in topologies:
        g0 = load_graphml(topo)
        for seed in seeds:
            rng = np.random.default_rng(seed)
            g = annotate_field_overlay(g0, rng)
            total_slots = sum(int(g[u][v]["capacity_slots"]) for u, v in g.edges())
            for load in loads:
                n_flows = int(round(load * total_slots / 3.0))
                n_flows = int(max(24, min(80, n_flows)))
                flows, failures, cache, _n = prepare_instance(g, np.random.default_rng(seed + 91), n_flows=n_flows)
                for policy in policies:
                    outcome = run_policy_on_failures(g, flows, policy, failures, seed, cache=cache)
                    rows.append(
                        {
                            "topology": topo,
                            "seed": seed,
                            "load": load,
                            "policy": policy,
                            "crit_survival": outcome["crit_survival"],
                            "hit_survival": outcome["hit_survival"],
                            "non_admission": outcome["non_admission"],
                            "non_cost": outcome["non_cost"],
                        }
                    )
    frame = pd.DataFrame(rows)
    summary = {}
    for load, group in frame.groupby("load"):
        summary[str(load)] = {}
        for policy, sub in group.groupby("policy"):
            summary[str(load)][policy] = {
                "crit_survival_mean": float(sub.crit_survival.mean()),
                "hit_survival_mean": float(sub.hit_survival.mean()),
                "non_admission_mean": float(sub.non_admission.mean()),
                "non_cost_mean": float(sub.non_cost.mean()),
            }
    return {"offered_load_sweep": summary, "n_rows": int(len(frame))}


def mechanism_check() -> dict:
    """Controlled shared-radio graph. Not a Topology Zoo result."""
    g = shared_beam_graph()
    flows = [("R", "P3", True, True), ("R", "P3", False, True)]
    cache = {}
    out = {}
    for policy in ("fuzzy_ahp", "link_disjoint", "srcap_no_reserve", "srcap"):
        routes, used = install_routes(g, flows, policy, np.random.default_rng(0), cache=cache)
        failure = evaluate_failure(g, routes, used, "ran-0", policy, np.random.default_rng(1), cache)
        critical = routes[0]
        out[policy] = {
            "primary_srgs": sorted(critical.primary_srgs),
            "backup_srgs": sorted(critical.backup_srgs) if critical.backup else [],
            "backup_reserved": bool(critical.backup_reserved),
            "srg_overlap": int(critical.srg_overlap),
            "hit_saved": int(failure["hit_saved"]),
            "hit": int(failure["hit"]),
            "non_cost": failure["non_cost"],
        }
    return out


def _bar(ax, labels, means, stds, ylabel, title, color):
    x = np.arange(len(labels))
    bars = ax.bar(x, means, yerr=stds, capsize=3, color=color, edgecolor="black", linewidth=0.4)
    hatches = ["//", "\\\\", "xx", "..", "oo", "++", "**", "--", "||", ""]
    for bar, hatch in zip(bars, hatches):
        bar.set_hatch(hatch)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=30, ha="right")
    ax.set_ylabel(ylabel)
    ax.set_title(title)


def make_figures(df: pd.DataFrame) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    order = [p for p in DISPLAY if p in set(df.policy)]
    means = df.groupby("policy")["crit_survival"].mean().reindex(order)
    stds = df.groupby("policy")["crit_survival"].std(ddof=1).reindex(order)
    fig, ax = plt.subplots(figsize=(9.4, 4.4))
    _bar(ax, order, means.values, stds.values, "Critical-flow survival", "Critical survival after a shared-risk failure", "#2c6e91")
    ax.set_ylim(0, 1.05)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_critical_survival.png", dpi=200)
    fig.savefig(FIG_DIR / "fig1_critical_survival.pdf")
    plt.close(fig)

    means = df.groupby("policy")["hit_survival"].mean().reindex(order)
    stds = df.groupby("policy")["hit_survival"].std(ddof=1).reindex(order)
    fig, ax = plt.subplots(figsize=(9.4, 4.4))
    _bar(
        ax,
        order,
        means.values,
        stds.values,
        "Survival given the primary was hit",
        "Protection effectiveness when the primary risk group fails",
        "#3d6b4f",
    )
    ax.set_ylim(0, 1.05)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_hit_survival.png", dpi=200)
    fig.savefig(FIG_DIR / "fig2_hit_survival.pdf")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.4))
    means = df.groupby("policy")["non_admission"].mean().reindex(order)
    stds = df.groupby("policy")["non_admission"].std(ddof=1).reindex(order)
    _bar(axes[0], order, means.values, stds.values, "Non-critical admission", "Best-effort admission on residual slots", "#8a5a2b")
    axes[0].set_ylim(0, 1.05)
    means = df.groupby("policy")["non_cost"].mean().reindex(order)
    stds = df.groupby("policy")["non_cost"].std(ddof=1).reindex(order)
    _bar(axes[1], order, means.values, stds.values, "Mean admitted non-critical cost", "Cost of admitted best-effort paths", "#6b3d4f")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_noncritical_tradeoff.png", dpi=200)
    fig.savefig(FIG_DIR / "fig3_noncritical_tradeoff.pdf")
    plt.close(fig)

    piv = df.pivot_table(index="topology", columns="policy", values="crit_survival", aggfunc="mean")
    piv = piv.reindex(columns=[c for c in order if c in piv.columns])
    fig, ax = plt.subplots(figsize=(10.2, 4.8))
    im = ax.imshow(piv.values, aspect="auto", cmap="viridis", vmin=0.4, vmax=1.0)
    ax.set_xticks(range(piv.shape[1]))
    ax.set_xticklabels(piv.columns, rotation=30, ha="right")
    ax.set_yticks(range(piv.shape[0]))
    ax.set_yticklabels(piv.index)
    ax.set_title("Critical survival by topology and policy")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig4_heatmap_survival.png", dpi=200)
    fig.savefig(FIG_DIR / "fig4_heatmap_survival.pdf")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="Two topologies, three seeds, no sensitivity sweep")
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    available = set(iter_default_topologies())
    topologies = [t for t in PRIMARY_TOPOS if t in available]
    seeds = SEEDS
    if args.quick:
        topologies = topologies[:2]
        seeds = SEEDS[:3]

    print("Topologies:", topologies)
    print("Policies:", POLICIES)
    print("Seeds:", seeds)
    df = run_grid(topologies, POLICIES, seeds)
    if args.quick:
        print(df.groupby("policy")[["crit_survival", "hit_survival", "non_admission", "non_cost"]].mean())
        return

    df.to_csv(RESULTS_DIR / "runs.csv", index=False)
    summary = summarise(df)
    print("Sensitivity sweep...")
    sens = sensitivity(topologies[:3], seeds[:8])
    print("Mechanism check...")
    check = mechanism_check()
    bp = summary["by_policy"]
    vs = summary["srcap_vs"]
    payload = {
        "maturity_level": 5,
        "product": "srcap-shared-risk-class-admission",
        "proposed_policy": "srcap",
        "detection_ms_equalized": 20,
        "offered_load_target": TARGET_UTIL,
        "data_sources": {
            "topologies": "Internet Topology Zoo GraphML (Knight et al., IEEE JSAC 2011)",
            "link_models": "IEEE/IEC Ethernet, 3GPP industrial IoT, GEO propagation, LEO measurement ranges",
            "shared_risk": "Plant Ethernet fails per edge; cellular edges of one pad share a radio group; LEO edges share one shell; GEO edges share one beam",
        },
        "experiment": {
            "topologies": topologies,
            "policies": POLICIES,
            "n_seeds": len(seeds),
            "seeds": seeds,
            "n_runs": int(len(df)),
            "failure_cases_per_run": "geo beam, LEO shell, and one radio-access group, when that class is present",
        },
        "summary": summary,
        "sensitivity": sens,
        "mechanism_check_shared_radio_graph": check,
        "key_findings": {
            "srcap_crit_survival_mean": bp["srcap"]["crit_survival_mean"],
            "fuzzy_ahp_crit_survival_mean": bp["fuzzy_ahp"]["crit_survival_mean"],
            "link_disjoint_crit_survival_mean": bp["link_disjoint"]["crit_survival_mean"],
            "shortest_path_crit_survival_mean": bp["shortest_path"]["crit_survival_mean"],
            "srcap_hit_survival_pooled": bp["srcap"]["hit_survival_pooled"],
            "fuzzy_ahp_hit_survival_pooled": bp["fuzzy_ahp"]["hit_survival_pooled"],
            "link_disjoint_hit_survival_pooled": bp["link_disjoint"]["hit_survival_pooled"],
            "srcap_no_reserve_hit_survival_pooled": bp["srcap_no_reserve"]["hit_survival_pooled"],
            "srcap_no_backup_hit_survival_pooled": bp["srcap_no_backup"]["hit_survival_pooled"],
            "srcap_vs_fuzzy_ahp_survival_p": vs["fuzzy_ahp"]["wilcoxon_crit_survival_p_greater"],
            "srcap_vs_fuzzy_ahp_survival_holm": vs["fuzzy_ahp"]["holm_crit_survival_p"],
            "srcap_vs_link_disjoint_survival_p": vs["link_disjoint"]["wilcoxon_crit_survival_p_greater"],
            "srcap_vs_link_disjoint_survival_holm": vs["link_disjoint"]["holm_crit_survival_p"],
            "srcap_vs_fuzzy_ahp_hit_p": vs["fuzzy_ahp"]["wilcoxon_hit_survival_p_greater"],
            "srcap_vs_link_disjoint_hit_p": vs["link_disjoint"]["wilcoxon_hit_survival_p_greater"],
            "srcap_vs_link_disjoint_hit_holm": vs["link_disjoint"]["holm_hit_survival_p"],
            "srcap_non_admission_mean": bp["srcap"]["non_admission_mean"],
            "fuzzy_ahp_non_admission_mean": bp["fuzzy_ahp"]["non_admission_mean"],
            "srcap_non_cost_mean": bp["srcap"]["non_cost_mean"],
            "fuzzy_ahp_non_cost_mean": bp["fuzzy_ahp"]["non_cost_mean"],
            "link_disjoint_backup_srg_overlap_mean": bp["link_disjoint"]["backup_srg_overlap_mean"],
            "srcap_backup_srg_overlap_mean": bp["srcap"]["backup_srg_overlap_mean"],
            "mean_delta_crit_survival_vs_fuzzy_ahp": vs["fuzzy_ahp"]["mean_delta_crit_survival"],
            "mean_delta_crit_survival_vs_link_disjoint": vs["link_disjoint"]["mean_delta_crit_survival"],
            "mean_delta_hit_survival_vs_link_disjoint": vs["link_disjoint"]["mean_delta_hit_survival"],
            "mean_delta_non_admission_vs_fuzzy_ahp": vs["fuzzy_ahp"]["mean_delta_non_admission"],
        },
    }
    with open(RESULTS_DIR / "results.json", "w", encoding="utf-8") as handle:
        json.dump(_clean(payload), handle, indent=2)
    make_figures(df)
    print(json.dumps(_clean(payload["key_findings"]), indent=2))
    print("Wrote", RESULTS_DIR / "results.json")


if __name__ == "__main__":
    main()
