# Maturity level 5 — checklist

| Criterion | Status |
|---|---|
| Working reproducible routing/simulation pipeline | Yes (`scripts/run_experiments.py`) |
| Real public structural data (Topology Zoo) | Yes (`data/topology/*.graphml`) |
| Documented heterogeneous link parameters with citations | Yes (`src/link_models.py`, `data/SOURCES.md`) |
| Baselines: shortest-path, ECMP, single-criterion | Yes |
| MCDM variants: AHP, TOPSIS, Fuzzy-AHP | Yes |
| Ablations (failover on/off) | Yes |
| Sensitivity (degradation fraction sweep) | Yes |
| Statistical tests over multiple seeds (Wilcoxon) | Yes (20 seeds) |
| `results.json` with real metrics | Yes |
| Real figures (PNG/PDF) | Yes (`results/figures/`) |
| No fabricated field uptime/cost claims from prior abstract | Yes |

This pack intentionally says **maturity level 5** (not TRL jargon in product docs).
