# Order Picking System Selection — Reproducible Synthetic Scenario Study (2026)

Companion repository for:

**How Goal Scaling and Budget-Target Design Affect Order Picking System Selection: A Reproducible Four-Alternative Scenario Study**

## What the study does — and does not do

This is a deterministic **synthetic** scenario experiment: 108 warehouse contexts,
four order picking system (OPS) alternatives per context, and five performance
criteria (CAPEX, OPEX, picking time, floor area, throughput capacity).

The experiment compares four scoring specifications:

1. Entropy weights with **unscaled** deviations (legacy benchmark; mixed units, not recommended).
2. Entropy weights with **target-normalized** deviations (primary specification).
3. Equal weights with target-normalized deviations.
4. Entropy weights with within-scenario **range-normalized** deviations.

In addition, each of the 108 contexts is evaluated at LOW, MED, and HIGH
CAPEX target quantiles with the operating context and other targets fixed.

The source data have **not** been validated against actual warehouse installations;
the accessible repository does **not** contain the original scenario generator,
a field calibration protocol, or performance values for the fifth, fully automated
OPS category. Accordingly, the results are model-behavior diagnostics, **not**
claims that any given OPS is universally best.

## Current structure

- `data/scenarios.csv`: 108 synthetic scenario contexts (retained, unmodified).
- `data/ops_performance_criteria.csv`: 432 synthetic OPS–scenario rows (retained, unmodified).
- `data/scenarios_policy_targets.csv`: 108 scenario policy targets (retained, unmodified).
- `analysis/reproduce_2026.py`: **canonical** current reproduction script and regression checks.
- `analysis/requirements.txt`: current Python requirements.
- `results/revised_2026/`: machine-generated current paper tables, full decision files, plots and hashes (after successful reproduction).
- `.github/workflows/reproduce-ops-2026.yml`: repeatable GitHub Actions run and a self-contained anonymized review archive.
- `code/`: original historical experiment; retained for traceability, not the current research result.

## Reproduce

From the repository root with Python 3.11:

```bash
python -m pip install -r analysis/requirements.txt
python analysis/reproduce_2026.py --data-dir data --out-dir results/revised_2026
```

The Python script stops with an AssertionError if the source layout or expected
deterministic results differ; it does not silently accept new/changed CSVs.

Expected aggregate OPS frequencies in this fixed OPS order
(Picker-to-Parts, Pick-to-Box, Pick-and-Sort, Parts-to-Picker):

| Specification | Counts |
| --- | --- |
| Raw entropy | 18 / 72 / 18 / 0 |
| Target-scaled entropy | 0 / 56 / 52 / 0 |
| Target-scaled equal | 0 / 58 / 50 / 0 |
| Range-scaled entropy | 0 / 45 / 57 / 6 |

Revised target-scaled selections differ from the raw baseline in 52 of 108 cases.
Across the three counterfactual CAPEX targets, LOW and HIGH differ for 100 of
108 contexts. These are **within-dataset counts**, not inferential statistics.

### Fully self-contained reviewer archive

After a successful GitHub Actions run, download the
`OPS_2026_ANONYMOUS_REPLICATION` artifact under the run's *Artifacts* section.
The inner ZIP contains all three original input CSVs, the analysis script,
requirements, complete decision-level output CSVs, source checksums and two
figures. Upload the downloaded ZIP as a supplementary file if requested by
the journal. Do **not** put a direct link to this author-identified public repository in the anonymous manuscript or its anonymized review supplements; it can compromise double-blind review. Use the complete anonymized supplementary ZIP instead.

### Publication status

The GitHub repository is public. A Zenodo DOI should be cited only after the corresponding release has actually been archived and verified on Zenodo. The repository and any DOI-bearing record contain author-identifying metadata and therefore are not suitable as a link in an anonymous manuscript.

## License

MIT for repository software (see `LICENSE`). The source input CSVs are
scenario-generated examples and must not be represented as observed industrial
costs or performance figures.
