# Data sources (no fabricated primary measurements)

## Network topologies (structural)

**Internet Topology Zoo** — real operator network maps transcribed to GraphML.

- Source: https://github.com/mroughan/InternetTopologyZoo (and https://topology-zoo.org/)
- Citation: Knight, S., Nguyen, H. X., Falkner, N., Bowden, R., & Roughan, M. (2011). The Internet Topology Zoo. *IEEE Journal on Selected Areas in Communications*, 29(9), 1765–1775. https://doi.org/10.1109/JSAC.2011.111002
- Files used (verbatim GraphML under `data/topology/`): Abilene, Geant2012, Colt, Internode, Uninett2011, AttMpls, Bellcanada, Cesnet200511, Dfn, Iris
- Role: backbone/PoP connectivity for multi-path routing experiments. Field-site overlays map heterogeneous access technologies onto Zoo edges (see link model).

## Heterogeneous link performance parameters (literature / standards)

Parameters used to label edges as industrial Ethernet, cellular/5G-class, or satellite-class paths. Values are taken from public standards and peer-reviewed measurement ranges (not invented field logs):

| Technology | One-way delay | Loss | Capacity order | Opex cost proxy | Citations |
|---|---|---|---|---|---|
| Industrial Ethernet (wired) | ~0.1–5 ms (LAN/plant) | ~1e-5–1e-4 | 100 Mbps–1 Gbps | high (managed/leased QoS) | IEEE 802.3 / IEC 61784 industrial Ethernet practice |
| Cellular / 5G-class | ~10–40 ms typical | ~1e-3–1e-2 under mobility | tens of Mbps | medium–high (priority slice) | 3GPP TR 22.804 / TR 38.913 industrial IoT latency targets |
| LEO satellite class | ~30–80 ms RTT-class proxy | ~1e-3–2e-2 | tens of Mbps | medium–low (best-effort) | Public Starlink / LEO measurement literature |
| GEO satellite | ~250–280 ms one-way | ~1e-3–5e-2 (weather/fade) | few–tens Mbps | lowest (bulk backhaul) | ITU-R GEO propagation |

**Cost polarity note:** operational cost is modelled as higher for managed low-latency links and lower for best-effort satellite-class backhaul, so criticality-aware routing faces a real QoS-vs-cost tradeoff (see `src/link_models.py`).

Exact numeric vectors used in code are listed in `src/link_models.py` with inline citations.

## Traffic / SCADA criticality model

Stream classes (critical control vs non-critical telemetry) use published industrial control / oil-field digitalisation guidance on message criticality and rates:

- Critical: PLC/safety/alarm-class flows (low volume, high reliability / low latency)
- Non-critical: bulk telemetry / historian feeds (higher volume, delay-tolerant)

Oil-field event context: Petrobras **3W** public dataset (Vargas et al.) documents real offshore well event telemetry structure; we use it only for **class mix / burstiness priors**, not as IP packet captures (3W is process sensors, not L3 traces). DOI / repo: https://github.com/petrobras/3W

## What is *not* claimed

- No proprietary oil-company telecom SNMP dumps.
- No fabricated “field uptime 99.97%” measurements from earlier abstract text.
- Simulation outputs are reproducible from the public topologies + documented link/traffic models above.
