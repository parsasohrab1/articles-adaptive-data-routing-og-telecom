# Adaptive Multi-Criteria OG Field Telecom Routing (maturity level 5)

Reproducible routing/simulation pipeline for heterogeneous oil & gas field telecom:
Internet Topology Zoo graphs + documented Ethernet / 5G-class / LEO / GEO link models,
baselines (shortest-path, ECMP, single-criterion), MCDM (AHP, TOPSIS, Fuzzy-AHP),
ablations, sensitivity, multi-seed statistics → `results/results.json` and figures.

## Quick start

```bash
cd product
pip install -r requirements.txt
PYTHONPATH=. python scripts/run_experiments.py
```

## Data

See [`data/SOURCES.md`](data/SOURCES.md). Topology Zoo GraphML files live under `data/topology/`
(Knight et al., IEEE JSAC 2011). No fabricated field SNMP dumps.

## Layout

- `src/` — topology load, link models, routing policies, simulator
- `scripts/run_experiments.py` — full empirical suite
- `results/` — `results.json`, `runs.csv`, `figures/`
- `docs/MATURITY.md` — maturity level 5 checklist

## License / citation

Topology Zoo data retain their upstream citation requirements.
