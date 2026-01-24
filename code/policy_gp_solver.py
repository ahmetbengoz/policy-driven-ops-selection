# code/policy_gp_solver.py
import pandas as pd

OPS_COL = "ops_name"

def solve_policy_gp_for_all_scenarios(
    scenarios_policy: pd.DataFrame,
    performance: pd.DataFrame,
    weights_by_ordersize: dict,
    criteria_cols: list,
    criteria_types: dict
) -> pd.DataFrame:
    """
    For each (scenario_id, group_id) select the OPS alternative that minimizes
    entropy-weighted GP deviations under policy-driven targets.

    weights_by_ordersize: {"small": {col: w}, "large": {col: w}}
    criteria_types: {col: "cost"|"benefit"}
    """
    out_rows = []

    # Index performance for faster lookup
    perf_keyed = performance.set_index(["scenario_id", "group_id"], drop=False)

    for _, s in scenarios_policy.iterrows():
        sid = int(s["scenario_id"])
        gid = int(s["group_id"])
        os = str(s["order_size_regime"]).lower().strip()

        # Targets (policy-driven)
        targets = {
            "capex_eur": float(s["capex_target_eur"]),
            "opex_eur_per_day": float(s["opex_target_eur_per_day"]),
            "time_sec_per_line": float(s["time_target_sec_per_line"]),
            "required_area_m2": float(s["area_target_m2"]),
            "capacity_lines_per_day": float(s["capacity_target_lines_per_day"]),
        }

        # Weights
        w = weights_by_ordersize[os]

        # Performance block for this scenario-group (4 OPS rows)
        block = perf_keyed.loc[(sid, gid)]
        if isinstance(block, pd.Series):
            block = block.to_frame().T

        best_obj = float("inf")
        best_ops = None
        best_penals = None

        for _, r in block.iterrows():
            obj = 0.0
            penals = {}

            for col in criteria_cols:
                if criteria_types[col] == "cost":
                    d_plus = max(0.0, float(r[col]) - targets[col])
                    pen = w[col] * d_plus
                else:
                    d_minus = max(0.0, targets[col] - float(r[col]))
                    pen = w[col] * d_minus

                penals[col] = pen
                obj += pen

            if obj < best_obj:
                best_obj = obj
                best_ops = str(r[OPS_COL])
                best_penals = penals

        out_rows.append({
            "scenario_id": sid,
            "group_id": gid,
            "order_size_regime": os,
            "budget_class": s["budget_class"],
            "sku_level": s["sku_level"],
            "demand_level": s["demand_level"],
            "space_regime": s["space_regime"],
            "selected_ops": best_ops,
            "objective": best_obj,
            "penal_capex": best_penals["capex_eur"],
            "penal_opex": best_penals["opex_eur_per_day"],
            "penal_time": best_penals["time_sec_per_line"],
            "penal_area": best_penals["required_area_m2"],
            "penal_capacity": best_penals["capacity_lines_per_day"],
        })

    return pd.DataFrame(out_rows)
