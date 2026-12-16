"""Shared-risk class admission and protection (SR-CAP).

MADM baselines (AHP, TOPSIS, Fuzzy-AHP) score a single path from per-edge
attributes. Link-disjoint Fuzzy-AHP adds a classical edge-disjoint backup and
reserves it, but the backup may stay inside the same technology risk group.
SR-CAP keeps that reservation and chooses the backup that minimises shared-risk
overlap. Working critical paths are placed before any backup is reserved, so
protection cannot block another critical admission. Every policy that recovers
pays the same detection time. Non-critical flows, under every policy, then take
the minimum-cost path on residual slots.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import networkx as nx
import numpy as np

from .routing import ahp_weights, all_simple_paths, path_metrics, score_paths_mcdm

DETECT_MS = 20.0
HOP_CUTOFF = 5
CRITICAL_FRAC = 0.40
REMOTE_FLOW_FRAC = 0.70
TARGET_UTIL = 0.70
ASSUMED_HOPS = 3.0
MIN_FLOWS = 24
MAX_FLOWS = 80

# Policies whose critical primary uses a named MADM score.
POLICY_METHOD = {
    "ahp": "ahp",
    "topsis": "topsis",
    "fuzzy_ahp": "fuzzy_ahp",
    "link_disjoint": "fuzzy_ahp",
    "srcap": "fuzzy_ahp",
    "srcap_no_reserve": "fuzzy_ahp",
    "srcap_no_backup": "fuzzy_ahp",
}

# Reactive recovery uses the same score family as the primary rule.
REACTIVE_POLICY = {
    "link_disjoint": "fuzzy_ahp",
    "srcap": "fuzzy_ahp",
    "srcap_no_reserve": "fuzzy_ahp",
    "srcap_no_backup": "fuzzy_ahp",
}

POLICIES = [
    "shortest_path",
    "ecmp",
    "single_delay",
    "single_cost",
    "single_reliability",
    "ahp",
    "topsis",
    "fuzzy_ahp",
    "link_disjoint",
    "srcap_no_backup",
    "srcap_no_reserve",
    "srcap",
]

SCORE_METHODS = ("ahp", "topsis", "fuzzy_ahp")
SCORE_PREFS = ("critical", "economy")


def edge_key(u, v):
    return frozenset((u, v))


def path_edge_keys(path: Sequence) -> List:
    return [edge_key(u, v) for u, v in zip(path[:-1], path[1:])]


def path_srgs(g: nx.Graph, path: Sequence) -> set:
    out = set()
    for u, v in zip(path[:-1], path[1:]):
        out.add(g[u][v]["srg"])
    return out


@dataclass
class Usage:
    """Working slots and dedicated protection slots are separate pools."""

    working: Dict
    protect: Dict


def empty_usage(g: nx.Graph) -> Usage:
    working = {edge_key(u, v): 0 for u, v in g.edges()}
    return Usage(working=working, protect={k: 0 for k in working})


def copy_usage(usage: Usage) -> Usage:
    return Usage(working=dict(usage.working), protect=dict(usage.protect))


def can_place(g: nx.Graph, path: Sequence, usage: Usage, demand: int = 1, backup: bool = False) -> bool:
    for u, v in zip(path[:-1], path[1:]):
        key = edge_key(u, v)
        working_cap = int(g[u][v]["capacity_slots"])
        protect_cap = int(g[u][v].get("protect_slots", 0))
        if usage.working[key] + demand <= working_cap:
            continue
        if backup and usage.protect[key] + demand <= protect_cap:
            continue
        return False
    return True


def occupy(g: nx.Graph, path: Sequence, usage: Usage, demand: int = 1, backup: bool = False) -> None:
    for u, v in zip(path[:-1], path[1:]):
        key = edge_key(u, v)
        protect_cap = int(g[u][v].get("protect_slots", 0))
        if backup and usage.protect[key] + demand <= protect_cap:
            usage.protect[key] += demand
        else:
            usage.working[key] += demand


def release_surviving(g: nx.Graph, path: Sequence, usage: Usage, failed_srg: str) -> None:
    """Free working slots on the still-up portion of a path that is leaving service."""
    for u, v in zip(path[:-1], path[1:]):
        if g[u][v]["srg"] != failed_srg:
            usage.working[edge_key(u, v)] -= 1


@dataclass
class FlowRoute:
    src: object
    dst: object
    critical: bool
    primary: Optional[list] = None
    backup: Optional[list] = None
    backup_reserved: bool = False
    primary_srgs: set = field(default_factory=set)
    backup_srgs: set = field(default_factory=set)
    cost: float = float("nan")
    delay_ms: float = float("nan")
    admitted: bool = False
    srg_overlap: int = 0


def flow_budget(g: nx.Graph, target_util: float = TARGET_UTIL) -> int:
    """Size the offered load from slot capacity, not from a result."""
    total = sum(int(g[u][v]["capacity_slots"]) for u, v in g.edges())
    n = int(round(target_util * total / ASSUMED_HOPS))
    return int(max(MIN_FLOWS, min(MAX_FLOWS, n)))


def pick_flows(
    g: nx.Graph,
    rng: np.random.Generator,
    n_flows: int,
    critical_frac: float = CRITICAL_FRAC,
    remote_flow_frac: float = REMOTE_FLOW_FRAC,
) -> List[Tuple]:
    """Draw OD pairs. Most flows touch a remote pad, matching field traffic."""
    nodes = list(g.nodes())
    remote = [n for n in nodes if g.nodes[n].get("role") == "remote"]
    plant = [n for n in nodes if g.nodes[n].get("role") != "remote"]
    flows: List[Tuple] = []
    tries = 0
    n_remote_target = int(round(remote_flow_frac * n_flows))
    while len(flows) < n_flows and tries < n_flows * 40:
        tries += 1
        want_remote = len([f for f in flows if f[3]]) < n_remote_target
        if want_remote and remote and plant:
            src = remote[int(rng.integers(0, len(remote)))]
            if rng.random() < 0.75 and plant:
                dst = plant[int(rng.integers(0, len(plant)))]
            else:
                dst = nodes[int(rng.integers(0, len(nodes)))]
            if src == dst:
                continue
        else:
            if len(nodes) < 2:
                break
            src, dst = rng.choice(nodes, size=2, replace=False)
        if not nx.has_path(g, src, dst):
            continue
        critical = bool(rng.random() < critical_frac)
        touches_remote = g.nodes[src].get("role") == "remote" or g.nodes[dst].get("role") == "remote"
        flows.append((src, dst, critical, touches_remote))
    # Critical flows are configured before best-effort admission. Order inside
    # each class stays the draw order.
    indexed = list(enumerate(flows))
    indexed.sort(key=lambda item: (not item[1][2], item[0]))
    return [item[1] for item in indexed]


def _path_table(g: nx.Graph, src, dst, cutoff: int = HOP_CUTOFF) -> List[dict]:
    paths = all_simple_paths(g, src, dst, cutoff=cutoff)
    if not paths:
        return []
    metrics = [path_metrics(g, p) for p in paths]
    scores: Dict[Tuple[str, str], np.ndarray] = {}
    for method in SCORE_METHODS:
        for pref in SCORE_PREFS:
            weights = ahp_weights(pref)
            scores[(method, pref)] = score_paths_mcdm(metrics, weights, method)
    table = []
    for i, path in enumerate(paths):
        table.append(
            {
                "path": path,
                "metrics": metrics[i],
                "scores": {key: float(arr[i]) for key, arr in scores.items()},
            }
        )
    return table


def _select_primary(cands: List[dict], policy: str, critical: bool, rng: np.random.Generator) -> dict:
    if policy in ("shortest_path", "single_delay"):
        return min(cands, key=lambda p: (p["metrics"]["delay"], len(p["path"])))
    if policy == "ecmp":
        best = min(len(p["path"]) - 1 for p in cands)
        pool = [p for p in cands if len(p["path"]) - 1 == best]
        return pool[int(rng.integers(0, len(pool)))]
    if policy == "single_cost":
        return min(cands, key=lambda p: (p["metrics"]["cost"], p["metrics"]["delay"]))
    if policy == "single_reliability":
        return max(cands, key=lambda p: (p["metrics"]["reliability"], -p["metrics"]["delay"]))
    method = POLICY_METHOD[policy]
    pref = "critical" if critical else "economy"
    return max(cands, key=lambda p: p["scores"][(method, pref)])


def _select_backup(
    primary: list,
    table: List[dict],
    g: nx.Graph,
    usage: Usage,
    policy: str,
) -> Optional[dict]:
    if policy not in ("link_disjoint", "srcap", "srcap_no_reserve"):
        return None
    primary_edges = set(path_edge_keys(primary))
    primary_risk = path_srgs(g, primary)
    feasible = []
    for row in table:
        if set(path_edge_keys(row["path"])) & primary_edges:
            continue
        if not can_place(g, row["path"], usage, 1, backup=True):
            continue
        overlap = len(path_srgs(g, row["path"]) & primary_risk)
        feasible.append((overlap, row))
    if not feasible:
        return None
    score_key = ("fuzzy_ahp", "critical")
    if policy == "link_disjoint":
        return max(feasible, key=lambda item: item[1]["scores"][score_key])[1]
    # SR-CAP: shared-risk overlap first, attribute score only as a tie break.
    return min(feasible, key=lambda item: (item[0], -item[1]["scores"][score_key]))[1]


def _admit_primary(
    g: nx.Graph,
    src,
    dst,
    critical: bool,
    policy: str,
    rng: np.random.Generator,
    usage: Usage,
    cache: Dict,
    cutoff: int,
) -> FlowRoute:
    key = (src, dst, cutoff)
    if key not in cache:
        cache[key] = _path_table(g, src, dst, cutoff=cutoff)
    table = cache[key]
    feasible = [row for row in table if can_place(g, row["path"], usage, 1, backup=False)]
    route = FlowRoute(src=src, dst=dst, critical=critical)
    if not feasible:
        return route
    # Best-effort admission is minimum cost on residual slots. Policies differ
    # in how they place and protect critical flows, not in the best-effort rule.
    placement_policy = policy if critical else "single_cost"
    chosen = _select_primary(feasible, placement_policy, critical, rng)
    route.primary = list(chosen["path"])
    route.primary_srgs = path_srgs(g, route.primary)
    route.cost = float(chosen["metrics"]["cost"])
    route.delay_ms = float(chosen["metrics"]["delay"])
    route.admitted = True
    occupy(g, route.primary, usage, 1, backup=False)
    return route


def _attach_backup(g, route: FlowRoute, policy: str, usage: Usage, cache: Dict, cutoff: int) -> None:
    if not route.admitted:
        return
    table = cache[(route.src, route.dst, cutoff)]
    backup = _select_backup(route.primary, table, g, usage, policy)
    if backup is None:
        return
    route.backup = list(backup["path"])
    route.backup_srgs = path_srgs(g, route.backup)
    route.srg_overlap = len(route.primary_srgs & route.backup_srgs)
    if policy != "srcap_no_reserve":
        occupy(g, route.backup, usage, 1, backup=True)
        route.backup_reserved = True


def install_routes(
    g: nx.Graph,
    flows: Sequence[Tuple],
    policy: str,
    rng: np.random.Generator,
    cache: Optional[Dict] = None,
    cutoff: int = HOP_CUTOFF,
) -> Tuple[List[FlowRoute], Usage]:
    """Place every critical primary, then backups, then best-effort traffic.

    Backup reservation must not block another critical primary. A backup may
    use a dedicated protection slot that working admission cannot take.
    """
    cache = cache if cache is not None else {}
    usage = empty_usage(g)
    critical_routes: List[FlowRoute] = []
    best_effort: List[FlowRoute] = []
    for src, dst, critical, *_rest in flows:
        if not critical:
            continue
        critical_routes.append(
            _admit_primary(g, src, dst, True, policy, rng, usage, cache, cutoff)
        )
    for route in critical_routes:
        _attach_backup(g, route, policy, usage, cache, cutoff)
    for src, dst, critical, *_rest in flows:
        if critical:
            continue
        best_effort.append(
            _admit_primary(g, src, dst, False, policy, rng, usage, cache, cutoff)
        )
    return critical_routes + best_effort, usage


def _reactive_path(
    table: List[dict],
    g: nx.Graph,
    usage: Usage,
    failed_srg: str,
    policy: str,
    rng: np.random.Generator,
) -> Optional[list]:
    reactive_policy = REACTIVE_POLICY.get(policy, policy)
    cands = []
    for row in table:
        if failed_srg in path_srgs(g, row["path"]):
            continue
        if can_place(g, row["path"], usage, 1, backup=False):
            cands.append(row)
    if not cands:
        return None
    return list(_select_primary(cands, reactive_policy, True, rng)["path"])


def evaluate_failure(
    g: nx.Graph,
    routes: List[FlowRoute],
    usage: Usage,
    failed_srg: str,
    policy: str,
    rng: np.random.Generator,
    cache: Dict,
    cutoff: int = HOP_CUTOFF,
) -> dict:
    """Apply one shared-risk failure. Detection time is the same for every recovery."""
    state = copy_usage(usage)
    need = []
    for route in routes:
        if not route.admitted:
            continue
        if failed_srg in route.primary_srgs:
            release_surviving(g, route.primary, state, failed_srg)
            need.append(route)

    recovered_critical = set()
    # Reserved backups already hold their slots, including dedicated protection slots.
    for route in need:
        if not route.critical:
            continue
        if route.backup_reserved and route.backup and failed_srg not in route.backup_srgs:
            recovered_critical.add(id(route))

    for route in need:
        if not route.critical or id(route) in recovered_critical:
            continue
        if (
            route.backup
            and not route.backup_reserved
            and failed_srg not in route.backup_srgs
            and can_place(g, route.backup, state, 1, backup=False)
        ):
            occupy(g, route.backup, state, 1, backup=False)
            recovered_critical.add(id(route))
            continue
        key = (route.src, route.dst, cutoff)
        table = cache.get(key) or []
        alt = _reactive_path(table, g, state, failed_srg, policy, rng)
        if alt is not None:
            occupy(g, alt, state, 1, backup=False)
            recovered_critical.add(id(route))

    n_crit = sum(1 for r in routes if r.critical)
    n_non = sum(1 for r in routes if not r.critical)
    crit_delivered = 0
    hit = 0
    hit_saved = 0
    admitted_crit = 0
    for route in routes:
        if not route.critical:
            continue
        if route.admitted:
            admitted_crit += 1
        hit_primary = bool(route.admitted and failed_srg in route.primary_srgs)
        if not route.admitted:
            delivered = False
        elif not hit_primary:
            delivered = True
        else:
            delivered = id(route) in recovered_critical
        if delivered:
            crit_delivered += 1
        if hit_primary:
            hit += 1
            if delivered:
                hit_saved += 1

    non_delivered = 0
    non_admitted = 0
    non_costs = []
    for route in routes:
        if route.critical:
            continue
        if route.admitted:
            non_admitted += 1
            non_costs.append(route.cost)
            if failed_srg not in route.primary_srgs:
                non_delivered += 1
    overlap_vals = [r.srg_overlap for r in routes if r.critical and r.backup]
    return {
        "failed_srg": failed_srg,
        "n_critical": n_crit,
        "n_noncritical": n_non,
        "crit_delivered": crit_delivered,
        "crit_survival": (crit_delivered / n_crit) if n_crit else float("nan"),
        "crit_admitted": admitted_crit,
        "crit_admission": (admitted_crit / n_crit) if n_crit else float("nan"),
        "hit": hit,
        "hit_saved": hit_saved,
        "hit_survival": (hit_saved / hit) if hit else float("nan"),
        "non_admission": (non_admitted / n_non) if n_non else float("nan"),
        "non_survival": (non_delivered / n_non) if n_non else float("nan"),
        "non_cost": float(np.mean(non_costs)) if non_costs else float("nan"),
        "mean_backup_srg_overlap": float(np.mean(overlap_vals)) if overlap_vals else float("nan"),
        "n_backups": len(overlap_vals),
    }


def draw_failures(g: nx.Graph, rng: np.random.Generator) -> List[Tuple[str, str]]:
    """One failure from each technology risk that the overlay actually used."""
    present = {g[u][v]["srg"] for u, v in g.edges()}
    cases = []
    if "geo-beam" in present:
        cases.append(("geo", "geo-beam"))
    if "leo-shell" in present:
        cases.append(("leo", "leo-shell"))
    rans = sorted(s for s in present if str(s).startswith("ran-"))
    if rans:
        cases.append(("ran", str(rans[int(rng.integers(0, len(rans)))])))
    return cases


def run_policy_on_failures(
    g: nx.Graph,
    flows: Sequence[Tuple],
    policy: str,
    failures: Sequence[Tuple[str, str]],
    seed: int,
    cache: Optional[Dict] = None,
) -> dict:
    rng = np.random.default_rng(seed)
    routes, used = install_routes(g, flows, policy, rng, cache=cache)
    # A second stream so failure recovery does not depend on how many random
    # tie-breaks admission consumed.
    fail_rng = np.random.default_rng(seed + 10007)
    per_case = []
    for name, srg in failures:
        per_case.append(
            (
                name,
                evaluate_failure(g, routes, used, srg, policy, fail_rng, cache or {}),
            )
        )
    return _aggregate(routes, per_case)


def _nanmean(vals: List[float]) -> float:
    arr = np.array(vals, dtype=float)
    if arr.size == 0 or np.all(~np.isfinite(arr)):
        return float("nan")
    return float(np.nanmean(arr))


def _aggregate(routes: List[FlowRoute], per_case: List[Tuple[str, dict]]) -> dict:
    hit = sum(c["hit"] for _, c in per_case)
    hit_saved = sum(c["hit_saved"] for _, c in per_case)
    by_name = {name: c for name, c in per_case}
    admitted_crit_cost = [r.cost for r in routes if r.critical and r.admitted and np.isfinite(r.cost)]
    return {
        "crit_survival": _nanmean([c["crit_survival"] for _, c in per_case]),
        "crit_admission": _nanmean([c["crit_admission"] for _, c in per_case]),
        "hit": hit,
        "hit_saved": hit_saved,
        "hit_survival": (hit_saved / hit) if hit else float("nan"),
        "non_admission": _nanmean([c["non_admission"] for _, c in per_case]),
        "non_survival": _nanmean([c["non_survival"] for _, c in per_case]),
        "non_cost": _nanmean([c["non_cost"] for _, c in per_case]),
        "crit_cost": float(np.mean(admitted_crit_cost)) if admitted_crit_cost else float("nan"),
        "mean_backup_srg_overlap": _nanmean([c["mean_backup_srg_overlap"] for _, c in per_case]),
        "crit_survival_geo": by_name.get("geo", {}).get("crit_survival", float("nan")),
        "crit_survival_leo": by_name.get("leo", {}).get("crit_survival", float("nan")),
        "crit_survival_ran": by_name.get("ran", {}).get("crit_survival", float("nan")),
        "hit_survival_geo": by_name.get("geo", {}).get("hit_survival", float("nan")),
        "hit_survival_leo": by_name.get("leo", {}).get("hit_survival", float("nan")),
        "hit_survival_ran": by_name.get("ran", {}).get("hit_survival", float("nan")),
        "n_flows": len(routes),
        "n_critical": sum(1 for r in routes if r.critical),
    }


def shared_beam_graph() -> nx.Graph:
    """One pad, two cellular hops in one radio group, and a single LEO slot.

    Used by the mechanism test. It is not a Topology Zoo result.
    """

    def _edge(u, v, cls, srg, slots, delay, cost, loss):
        g.add_edge(
            u,
            v,
            **{
                "class": cls,
                "srg": srg,
                "capacity_slots": slots,
                "delay_ms": delay,
                "loss": loss,
                "cost": cost,
                "reliability": 1.0 - loss,
                "capacity_mbps": 100.0,
            },
        )

    g = nx.Graph()
    for name, role in (("P1", "plant"), ("P2", "plant"), ("P3", "plant"), ("R", "remote")):
        g.add_node(name, role=role)
    _edge("P1", "P2", "ethernet", "eth-1", 8, 1.0, 12.0, 1e-4)
    _edge("P2", "P3", "ethernet", "eth-2", 8, 1.0, 12.0, 1e-4)
    _edge("P1", "P3", "ethernet", "eth-3", 8, 1.0, 12.0, 1e-4)
    _edge("R", "P1", "cellular5g", "ran-0", 2, 20.0, 7.0, 0.005)
    _edge("R", "P2", "cellular5g", "ran-0", 2, 22.0, 7.0, 0.005)
    _edge("R", "P3", "leo", "leo-shell", 1, 40.0, 3.5, 0.008)
    return g


def prepare_instance(
    g: nx.Graph,
    rng: np.random.Generator,
    n_flows: Optional[int] = None,
    critical_frac: float = CRITICAL_FRAC,
) -> Tuple[List[Tuple], List[Tuple[str, str]], Dict, int]:
    n = flow_budget(g) if n_flows is None else int(n_flows)
    flows = pick_flows(g, rng, n, critical_frac=critical_frac)
    failures = draw_failures(g, rng)
    return flows, failures, {}, n
