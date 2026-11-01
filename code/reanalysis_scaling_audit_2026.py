"""Sensitivity audit of the archived four-alternative OPS dataset.
Run: python code/reanalysis_scaling_audit_2026.py
Requires numpy, pandas and matplotlib. Input files are not modified.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "revision_outputs"
OUT.mkdir(exist_ok=True)
C = ["capex_eur","opex_eur_per_day","time_sec_per_line","required_area_m2","capacity_lines_per_day"]
T = ["capex_target_eur","opex_target_eur_per_day","time_target_sec_per_line","area_target_m2","capacity_target_lines_per_day"]
OPS = ["Picker-to-Parts","Pick-to-Box","Pick-and-Sort","Parts-to-Picker"]
SC = pd.read_csv(DATA/"scenarios.csv")
S = pd.read_csv(DATA/"scenarios_policy_targets.csv")
X = pd.read_csv(DATA/"ops_performance_criteria.csv")
assert (len(SC),len(S),len(X))==(108,108,432)
assert not any(df.isna().any().any() for df in (SC,S,X))
assert not S.duplicated(["scenario_id","group_id"]).any()
assert not X.duplicated(["scenario_id","group_id","ops_name"]).any()
assert (X.groupby(["scenario_id","group_id"]).size()==4).all()
assert set(X.ops_name)==set(OPS)
assert (S[T]>0).all().all() and (X[C]>0).all().all()
key=lambda r:(r.scenario_id,r.group_id)
groups={k:z.reset_index(drop=True) for k,z in X.groupby(["scenario_id","group_id"],sort=False)}
segments=X.merge(S[["scenario_id","group_id","order_size_regime"]],on=["scenario_id","group_id"],validate="many_to_one")
def entropy(df):
    z=df[C].to_numpy(dtype=float).copy()
    z[:,:4]=1.0/(z[:,:4]+1e-12)
    p=z/z.sum(axis=0)
    e=-(p*np.log(p+1e-12)).sum(axis=0)/np.log(len(p))
    d=np.maximum(0,1-e)
    return d/d.sum() if d.sum()>1e-12 else np.ones(5)/5
W={seg:entropy(segments[segments.order_size_regime.str.lower()==seg]) for seg in ("small","large")}
def evaluate(s,block,weights,mode,target_capex=None):
    y=block[C].to_numpy(dtype=float)
    t=s[T].to_numpy(dtype=float).copy()
    if target_capex is not None:t[0]=target_capex
    dev=np.maximum(y-t,0)
    dev[:,4]=np.maximum(t[4]-y[:,4],0)
    if mode=="target":dev/=t
    elif mode=="range":dev/=np.maximum(1,y.max(axis=0)-y.min(axis=0))
    elif mode!="raw":raise ValueError(mode)
    score=(dev*weights).sum(axis=1)
    return str(block.iloc[int(np.argmin(score))].ops_name)
methods={"raw_entropy":("raw","entropy"),"target_entropy":("target","entropy"),"target_equal":("target","equal"),"range_entropy":("range","entropy")}
rows=[];cross=[]
for _,s in S.iterrows():
    block=groups[key(s)]
    for name,(mode,weight_mode) in methods.items():
        w=W[str(s.order_size_regime).lower()] if weight_mode=="entropy" else np.ones(5)/5
        op=evaluate(s,block,w,mode)
        rows.append({"scenario_id":s.scenario_id,"group_id":s.group_id,"model":name,"selected_ops":op,"budget_class":s.budget_class})
    for budget,q in (("LOW",.25),("MED",.5),("HIGH",.75)):
        cap=float(np.quantile(block.capex_eur.to_numpy(dtype=float),q))
        if budget==s.budget_class:assert np.isclose(cap,float(s.capex_target_eur))
        op=evaluate(s,block,W[str(s.order_size_regime).lower()],"target",cap)
        cross.append({"scenario_id":s.scenario_id,"group_id":s.group_id,"budget":budget,"selected_ops":op,"capex_target_eur":cap})
R=pd.DataFrame(rows);CF=pd.DataFrame(cross)
R.to_csv(OUT/"selection_all_models.csv",index=False)
CF.to_csv(OUT/"counterfactual_budget_grid.csv",index=False)
R.groupby(["model","selected_ops"]).size().rename("count").reset_index().to_csv(OUT/"selection_counts.csv",index=False)
CF.groupby(["budget","selected_ops"]).size().rename("count").reset_index().to_csv(OUT/"counterfactual_counts.csv",index=False)
pd.DataFrame([{"segment":k,**dict(zip(C,w))} for k,w in W.items()]).to_csv(OUT/"entropy_weights.csv",index=False)
S.groupby(["sku_level","space_regime","budget_class"]).size().rename("n").reset_index().to_csv(OUT/"context_budget_confounding.csv",index=False)
piv=R.pivot(index=["scenario_id","group_id"],columns="model",values="selected_ops")
cfp=CF.pivot(index=["scenario_id","group_id"],columns="budget",values="selected_ops")
stats={
"legacy_vs_target_changes":int((piv.raw_entropy!=piv.target_entropy).sum()),
"target_entropy_vs_equal_changes":int((piv.target_entropy!=piv.target_equal).sum()),
"target_entropy_vs_range_changes":int((piv.target_entropy!=piv.range_entropy).sum()),
"budget_low_high_switches":int((cfp.LOW!=cfp.HIGH).sum())
}
# Regression checks on the archived dataset (not on independently calibrated evidence).
assert stats=={"legacy_vs_target_changes":52,"target_entropy_vs_equal_changes":12,"target_entropy_vs_range_changes":17,"budget_low_high_switches":100},stats
for model,counts in {"raw_entropy":[18,72,18,0],"target_entropy":[0,56,52,0],"target_equal":[0,58,50,0],"range_entropy":[0,45,57,6]}.items():
    actual=R[R.model==model].selected_ops.value_counts().reindex(OPS,fill_value=0).to_list()
    assert actual==counts,(model,actual)
print("AUDIT PASS",stats)
print("NOTICE: input performance values are synthetic and a fifth fully automated OPS is absent.")
