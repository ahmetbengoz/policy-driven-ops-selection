#!/usr/bin/env python3
"""Reproduce the synthetic four-OPS specification-sensitivity study.

Usage:
    python analysis/reproduce_2026.py --data-dir data --out-dir results/revised_2026

Scientific boundaries: not field-calibrated; fifth (fully automated) OPS absent.
The baseline raw-deviation model is a comparison condition, not a recommended GP specification.
"""
from pathlib import Path
import argparse
import hashlib
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

CRIT = ["capex_eur", "opex_eur_per_day", "time_sec_per_line",
        "required_area_m2", "capacity_lines_per_day"]
TARG = ["capex_target_eur", "opex_target_eur_per_day",
        "time_target_sec_per_line", "area_target_m2", "capacity_target_lines_per_day"]
OPS = ["Picker-to-Parts", "Pick-to-Box", "Pick-and-Sort", "Parts-to-Picker"]
BUDGET = {"LOW": .25, "MED": .50, "HIGH": .75}
EPS = 1e-12


def entropy_weights(part):
    a = part[CRIT].to_numpy(dtype=float)
    if a.shape[0] <= 1 or (a <= 0).any():
        raise ValueError("Invalid entropy input")
    z = a.copy()
    z[:, :4] = 1 / (z[:, :4] + EPS)
    p = z / z.sum(axis=0)
    e = -(p * np.log(p + EPS)).sum(axis=0) / np.log(len(part))
    d = np.maximum(0, 1 - e)
    return d / d.sum() if d.sum() > EPS else np.full(5, .2)


def evaluate(block, targets, weights, scale):
    perf = block[CRIT].to_numpy(dtype=float)
    deviation = np.maximum(0, perf - targets)
    deviation[:, 4] = np.maximum(0, targets[4] - perf[:, 4])
    if scale == "target":
        deviation = deviation / targets
    elif scale == "range":
        deviation = deviation / np.maximum(1, perf.max(axis=0) - perf.min(axis=0))
    elif scale != "raw":
        raise ValueError(scale)
    scores = (deviation * weights).sum(axis=1)
    pos = int(np.argmin(scores))
    return str(block.iloc[pos]["ops_name"]), float(scores[pos])


def run(data_dir, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    names = ["scenarios.csv", "ops_performance_criteria.csv", "scenarios_policy_targets.csv"]
    for name in names:
        if not (data_dir/name).is_file():
            raise FileNotFoundError(data_dir/name)
    contexts = pd.read_csv(data_dir/names[0])
    perf = pd.read_csv(data_dir/names[1])
    policies = pd.read_csv(data_dir/names[2])
    if (len(contexts), len(perf), len(policies)) != (108, 432, 108):
        raise AssertionError("Unexpected source row count")
    for d in (contexts, perf, policies):
        if d.isna().values.any():
            raise AssertionError("Missing source values")
    key = ["scenario_id", "group_id"]
    if policies.duplicated(key).any() or contexts.duplicated(key).any():
        raise AssertionError("Duplicate warehouse context")
    if perf.duplicated(key+["ops_name"]).any():
        raise AssertionError("Duplicate alternative record")
    if set(perf["ops_name"]) != set(OPS):
        raise AssertionError("The study covers exactly four OPS alternatives")
    if not (perf.groupby(key).size()==4).all():
        raise AssertionError("Missing scenario alternatives")
    if (perf[CRIT]<=0).values.any() or (policies[TARG]<=0).values.any():
        raise AssertionError("Nonpositive values invalidate proportional scaling")
    joined = perf.merge(policies[key+["order_size_regime"]], on=key, validate="many_to_one")
    W = {g: entropy_weights(joined[joined.order_size_regime.str.lower()==g])
         for g in ("small", "large")}
    blocks = dict(tuple(perf.groupby(key, sort=False)))
    models = {
        "raw_entropy": ("raw", "entropy"),
        "target_entropy": ("target", "entropy"),
        "target_equal": ("target", "equal"),
        "range_entropy": ("range", "entropy"),
    }
    out = []
    counter = []
    for _, row in policies.iterrows():
        block = blocks[(row.scenario_id, row.group_id)]
        targets = row[TARG].to_numpy(dtype=float)
        group = row["order_size_regime"].lower()
        for model, (scale, weighting) in models.items():
            w = W[group] if weighting=="entropy" else np.full(5, .2)
            sel, obj = evaluate(block, targets, w, scale)
            out.append({"scenario_id": row.scenario_id, "group_id":row.group_id,
                        "model": model, "selected_ops": sel, "objective":obj})
        caps = block.capex_eur.to_numpy(dtype=float)
        for label, q in BUDGET.items():
            target = targets.copy()
            target[0] = np.quantile(caps, q)
            if label==row.budget_class and not np.isclose(target[0], row.capex_target_eur, rtol=1e-10):
                raise AssertionError("Policy CAPEX target differs from stated percentile")
            sel, obj = evaluate(block, target, W[group], "target")
            counter.append({"scenario_id":row.scenario_id, "group_id":row.group_id,
                            "budget_class":label, "capex_target_eur":target[0],
                            "selected_ops":sel, "objective":obj})
    out = pd.DataFrame(out)
    cf = pd.DataFrame(counter)
    out.to_csv(out_dir/"model_decisions.csv",index=False)
    cf.to_csv(out_dir/"counterfactual_budget_grid.csv",index=False)
    counts = out.groupby(["model","selected_ops"]).size().unstack(fill_value=0).reindex(
        index=list(models), columns=OPS, fill_value=0)
    budget = cf.groupby(["budget_class","selected_ops"]).size().unstack(fill_value=0).reindex(
        index=list(BUDGET),columns=OPS,fill_value=0)
    counts.to_csv(out_dir/"model_counts.csv")
    budget.to_csv(out_dir/"counterfactual_counts.csv")
    pd.DataFrame(W,index=CRIT).T.to_csv(out_dir/"entropy_weights.csv",index_label="order_size_regime")
    x=out.pivot(index=key,columns="model",values="selected_ops")
    budget_x=cf.pivot(index=key,columns="budget_class",values="selected_ops")
    changed=int((x.raw_entropy!=x.target_entropy).sum())
    low_high=int((budget_x.LOW!=budget_x.HIGH).sum())
    # Regression tests: these are source-specific deterministic results, not estimates of external validity.
    expected=np.array([[18,72,18,0],[0,56,52,0],[0,58,50,0],[0,45,57,6]])
    expected_budget=np.array([[0,104,4,0],[0,58,50,0],[0,4,104,0]])
    if not np.array_equal(counts.to_numpy(),expected):
        raise AssertionError("Unexpected model counts")
    if not np.array_equal(budget.to_numpy(),expected_budget):
        raise AssertionError("Unexpected counterfactual counts")
    if changed!=52 or low_high!=100:
        raise AssertionError("Unexpected model-switch counts")
    x_conf=policies.groupby(["sku_level","space_regime","budget_class"]).size().reset_index(name="n")
    x_conf.to_csv(out_dir/"budget_context_confounding.csv",index=False)
    sha={name:hashlib.sha256((data_dir/name).read_bytes()).hexdigest() for name in names}
    report={"input_sha256":sha,"scenario_count":108,"performance_rows":432,
            "changed_raw_to_target":changed,"changed_low_to_high_capex":low_high,
            "model_counts":counts.to_dict("index"),"budget_counts":budget.to_dict("index"),
            "limitations":["Synthetic performance values have no traceable field calibration",
                           "Only four OPS types observed; fifth fully automated category is not modeled",
                           "Three CAPEX aspiration levels are constructed from the alternatives",
                           "Raw-score model sums deviations with incompatible units"]}
    (out_dir/"reproduction_manifest.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    fig,ax=plt.subplots(figsize=(10,5.3))
    y=np.arange(4);left=np.zeros(4)
    for op in OPS:
        values=counts[op].to_numpy()
        ax.barh(y,values,left=left,label=op)
        for i,v in enumerate(values):
            if v:ax.text(left[i]+v/2,i,str(v),ha="center",va="center",fontsize=9)
        left+=values
    ax.set_yticks(y,["Raw entropy","Target-scaled entropy","Target-scaled equal","Range-scaled entropy"])
    ax.set_xlabel("Selected synthetic scenarios (n = 108)");ax.set_xlim(0,108)
    ax.invert_yaxis();ax.legend(loc="upper center",bbox_to_anchor=(.5,-.14),ncol=2,frameon=False)
    fig.tight_layout();fig.savefig(out_dir/"Figure1_scaling_comparison.png",dpi=300,bbox_inches="tight");plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4.4))
    matrix=budget.to_numpy()
    im=ax.imshow(matrix,cmap="Blues",aspect="auto",vmin=0,vmax=108)
    ax.set_xticks(range(4),OPS,rotation=16,ha="right")
    ax.set_yticks(range(3),list(BUDGET))
    for (i,j),v in np.ndenumerate(matrix):
        ax.text(j,i,str(v),ha="center",va="center",color="white" if v>60 else "black")
    ax.set_ylabel("Counterfactual CAPEX target class")
    fig.colorbar(im,ax=ax,label="Count");fig.tight_layout()
    fig.savefig(out_dir/"Figure2_budget_counterfactual.png",dpi=300,bbox_inches="tight");plt.close(fig)
    print(json.dumps({"changed_raw_to_target":changed,"changed_low_high":low_high,
                      "selection_counts":report["model_counts"]},indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data-dir",type=Path,default=Path("data"))
    p.add_argument("--out-dir",type=Path,default=Path("results/revised_2026"))
    a=p.parse_args()
    run(a.data_dir,a.out_dir)
