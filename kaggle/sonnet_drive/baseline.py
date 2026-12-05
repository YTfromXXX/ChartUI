"""Baselines for Sonnet Drive Track B (predict target_sonnet_score).

    python baseline.py TRAIN.csv TEST.csv SUBMISSION.csv [--model physics|lightgbm|group]

group     mean score per driver_model (no features)
physics   the textbook formulas from the data card, with a per-driver offset learned from train
lightgbm  gradient boosting on raw columns, log-spiral features and the physics estimates
          (needs lightgbm; not available in every environment)

The data is synthetic (see ppc_sdk/sonnetdrive.py): the physics baseline shows how much of the
score the formulas explain, which is the headroom a learned model has to find.
"""

import math
import sys

import numpy as np
import pandas as pd

SPIRAL_STEPS = 96
ROCK_T = {"N01": 1.5, "N02": 1.5, "N03": 12.0, "N04": 10.0, "N05": 2.0}      # tensile strength, MPa (data card)
SIGMA = {"OCARINA": 35.0, "HARP": 15.0}
RATIOS = (0.5, 2 / 3, 1.0, 1.5, 2.0)
SYNC_CENTS = 30.0


def fold(c):
    c = (c + 600) % 1200 - 600
    return np.where(c == -600, 600.0, c)


def cents(a, b):
    return 1200 * np.log2(a / b)


def features(df: pd.DataFrame) -> pd.DataFrame:
    f = df.copy()
    f["spiral_k"] = SPIRAL_STEPS * np.log2(f["soliton_frequency_hz"] / 55.0)           # log-spiral position (0..383)
    f["spiral_turn"] = np.floor(f["spiral_k"] / SPIRAL_STEPS)
    f["spiral_phase"] = (f["spiral_k"] % SPIRAL_STEPS) / SPIRAL_STEPS
    T = f["node_id"].map(ROCK_T)
    f["p_frac_est"] = np.minimum(3 * f["stress_sh"] - f["stress_sH"] - f["pore_pressure_mpa"] + T, f["stress_sv"])
    f["u_est"] = f["pressure_setpoint_mpa"] / f["p_frac_est"]
    d = np.min([np.abs(fold(cents(f["tune_hz"], f["soliton_frequency_hz"] * r))) for r in RATIOS], axis=0)
    sigma = f["instrument_mode"].map(SIGMA)
    f["resonance_est"] = np.exp(-((d / sigma) ** 2))
    # sync reach from the other drivers' tunes at the same drive and step
    reach = np.zeros(len(f))
    for _, idx in f.groupby(["drive_id", "step"]).indices.items():
        t = f["tune_hz"].to_numpy()[idx]
        for a, i in enumerate(idx):
            others = np.delete(t, a)
            reach[i] = np.mean(np.abs(fold(cents(t[a], others))) <= SYNC_CENTS) if len(others) else 0.0
    f["reach_est"] = reach
    base = np.clip((f["qd_wavelength_nm"] - (460 + 70 * smoothstep(0.55, 0.95, f["u_est"]))) / 60, 0, 1)
    f["impurity_est"] = base
    q = 0.5 * (1 + np.vectorize(math.erf)((f["u_est"] - 1) / (0.045 * math.sqrt(2))))   # P(rupture)
    f["stability_est"] = (1 - q) * np.minimum(f["u_est"], 1.0) * (1 - 0.3 * f["impurity_est"])
    return f


def smoothstep(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def physics_core(f: pd.DataFrame) -> np.ndarray:
    return 0.30 * f["resonance_est"] + 0.30 * f["stability_est"] + 0.15 * f["reach_est"]


def fit_predict(train: pd.DataFrame, test: pd.DataFrame, model: str = "physics") -> np.ndarray:
    if model == "group":
        return test["driver_model"].map(train.groupby("driver_model")["target_sonnet_score"].mean()).fillna(train["target_sonnet_score"].mean()).to_numpy()
    ftr, fte = features(train), features(test)
    if model == "physics":
        resid = (ftr["target_sonnet_score"] - physics_core(ftr)).groupby(ftr["driver_model"]).mean()   # the quiz part, per driver
        return np.clip(physics_core(fte) + fte["driver_model"].map(resid).fillna(resid.mean()), 0, 1).to_numpy()
    if model == "lightgbm":
        import lightgbm as lgb
        cols = [c for c in ftr.columns if c not in ("row_id", "drive_id", "target_sonnet_score")]
        X = pd.concat([ftr[cols], fte[cols]])
        for c in ("node_id", "driver_model", "instrument_mode"):
            X[c] = X[c].astype("category")
        Xtr, Xte = X.iloc[:len(ftr)], X.iloc[len(ftr):]
        params = dict(objective="regression", learning_rate=0.03, num_leaves=31, bagging_fraction=0.8, bagging_freq=1,
                      feature_fraction=0.8, seed=0, verbose=-1)
        booster = lgb.train(params, lgb.Dataset(Xtr, ftr["target_sonnet_score"]), num_boost_round=600)
        return np.clip(booster.predict(Xte), 0, 1)
    raise ValueError(model)


def main(argv):
    model = "physics"
    if "--model" in argv:
        i = argv.index("--model")
        model = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    train, test, out = argv[1], argv[2], argv[3]
    tr, te = pd.read_csv(train), pd.read_csv(test)
    pd.DataFrame({"row_id": te["row_id"], "target_sonnet_score": np.round(fit_predict(tr, te, model), 4)}).to_csv(out, index=False)
    print(f"wrote {out} ({model})")


if __name__ == "__main__":
    main(sys.argv)
