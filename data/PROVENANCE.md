# Synthetic OPS dataset provenance and scope

This folder contains the **unchanged** numerical inputs of a deterministic scenario experiment.
The input CSVs have been retained from the original source repository. Their availability
does not establish where the performance coefficients originally came from.

| File | Rows | Function |
| --- | ---: | --- |
| scenarios.csv | 108 | Warehouse contexts, 3 item groups × 3 SKU regimes × 3 demand levels × 2 order-size regimes × 2 space regimes |
| ops_performance_criteria.csv | 432 | Four OPS alternatives per context × five performance criteria |
| scenarios_policy_targets.csv | 108 | Target levels for the five criteria, and a budget class |

**No empirical calibration**: the accessible materials do not include a verified industry
dataset, field cost quotes, an original scenario-generator program, or a calibration table
mapping each OPS alternative's five performance measures to real installations.

**Alternative universe**: Picker-to-Parts, Pick-to-Box, Pick-and-Sort and Parts-to-Picker
are present. A fifth category, fully automated systems (as discussed in the classical OPS
classification literature), has no performance records and is not simulated.
No rank or conclusion for the absent category can be inferred.

**Policy interpretation**: CAPEX aspiration levels are within-scenario quantiles over
the four candidate alternatives, not independently disclosed corporate budgets.
Original LOW/MED/HIGH labels co-vary with SKU and space characteristics.
The revised analysis independently varies CAPEX quantiles within fixed contexts to
test sensitivity, not causal investment policy effects.

**Entropy**: weights are derived from the synthetic performance values across all
216 alternative–scenario rows in each order-size segment; they are not elicited
subjective expert preferences, but they inherit the assumptions of the constructed data.

**Cost comparability**: mixed-unit raw goal deviations are supplied for reproduction
of the legacy specification only and should not be used as evidence of superiority.

This is appropriate as a transparent *model specification sensitivity audit*, not as a
field-validated prescription for warehouse investment.
