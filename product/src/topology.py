"""Load Internet Topology Zoo GraphML topologies (Knight et al., 2011)."""

from __future__ import annotations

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


def list_available() -> list[str]:
    return sorted(p.stem for p in TOPOLOGY_DIR.glob("*.graphml"))


def iter_default_topologies() -> Iterable[str]:
    available = set(list_available())
    for name in DEFAULT_TOPOLOGIES:
        if name in available:
            yield name
