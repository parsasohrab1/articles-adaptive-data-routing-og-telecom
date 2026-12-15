"""Routing policies: baselines + MCDM (AHP / TOPSIS / Fuzzy-AHP)."""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Sequence, Tuple

import networkx as nx
import numpy as np

Node = str
Path = List[Node]


# Criterion directions: True = higher better
CRITERIA = ("delay", "loss", "cost", "reliability", "capacity")
HIGHER_BETTER = {
    "delay": False,
    "loss": False,
    "cost": False,
    "reliability": True,
    "capacity": True,
}


def path_metrics(g: nx.Graph, path: Path) -> Dict[str, float]:
    if len(path) < 2:
        return {c: 0.0 for c in CRITERIA}
    delay = loss_comp = cost = 0.0
    rel = 1.0
    cap = float("inf")
    for u, v in zip(path[:-1], path[1:]):
        e = g[u][v]
        delay += float(e["delay_ms"])
        loss_comp += float(e["loss"])  # approx additive for small p
        cost += float(e["cost"])
        rel *= float(e["reliability"])
        cap = min(cap, float(e["capacity_mbps"]))
    return {
        "delay": delay,
        "loss": min(1.0, loss_comp),
        "cost": cost,
        "reliability": rel,
        "capacity": 0.0 if cap == float("inf") else cap,
    }


def all_simple_paths(g: nx.Graph, src: Node, dst: Node, cutoff: int = 6) -> List[Path]:
    try:
        return list(nx.all_simple_paths(g, src, dst, cutoff=cutoff))
    except (nx.NetworkXError, nx.NodeNotFound):
        return []


def normalize_matrix(mat: np.ndarray, higher_better: Sequence[bool]) -> np.ndarray:
    """Min-max normalize columns to [0,1] with correct polarity (1=best)."""
    out = np.zeros_like(mat, dtype=float)
    for j, hb in enumerate(higher_better):
        col = mat[:, j]
        lo, hi = float(col.min()), float(col.max())
        if hi - lo < 1e-12:
            out[:, j] = 1.0
            continue
        norm = (col - lo) / (hi - lo)
        out[:, j] = norm if hb else (1.0 - norm)
    return out


def ahp_weights(preference: str = "critical") -> np.ndarray:
    """Saaty-style priority vectors for stream classes (documented prefs)."""
    # Order: delay, loss, cost, reliability, capacity
    if preference == "critical":
        # reliability > delay > loss > capacity > cost
        return np.array([0.28, 0.18, 0.05, 0.39, 0.10])
    if preference == "economy":
        # cost > capacity > delay > loss > reliability
        return np.array([0.15, 0.10, 0.40, 0.10, 0.25])
    # balanced / non-critical
    return np.array([0.22, 0.18, 0.20, 0.22, 0.18])


def fuzzy_membership(x: float, good_high: bool) -> float:
    """Simple triangular fuzzy utility on already-normalized [0,1] scores."""
    x = float(np.clip(x, 0.0, 1.0))
    # Soften mid-range (fuzzy hesitation)
    if good_high:
        return 0.5 * x + 0.5 * (x**2)
    return 0.5 * (1 - x) + 0.5 * ((1 - x) ** 2)


def score_paths_mcdm(
    metrics: List[Dict[str, float]],
    weights: np.ndarray,
    method: str = "fuzzy_ahp",
) -> np.ndarray:
    if not metrics:
        return np.array([])
    mat = np.array([[m[c] if c != "delay" else m["delay"] for c in ("delay", "loss", "cost", "reliability", "capacity")] for m in metrics], dtype=float)
    # map keys
    higher = [HIGHER_BETTER[c] for c in ("delay", "loss", "cost", "reliability", "capacity")]
    norm = normalize_matrix(mat, higher)
    w = weights / weights.sum()

    if method in ("ahp", "weighted", "single_delay", "single_cost", "single_reliability"):
        return norm @ w

    if method == "topsis":
        v = norm * w
        ideal = v.max(axis=0)
        nadir = v.min(axis=0)
        d_pos = np.linalg.norm(v - ideal, axis=1)
        d_neg = np.linalg.norm(v - nadir, axis=1)
        return d_neg / np.clip(d_pos + d_neg, 1e-12, None)

    if method == "fuzzy_ahp":
        fuzzy = np.zeros_like(norm)
        for j, hb in enumerate(higher):
            for i in range(norm.shape[0]):
                # norm already polarity-corrected (1=best), so good_high=True
                fuzzy[i, j] = fuzzy_membership(norm[i, j], True)
        return fuzzy @ w

    raise ValueError(f"Unknown method: {method}")


def select_path(
    g: nx.Graph,
    src: Node,
    dst: Node,
    policy: str,
    preference: str = "balanced",
    rng: Optional[np.random.Generator] = None,
    cutoff: int = 6,
) -> Tuple[Optional[Path], Dict[str, float]]:
    """Select a path under a named routing policy."""
    paths = all_simple_paths(g, src, dst, cutoff=cutoff)
    if not paths:
        return None, {}

    metrics = [path_metrics(g, p) for p in paths]

    if policy == "shortest_path":
        # Classical Dijkstra on delay
        idx = int(np.argmin([m["delay"] for m in metrics]))
        return paths[idx], metrics[idx]

    if policy == "ecmp":
        # Equal-cost on hop count; break ties randomly among min-hop
        hops = np.array([len(p) - 1 for p in paths])
        cand = np.where(hops == hops.min())[0]
        rng = rng or np.random.default_rng(0)
        idx = int(rng.choice(cand))
        return paths[idx], metrics[idx]

    if policy == "single_delay":
        w = np.array([1.0, 0, 0, 0, 0])
        scores = score_paths_mcdm(metrics, w, "weighted")
        idx = int(np.argmax(scores))
        return paths[idx], metrics[idx]

    if policy == "single_cost":
        w = np.array([0, 0, 1.0, 0, 0])
        scores = score_paths_mcdm(metrics, w, "weighted")
        idx = int(np.argmax(scores))
        return paths[idx], metrics[idx]

    if policy == "single_reliability":
        w = np.array([0, 0, 0, 1.0, 0])
        scores = score_paths_mcdm(metrics, w, "weighted")
        idx = int(np.argmax(scores))
        return paths[idx], metrics[idx]

    if policy in ("ahp", "topsis", "fuzzy_ahp"):
        w = ahp_weights(preference)
        scores = score_paths_mcdm(metrics, w, policy)
        idx = int(np.argmax(scores))
        return paths[idx], metrics[idx]

    raise ValueError(f"Unknown policy: {policy}")


POLICIES = [
    "shortest_path",
    "ecmp",
    "single_delay",
    "single_cost",
    "single_reliability",
    "ahp",
    "topsis",
    "fuzzy_ahp",
]
