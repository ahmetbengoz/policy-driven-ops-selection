# code/run_experiments.py
import os
import pandas as pd

from entropy_weights import entropy_weights
from policy_gp_solver import solve_policy_gp_for_all_scenarios

# Paths
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
RES_DIR = os.path.join(ROOT, "results")

SCENARIOS_POLICY = os.path.join(DATA_DIR, "scenarios_policy_targets.csv")
PERF_FILE = os.path.join(DATA_DIR, "ops_performance_criteria.csv")

# Criteria configuration (must match CSV column names)
CRITERIA_COLS = [
    "capex_eur",
    "opex_eur_per_day",
    "time_sec_per_line",
    "required_area_m2",
    "capacity_lines_per_day",
]

CRITERIA_TYPES = {
    "capex_eur": "cost",
    "opex_eur_per_day": "cost",
    "time_sec_per_line": "cost",
    "required_area_m2": "cost",
    "capacity_lines_per_day": "benefit",
}

def ensure_results_dir():
    os.makedirs(RES_DIR, exist_ok=True)

def main():
    ensure_results_dir()

    scen_pol = pd.read_csv(SCENARIOS_POLICY)
    perf = pd.read_csv(PERF_FILE)

    # Compute segmented entropy weights by order size regime (small vs large)
    weights_by_os = {}
    for os_regime in ["small", "large"]:
        perf_seg = perf.merge(
            scen_pol[["scenario_id", "group_id", "order_size_regime"]],
            on=["scenario_id", "group_id"],
            how="left",
        )
        sub = perf_seg[perf_seg["order_size_regime"].str.lower() == os_regime]
        w = entropy_weights(sub, CRITERIA_COLS, CRITERIA_TYPES)
        weights_by_os[os_regime] = w

    # Solve policy-driven GP for all scenario-group combinations
    sol = solve_policy_gp_for_all_scenarios(
        scenarios_policy=scen_pol,
        performance=perf,
        weights_by_ordersize=weights_by_os,
        criteria_cols=CRITERIA_COLS,
        criteria_types=CRITERIA_TYPES
    )

    # --- Export outputs used in the paper ---
    sol_out = os.path.join(RES_DIR, "policy_gp_solutions.csv")
    sol.to_csv(sol_out, index=False)

    overall = sol["selected_ops"].value_counts().reset_index()
    overall.columns = ["selected_ops", "count"]
    overall.to_csv(os.path.join(RES_DIR, "policy_ops_distribution_overall.csv"), index=False)

    by_budget = sol.groupby(["budget_class", "selected_ops"]).size().reset_index(name="count")
    by_budget.to_csv(os.path.join(RES_DIR, "policy_ops_distribution_by_budget.csv"), index=False)

    # Optional: store weights used
    weights_rows = []
    for os_regime, w in weights_by_os.items():
        for c, val in w.items():
            weights_rows.append({"segment": f"order_size={os_regime}", "criterion": c, "weight": val})
    pd.DataFrame(weights_rows).to_csv(os.path.join(RES_DIR, "segmented_entropy_weights_policy.csv"), index=False)

    print("Done. Results written to /results")

if __name__ == "__main__":
    main()
