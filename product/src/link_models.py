"""Heterogeneous link models with cited public parameter ranges.

Oil-field pricing model (documented assumption):
  Managed / low-latency capacity is *operationally costly* (leased industrial
  Ethernet, priority cellular slices). Best-effort / high-latency paths are
  cheaper per bit but worse for control traffic. This matches the paper's
  criticality-aware cost-vs-QoS tradeoff and avoids the degenerate case where
  one technology dominates every criterion.

Sources (see also data/SOURCES.md):
- Industrial Ethernet: IEEE 802.3 / IEC 61784 (low ms latency, very low loss).
- Cellular / 5G-class: 3GPP TR 22.804 / TR 38.913 industrial IoT latency targets.
- GEO satellite: ITU-R / classical GEO propagation (~250–280 ms one-way).
- LEO class: academic LEO/Starlink measurement literature (RTT often ~30–80 ms).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import numpy as np


@dataclass(frozen=True)
class LinkClass:
    name: str
    delay_ms: float
    capacity_mbps: float
    cost: float  # operational cost proxy (higher = more expensive)
    loss: float
    jitter_ms: float
    capacity_slots: int  # how many simultaneous flows the link can carry
    citation: str


# Nominal operating points. Cost is an *opex proxy*, not CAPEX.
LINK_CLASSES: Dict[str, LinkClass] = {
    "ethernet": LinkClass(
        name="ethernet",
        delay_ms=1.0,
        capacity_mbps=1000.0,
        cost=12.0,  # managed plant / leased industrial Ethernet (high opex QoS)
        loss=5e-5,
        jitter_ms=0.2,
        capacity_slots=8,  # plant Ethernet is the rich segment
        citation="IEEE 802.3 / IEC 61784 industrial Ethernet (LAN/plant)",
    ),
    "cellular5g": LinkClass(
        name="cellular5g",
        delay_ms=20.0,
        capacity_mbps=50.0,
        cost=7.0,  # priority / URLLC-ish cellular slice
        loss=5e-3,
        jitter_ms=5.0,
        capacity_slots=3,  # scarce pad access
        citation="3GPP TR 22.804 / TR 38.913 industrial IoT latency targets",
    ),
    "leo": LinkClass(
        name="leo",
        delay_ms=35.0,
        capacity_mbps=40.0,
        cost=3.5,  # LEO best-effort class
        loss=8e-3,
        jitter_ms=10.0,
        capacity_slots=2,
        citation="Published LEO/Starlink RTT measurement ranges (~30–80 ms)",
    ),
    "geo": LinkClass(
        name="geo",
        delay_ms=270.0,
        capacity_mbps=20.0,
        cost=1.5,  # cheapest bulk backhaul, high latency
        loss=2e-2,
        jitter_ms=20.0,
        capacity_slots=2,
        citation="ITU-R GEO satellite one-way propagation ~250–280 ms",
    ),
}


def assign_link_classes(n_edges: int, rng: np.random.Generator) -> list[str]:
    """Sparse managed Ethernet + cellular, with LEO/GEO as common cheap backup.

    Field-like mix: managed wired/cellular are minority capacity; satellite-class
    paths are more common for remote sites (documented modelling choice).
    """
    # ethernet : cellular : leo : geo
    probs = np.array([0.18, 0.22, 0.30, 0.30])
    names = list(LINK_CLASSES.keys())
    return list(rng.choice(names, size=n_edges, p=probs))


def sample_edge_state(link_class: str, rng: np.random.Generator, degraded: bool = False) -> dict:
    """Sample instantaneous edge metrics around the nominal class."""
    lc = LINK_CLASSES[link_class]
    delay = max(0.05, rng.normal(lc.delay_ms, lc.jitter_ms))
    loss = float(np.clip(rng.lognormal(np.log(max(lc.loss, 1e-9)), 0.35), 1e-6, 0.5))
    capacity = max(1.0, rng.normal(lc.capacity_mbps, 0.08 * lc.capacity_mbps))
    cost = lc.cost
    if degraded:
        delay *= float(rng.uniform(1.5, 3.0))
        loss = min(0.5, loss * float(rng.uniform(3.0, 8.0)))
        capacity *= float(rng.uniform(0.2, 0.6))
        cost *= 1.15
    return {
        "class": link_class,
        "delay_ms": float(delay),
        "loss": float(loss),
        "capacity_mbps": float(capacity),
        "capacity_slots": int(lc.capacity_slots),
        "cost": float(cost),
        "reliability": float(1.0 - loss),
    }
