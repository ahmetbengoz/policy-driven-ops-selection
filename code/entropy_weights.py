# code/entropy_weights.py
import numpy as np
import pandas as pd

EPS = 1e-12

def _to_benefit_matrix(df: pd.DataFrame, criteria_types: dict) -> pd.DataFrame:
    """
    Convert cost criteria to benefit form using reciprocal transform.
    criteria_types: {"col": "cost"|"benefit"}
    """
    X = df.copy()
    for col, typ in criteria_types.items():
        if typ == "cost":
            X[col] = 1.0 / (X[col].astype(float) + EPS)
        else:
            X[col] = X[col].astype(float)
    return X

def entropy_weights(df: pd.DataFrame, criteria_cols: list, criteria_types: dict) -> dict:
    """
    Compute Shannon-entropy weights over alternatives for given criteria columns.
    Returns: {col: weight}
    """
    X = _to_benefit_matrix(df[criteria_cols], criteria_types)

    # Normalization (probability matrix)
    col_sums = X.sum(axis=0).replace(0, EPS)
    P = X.div(col_sums, axis=1)

    n = len(P)
    if n <= 1:
        # Degenerate case; fall back to equal weights
        return {c: 1.0 / len(criteria_cols) for c in criteria_cols}

    k = 1.0 / np.log(n)
    E = -k * (P * np.log(P + EPS)).sum(axis=0)     # entropy
    D = 1.0 - E                                   # diversification
    if float(D.sum()) <= EPS:
        return {c: 1.0 / len(criteria_cols) for c in criteria_cols}

    W = (D / D.sum()).to_dict()
    return {c: float(W[c]) for c in criteria_cols}
