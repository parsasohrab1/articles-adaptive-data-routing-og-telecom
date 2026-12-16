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

## Field overlay and shared risk (this study)

`src/topology.py` (`annotate_field_overlay`) does not paint technologies independently on edges.

- About 45% of nodes, weighted toward low degree, are remote pads. The rest are plant nodes.
- Plant-plant edges are industrial Ethernet. Each such edge is its own shared-risk group.
- A pad with one incident edge is single-homed cellular. A pad with two or more edges keeps all but one on cellular access in that pad's radio group (`ran-0` or `ran-1`) and uses the remaining edge as satellite homing.
- Even-bucket pads home on one shared LEO shell. Odd-bucket pads home on one shared GEO beam.
- The satellite homing edge has one dedicated protection slot. Working paths and best-effort admission cannot use it. A backup selected at admission time can.

Critical fraction 0.40, about 70% of flows touch a pad, and the flow count is `clip(round(0.70 * working_slots / 3), 24, 80)`. These are modelling choices, not fitted to a result. This study does not read the Petrobras 3W files.

## Traffic classes

- Critical: control and safety flows. Placed before best-effort, then given a backup when the policy reserves one.
- Non-critical: telemetry. Every policy gives these flows the minimum-cost path on residual working slots.

## What is *not* claimed

- No proprietary oil-company telecom SNMP dumps.
- No fabricated “field uptime 99.97%” measurements from earlier abstract text.
- Simulation outputs are reproducible from the public topologies + documented link/traffic models above.
