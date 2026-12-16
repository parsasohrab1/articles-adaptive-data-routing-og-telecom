# SR-CAP field-network management study (maturity level 5)

Reproducible evaluation of a shared-risk protection and class-admission rule for
heterogeneous field telecom. Internet Topology Zoo graphs are labelled as
dual-homed pads (cellular radio groups plus one LEO or GEO homing). Baselines
include shortest-path, ECMP, single-criterion selection, AHP, TOPSIS and
Fuzzy-AHP, plus reserved link-disjoint protection. SR-CAP is the proposed rule.

## Quick start

```bash
cd product
pip install -r requirements.txt
PYTHONPATH=. python3 -m unittest tests.test_srcap
PYTHONPATH=. python3 scripts/run_experiments.py
```

## Data

See [`data/SOURCES.md`](data/SOURCES.md). Topology Zoo GraphML files live under
`data/topology/` (Knight et al., IEEE JSAC 2011). No fabricated field SNMP dumps.

## Layout

- `src/protect.py` — admission, SR-CAP, failure evaluation
- `src/topology.py` — Zoo loader and field overlay
- `scripts/run_experiments.py` — full study, statistics, figures
- `results/` — `results.json`, `runs.csv`, `figures/`
- `docs/MATURITY.md` — maturity level 5 checklist

## License / citation

Topology Zoo data retain their upstream citation requirements.
