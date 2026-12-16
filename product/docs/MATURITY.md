# Maturity level 5 — checklist

| Criterion | Status |
|---|---|
| Working reproducible routing/simulation pipeline | Yes (`scripts/run_experiments.py`) |
| Real public structural data (Topology Zoo) | Yes (`data/topology/*.graphml`) |
| Documented heterogeneous link parameters with citations | Yes (`src/link_models.py`, `data/SOURCES.md`) |
| Shared-risk field overlay (radio group, LEO shell, GEO beam) | Yes (`src/topology.py`) |
| Proposed management rule (SR-CAP) | Yes (`src/protect.py`) |
| Baselines: shortest-path, ECMP, single-criterion, AHP, TOPSIS, Fuzzy-AHP | Yes |
| Classical link-disjoint reserved backup | Yes |
| Ablations: no backup; backup computed but not reserved | Yes |
| Dedicated protection slot on the satellite homing | Yes |
| Equal detection time for every policy that recovers | Yes (20 ms) |
| Load sensitivity (0.50, 0.70, 0.90) | Yes |
| Statistical tests over 20 seeds (paired Wilcoxon, Holm) | Yes |
| `results.json` with real metrics | Yes |
| Figures (PNG/PDF) | Yes (`results/figures/`) |
| Mechanism test where the radio group is shared by the link-disjoint backup | Yes (`tests/test_srcap.py`) |
| No fabricated field uptime or cost claims | Yes |

This pack says **maturity level 5**.
