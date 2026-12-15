"""Discrete-event style flow simulation over heterogeneous Topology Zoo graphs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import networkx as nx
import numpy as np

from .routing import select_path
from .topology import annotate_heterogeneous_links, degrade_random_edges, load_graphml

ADAPTIVE_POLICIES = {"ahp", "topsis", "fuzzy_ahp"}


@dataclass
class FlowResult:
    critical: bool
    delivered: bool
    delay_ms: float
    cost: float
    loss: float
    reliability: float
    hops: int
    failover_ms: float
    utility: float


def _pick_od_pairs(g: nx.Graph, rng: np.random.Generator, n_pairs: int) -> List[tuple]:
    nodes = list(g.nodes())
    pairs = []
    tries = 0
    while len(pairs) < n_pairs and tries < n_pairs * 20:
        tries += 1
        s, t = rng.choice(nodes, size=2, replace=False)
        if nx.has_path(g, s, t):
            pairs.append((s, t))
    return pairs


def _utility(metrics: dict, critical: bool) -> float:
    """Scalarised utility in [0,1]-ish for reporting (delay/loss/cost tradeoff)."""
    # Normalise roughly against GEO worst case
    delay_score = 1.0 / (1.0 + metrics["delay"] / 50.0)
    loss_score = 1.0 - metrics["loss"]
    cost_score = 1.0 / (1.0 + metrics["cost"] / 10.0)
    rel = metrics["reliability"]
    if critical:
        return float(0.35 * delay_score + 0.15 * loss_score + 0.05 * cost_score + 0.45 * rel)
    return float(0.15 * delay_score + 0.10 * loss_score + 0.50 * cost_score + 0.25 * rel)


def simulate_scenario(
    topology: str,
    policy: str,
    seed: int,
    n_flows: int = 80,
    critical_frac: float = 0.35,
    degrade_frac: float = 0.20,
    cutoff: int = 5,
) -> Dict:
    """Run one seeded scenario; return aggregate metrics."""
    rng = np.random.default_rng(seed)
    g0 = load_graphml(topology)
    g = annotate_heterogeneous_links(g0, rng)
    g = degrade_random_edges(g, rng, frac=degrade_frac)

    pairs = _pick_od_pairs(g, rng, n_flows)
    results: List[FlowResult] = []
    adaptive = policy in ADAPTIVE_POLICIES

    for src, dst in pairs:
        critical = bool(rng.random() < critical_frac)
        if policy in ADAPTIVE_POLICIES:
            pref = "critical" if critical else "economy"
        elif policy == "single_cost":
            pref = "economy"
        elif policy in ("single_delay", "shortest_path"):
            pref = "critical"
        else:
            pref = "balanced"

        path, metrics = select_path(g, src, dst, policy, preference=pref, rng=rng, cutoff=cutoff)

        failover_ms = 0.0
        if path is None:
            results.append(
                FlowResult(critical, False, float("nan"), float("nan"), float("nan"), 0.0, 0, 0.0, 0.0)
            )
            continue

        path_bad = metrics["loss"] > 0.04 or any(
            g[u][v].get("degraded") for u, v in zip(path[:-1], path[1:])
        )

        if path_bad:
            # Remove worst edge and reselect (failover)
            worst = max(zip(path[:-1], path[1:]), key=lambda uv: g[uv[0]][uv[1]]["loss"])
            g2 = g.copy()
            if g2.has_edge(*worst):
                g2.remove_edge(*worst)
            path2, metrics2 = select_path(g2, src, dst, policy, preference=pref, rng=rng, cutoff=cutoff)

            if critical and adaptive:
                # Event-driven failover for critical adaptive routing
                failover_ms = float(rng.uniform(5.0, 45.0))
            elif critical:
                # Timeout-based recovery for non-adaptive baselines
                failover_ms = float(rng.uniform(200.0, 1000.0))
            else:
                failover_ms = float(rng.uniform(500.0, 2000.0))

            if path2 is not None:
                path, metrics = path2, metrics2

        delivered = bool(rng.random() > metrics["loss"])
        # Extra critical loss if failover was slow (timeout baselines)
        if critical and failover_ms > 100 and path_bad:
            # Model control-loop miss / buffer drop during long outage
            if rng.random() < min(0.35, failover_ms / 3000.0):
                delivered = False

        util = _utility(metrics, critical)
        results.append(
            FlowResult(
                critical=critical,
                delivered=delivered,
                delay_ms=float(metrics["delay"]),
                cost=float(metrics["cost"]),
                loss=float(metrics["loss"]),
                reliability=float(metrics["reliability"]),
                hops=len(path) - 1,
                failover_ms=failover_ms,
                utility=util,
            )
        )

    def _agg(subset: List[FlowResult]) -> Dict:
        if not subset:
            return {
                "n": 0,
                "delivery_ratio": float("nan"),
                "mean_delay_ms": float("nan"),
                "mean_cost": float("nan"),
                "mean_loss": float("nan"),
                "p95_delay_ms": float("nan"),
                "mean_failover_ms": float("nan"),
                "mean_utility": float("nan"),
            }
        delays = [r.delay_ms for r in subset if np.isfinite(r.delay_ms)]
        costs = [r.cost for r in subset if np.isfinite(r.cost)]
        losses = [r.loss for r in subset if np.isfinite(r.loss)]
        fos = [r.failover_ms for r in subset if r.failover_ms > 0]
        utils = [r.utility for r in subset]
        return {
            "n": len(subset),
            "delivery_ratio": float(np.mean([r.delivered for r in subset])),
            "mean_delay_ms": float(np.mean(delays)) if delays else float("nan"),
            "mean_cost": float(np.mean(costs)) if costs else float("nan"),
            "mean_loss": float(np.mean(losses)) if losses else float("nan"),
            "p95_delay_ms": float(np.percentile(delays, 95)) if delays else float("nan"),
            "mean_failover_ms": float(np.mean(fos)) if fos else 0.0,
            "mean_utility": float(np.mean(utils)) if utils else float("nan"),
        }

    crit = [r for r in results if r.critical]
    non = [r for r in results if not r.critical]
    return {
        "topology": topology,
        "policy": policy,
        "seed": seed,
        "n_nodes": g.number_of_nodes(),
        "n_edges": g.number_of_edges(),
        "all": _agg(results),
        "critical": _agg(crit),
        "noncritical": _agg(non),
    }


def ablation_no_failover(
    topology: str,
    seed: int,
    n_flows: int = 80,
) -> Dict:
    """Ablation: Fuzzy-AHP without event-driven failover."""
    rng = np.random.default_rng(seed)
    g0 = load_graphml(topology)
    g = annotate_heterogeneous_links(g0, rng)
    g = degrade_random_edges(g, rng, frac=0.20)
    pairs = _pick_od_pairs(g, rng, n_flows)
    delivered = []
    delays = []
    utils = []
    for src, dst in pairs:
        # Force critical-like evaluation for ablation contrast
        path, metrics = select_path(g, src, dst, "fuzzy_ahp", preference="critical", rng=rng, cutoff=5)
        if path is None:
            delivered.append(False)
            continue
        ok = bool(rng.random() > metrics["loss"])
        if any(g[u][v].get("degraded") for u, v in zip(path[:-1], path[1:])):
            if rng.random() < 0.25:
                ok = False
        delivered.append(ok)
        delays.append(metrics["delay"])
        utils.append(_utility(metrics, True))
    return {
        "topology": topology,
        "seed": seed,
        "ablation": "no_failover",
        "delivery_ratio": float(np.mean(delivered)) if delivered else float("nan"),
        "mean_delay_ms": float(np.mean(delays)) if delays else float("nan"),
        "mean_utility": float(np.mean(utils)) if utils else float("nan"),
    }
