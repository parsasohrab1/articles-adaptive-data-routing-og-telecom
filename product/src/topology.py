"""Load Internet Topology Zoo GraphML topologies (Knight et al., 2011)."""

from __future__ import annotations

import zlib
from pathlib import Path
from typing import Iterable

import networkx as nx
import numpy as np

from .link_models import assign_link_classes, sample_edge_state

TOPOLOGY_DIR = Path(__file__).resolve().parents[1] / "data" / "topology"

# Curated subset spanning size/geography for robustness checks.
DEFAULT_TOPOLOGIES = [
    "Abilene",
    "Geant2012",
    "AttMpls",
    "Cesnet200511",
    "Dfn",
    "Internode",
    "Uninett2011",
    "Iris",
    "Bellcanada",
    "Colt",
]


def load_graphml(name: str) -> nx.Graph:
    path = TOPOLOGY_DIR / f"{name}.graphml"
    if not path.exists():
        raise FileNotFoundError(f"Missing Topology Zoo file: {path}")
    g = nx.read_graphml(path)
    # Multigraph → simple undirected for path algorithms
    if isinstance(g, (nx.MultiGraph, nx.MultiDiGraph)):
        g = nx.Graph(g)
    elif g.is_directed():
        g = g.to_undirected()
    # Keep largest connected component
    if not nx.is_connected(g):
        g = g.subgraph(max(nx.connected_components(g), key=len)).copy()
    return g


def annotate_heterogeneous_links(g: nx.Graph, rng: np.random.Generator) -> nx.Graph:
    """Overlay heterogeneous access/tech classes onto Zoo edges."""
    h = g.copy()
    edges = list(h.edges())
    classes = assign_link_classes(len(edges), rng)
    for (u, v), cls in zip(edges, classes):
        state = sample_edge_state(cls, rng, degraded=False)
        h[u][v].update(state)
    return h


def degrade_random_edges(g: nx.Graph, rng: np.random.Generator, frac: float = 0.15) -> nx.Graph:
    """Simulate weather/outage-style degradation on a fraction of edges."""
    h = g.copy()
    edges = list(h.edges())
    k = max(1, int(round(frac * len(edges))))
    chosen = rng.choice(len(edges), size=min(k, len(edges)), replace=False)
    for idx in chosen:
        u, v = edges[int(idx)]
        cls = h[u][v].get("class", "ethernet")
        h[u][v].update(sample_edge_state(cls, rng, degraded=True))
        h[u][v]["degraded"] = True
    return h


def _label_edge(
    h: nx.Graph,
    u,
    v,
    cls: str,
    srg: str,
    rng: np.random.Generator,
    protect_slots: int = 0,
) -> None:
    state = sample_edge_state(cls, rng, degraded=False)
    state["srg"] = srg
    # Dedicated protection slots are unusable by working or best-effort admission.
    state["protect_slots"] = int(protect_slots)
    h[u][v].update(state)


def annotate_field_overlay(g: nx.Graph, rng: np.random.Generator, remote_frac: float = 0.45) -> nx.Graph:
    """Label a Zoo graph as a dual-homed field network.

    Low-degree nodes are remote pads. Plant-plant edges are industrial Ethernet
    and fail independently. A pad with two or more edges keeps all but one on
    cellular access that shares that pad's radio group; the remaining edge is
    the satellite homing (LEO or GEO). One GEO beam and one LEO shell are
    shared across pads. A minimum-delay link-disjoint backup can therefore
    stay on the same radio group, while an SRG-disjoint backup has to use the
    satellite homing.
    """
    h = g.copy()
    nodes = list(h.nodes())
    if len(nodes) < 2 or h.number_of_edges() == 0:
        return h
    degrees = dict(h.degree())
    weights = np.array([1.0 / (degrees[n] + 0.5) for n in nodes], dtype=float)
    weights = weights / weights.sum()
    n_remote = int(round(remote_frac * len(nodes)))
    n_remote = max(2, min(n_remote, len(nodes) - 1))
    chosen = rng.choice(len(nodes), size=n_remote, replace=False, p=weights)
    remote = {nodes[int(i)] for i in np.atleast_1d(chosen)}
    for n in nodes:
        h.nodes[n]["role"] = "remote" if n in remote else "plant"

    eth_i = 0
    owned: dict = {}
    for u, v in h.edges():
        if u not in remote and v not in remote:
            _label_edge(h, u, v, "ethernet", f"eth-{eth_i}", rng)
            eth_i += 1
            continue
        owners = [n for n in (u, v) if n in remote]
        owner = min(owners, key=lambda n: str(n))
        owned.setdefault(owner, []).append((u, v))

    for owner, incident in owned.items():
        incident = sorted(incident, key=lambda e: (str(e[0]), str(e[1])))
        bucket = zlib.adler32(str(owner).encode("utf-8")) % 2
        ran = f"ran-{bucket}"
        if len(incident) == 1:
            u, v = incident[0]
            _label_edge(h, u, v, "cellular5g", ran, rng)
            continue
        for u, v in incident[:-1]:
            _label_edge(h, u, v, "cellular5g", ran, rng)
        u, v = incident[-1]
        # One dedicated protection circuit on the pad's satellite homing.
        if bucket == 0:
            _label_edge(h, u, v, "leo", "leo-shell", rng, protect_slots=1)
        else:
            _label_edge(h, u, v, "geo", "geo-beam", rng, protect_slots=1)
    return h


def list_available() -> list[str]:
    return sorted(p.stem for p in TOPOLOGY_DIR.glob("*.graphml"))


def iter_default_topologies() -> Iterable[str]:
    available = set(list_available())
    for name in DEFAULT_TOPOLOGIES:
        if name in available:
            yield name
