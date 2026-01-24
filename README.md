# Policy-Driven OPS Selection (Entropy-Weighted Goal Programming)

This repository accompanies the manuscript:

**“A Policy-Driven Multi-Criteria Goal Programming Framework for Order Picking System Selection”**

The goal of this repository is to enable full reproducibility of the computational results reported in the paper, including scenario definitions, policy-driven targets, entropy-based weighting, and the optimisation-based OPS selection procedure.

---

## Repository Structure

- `data/`
  - `scenarios.csv` — base scenario definitions (warehouse context factors)
  - `ops_performance_criteria.csv` — OPS performance dataset (4 OPS alternatives × 5 criteria)
  - `scenarios_policy_targets.csv` — policy-driven targets (budget class and service-level targets)

- `code/`
  - `entropy_weights.py` — Shannon entropy weighting (objective criterion weights)
  - `policy_gp_solver.py` — policy-driven goal programming (GP) selection logic
  - `run_experiments.py` — end-to-end runner that reproduces the paper tables

- `results/`
  - Generated outputs (CSV) corresponding to the tables reported in the paper.

---

## Data Description (High-Level)

The study evaluates four OPS alternatives:
- Picker-to-Parts
- Pick-to-Box
- Pick-and-Sort
- Parts-to-Picker

Five criteria are used:
- CAPEX (EUR) — cost (minimise)
- OPEX (EUR/day) — cost (minimise)
- Picking time (sec/line) — cost (minimise)
- Required area (m²) — cost (minimise)
- Throughput capacity (lines/day) — benefit (maximise)

Policy-driven targets are defined per scenario using:
- Budget posture (LOW / MED / HIGH) for CAPEX targets
- Service-level targets for picking time
- Demand and available space for capacity and area targets

Full modelling details and assumptions are provided in the manuscript.

---

## How to Reproduce Results

### Requirements
- Python 3.9+ recommended
- Packages: `pandas`, `numpy`

Install dependencies:
```bash
pip install pandas numpy

### Run
python code/run_experiments.py

Outputs

### After running, the following files are generated in results/:

- policy_gp_solutions.csv
Scenario-level OPS selections and objective values.

- policy_ops_distribution_overall.csv
Overall OPS selection distribution (Table 1).

- policy_ops_distribution_by_budget.csv
OPS distribution by budget class (Table 2).

- segmented_entropy_weights_policy.csv
Entropy weights used for small vs. large order-size regimes.

### Notes on Reproducibility

- The datasets are scenario-based and designed to reflect realistic warehouse operating conditions.

- Running run_experiments.py regenerates the reported results deterministically from the input CSV files.

License

MIT License.
