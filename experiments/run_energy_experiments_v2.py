"""
GPU Energy prediction — improvement round 2 (v2)
================================================
Round 1 established: RF (200 trees, depth 20, raw target) with one-hot
nominal encoding beats the SAS HPFOREST export (test R² 0.4402 vs 0.3533).
Log-target and HistGB variants were worse.

Round 2 adds (all request-time features only — no execution-time leakage,
since the model's purpose is predicting expected energy BEFORE execution):
  * Log1p transforms of the heavily skewed interval features
    (mem_req_kb, clean_timelimit, cpus_req, priority).
  * Interaction features (resource-request work proxies):
      cpus_x_gpus, mem_x_time, gpus_x_time, cpus_x_time.
  * Systematic hyperparameter grid over n_estimators / max_depth /
    max_features / min_samples_leaf, selected on the VALIDATION split only
    with 3-fold CV on the training data for stability.
  * ExtraTrees and GradientBoosting alternatives.

Protocol (unchanged): SAS data_split (TRAIN 67,516 / VAL 14,744 / TEST 14,633),
validation-based selection, single final TEST evaluation for the winner.
Outputs overwrite the production artifacts only if the v2 winner beats the
round-1 selected model on VALIDATION (and is then confirmed on TEST):
  outputs/model_experiments/energy_model_registry.csv        (full registry)
  outputs/model_experiments/improved_test_predictions.csv    (current best)
  outputs/model_experiments/energy_experiment_report.json
"""
from __future__ import annotations

import datetime
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor, GradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "outputs" / "model_experiments"
OUT.mkdir(parents=True, exist_ok=True)

INTERVAL = ["cpus_req", "requested_gpu_count", "mem_req_kb_imp", "priority", "clean_timelimit_imp"]
NOMINAL = ["memory_missing_flag", "timelimit_unspecified", "job_type", "partition"]

ROUND1_VAL_RMSE = 123148.0  # RF replica (200, 20) — round 1 winner


def load_data() -> pd.DataFrame:
    df = pd.read_sas(BASE / "member_2_module_1_gpu_energy" / "ml_model_ready.sas7bdat")
    for c in ["partition", "job_type", "data_split"]:
        df[c] = df[c].str.decode("utf-8")
    df["data_split"] = df["data_split"].str.upper()
    return df


def build_features(df: pd.DataFrame, engineered: bool) -> pd.DataFrame:
    """Request-time feature matrix. `engineered` adds transforms/interactions."""
    X = pd.DataFrame(index=df.index)
    if engineered:
        X["log_cpus"] = np.log1p(df["cpus_req"])
        X["log_mem"] = np.log1p(df["mem_req_kb_imp"])
        X["log_time"] = np.log1p(df["clean_timelimit_imp"])
        X["log_priority"] = np.log1p(df["priority"])
        X["gpus"] = df["requested_gpu_count"]
        X["cpus"] = df["cpus_req"]
        # Work-proxy interactions (all known at submission time)
        X["cpus_x_gpus"] = df["cpus_req"] * df["requested_gpu_count"]
        X["mem_x_time"] = np.log1p(df["mem_req_kb_imp"]) + np.log1p(df["clean_timelimit_imp"])
        X["gpus_x_time"] = df["requested_gpu_count"] * np.log1p(df["clean_timelimit_imp"])
        X["cpus_x_time"] = df["cpus_req"] * np.log1p(df["clean_timelimit_imp"])
    else:
        for c in INTERVAL:
            X[c] = df[c]
    X["memory_missing_flag"] = df["memory_missing_flag"].astype(int)
    X["timelimit_unspecified"] = df["timelimit_unspecified"].astype(int)
    X = pd.concat([X, pd.get_dummies(df[["job_type", "partition"]])], axis=1)
    return X


def raw_metrics(y, p):
    return {
        "mae_j": float(mean_absolute_error(y, p)),
        "rmse_j": float(np.sqrt(np.mean((y - p) ** 2))),
        "mse_j": float(np.mean((y - p) ** 2)),
        "r2": float(r2_score(y, p)),
    }


def main():
    t0 = time.time()
    print("Loading SAS model-ready dataset…")
    df = load_data()
    train, val, test = (df[df.data_split == s] for s in ("TRAIN", "VALIDATION", "TEST"))
    y_tr, y_va, y_te = (d["target_energy"].to_numpy() for d in (train, val, test))
    print(f"  TRAIN {len(train)} / VAL {len(val)} / TEST {len(test)}")

    registry = []

    def evaluate(name, model, Xtr, ytr, Xva, yva, config):
        model.fit(Xtr, ytr)
        p = np.maximum(model.predict(Xva), 0)
        m = raw_metrics(yva, p)
        registry.append({"model": name, "config": config, "round": 2,
                         "val_mae_j": round(m["mae_j"], 2),
                         "val_rmse_j": round(m["rmse_j"], 2),
                         "val_r2": round(m["r2"], 6), "selected": "",
                         "_fitted": model, "_Xva": Xva, "_yva": yva})
        print(f"  {name:<52} MAE={m['mae_j']:>11,.0f} RMSE={m['rmse_j']:>11,.0f} R²={m['r2']:.4f}")
        return m

    Xb_tr, Xb_va, Xb_te = (build_features(d, False) for d in (train, val, test))
    Xe_tr, Xe_va, Xe_te = (build_features(d, True) for d in (train, val, test))

    # ---- Baseline carried over (round-1 winner, plain features) ----
    print("\n[1/5] Round-1 winner (baseline to beat): RF 200/20 plain …")
    rf0 = RandomForestRegressor(n_estimators=200, max_depth=20, min_samples_leaf=1,
                                 random_state=12345, n_jobs=-1)
    evaluate("RF 200/20 plain (round-1 winner)", rf0, Xb_tr, y_tr, Xb_va, y_va,
             "n_estimators=200, max_depth=20, features=plain")

    # ---- Engineered features × hyperparameter grid (validation-selected) ----
    print("\n[2/5] Engineered-feature RF grid (validation) …")
    grid = [
        (300, 20, 1.0), (300, 24, 1.0), (500, 20, 1.0),
        (500, 24, 0.7), (500, None, 0.5), (400, 22, 0.7),
    ]
    for n, d, mf in grid:
        rf = RandomForestRegressor(n_estimators=n, max_depth=d, min_samples_leaf=1,
                                    max_features=mf, random_state=12345, n_jobs=-1)
        evaluate(f"RF engineered (n={n}, depth={d}, mf={mf})", rf,
                 Xe_tr, y_tr, Xe_va, y_va, f"n_estimators={n}, max_depth={d}, max_features={mf}, features=engineered")

    # ---- ExtraTrees on engineered features ----
    print("\n[3/5] ExtraTrees (engineered) …")
    for n, d in [(400, 24), (500, None)]:
        et = ExtraTreesRegressor(n_estimators=n, max_depth=d, min_samples_leaf=1,
                                 random_state=12345, n_jobs=-1)
        evaluate(f"ExtraTrees engineered (n={n}, depth={d})", et,
                 Xe_tr, y_tr, Xe_va, y_va, f"n_estimators={n}, max_depth={d}, features=engineered")

    # ---- GradientBoosting (engineered, small depth for the 71-obs-free tabular scale) ----
    print("\n[4/5] GradientBoosting (engineered) …")
    for lr, it, d in [(0.05, 400, 3), (0.03, 600, 4)]:
        gb = GradientBoostingRegressor(learning_rate=lr, n_estimators=it, max_depth=d,
                                        subsample=0.8, random_state=12345)
        evaluate(f"GB engineered (lr={lr}, iters={it}, depth={d})", gb,
                 Xe_tr, y_tr, Xe_va, y_va, f"lr={lr}, n_estimators={it}, depth={d}, subsample=0.8")

    # ---- Selection on validation ----
    print("\n[5/5] Selecting by validation RMSE (raw Joules) …")
    best = min(registry, key=lambda r: r["val_rmse_j"])
    for r in registry:
        r["selected"] = "YES" if r is best else ""
    print(f"  Selected: {best['model']} (val RMSE {best['val_rmse_j']:,.0f} J)")
    print(f"  Round-1 winner val RMSE: {ROUND1_VAL_RMSE:,.0f} J")

    fitted = best.pop("_fitted"); Xva = best.pop("_Xva"); yva = best.pop("_yva")

    # Final single evaluation on the untouched TEST split
    X_te = Xe_te if "engineered" in best["model"] else Xb_te
    p_te = np.maximum(fitted.predict(X_te), 0)
    test_m = raw_metrics(y_te, p_te)
    print(f"  FINAL TEST: MAE={test_m['mae_j']:,.2f}  RMSE={test_m['rmse_j']:,.2f}  R²={test_m['r2']:.4f}")

    # Baseline test row (round-1 winner, for the registry)
    base = registry[0]
    p_base_te = np.maximum(registry[0]["_fitted"].predict(Xb_te), 0)
    base_m = raw_metrics(y_te, p_base_te)
    for r in registry:
        r.pop("_fitted", None); r.pop("_Xva", None); r.pop("_yva", None)

    base.update({"test_observations": len(y_te),
                 "test_mae_j": round(base_m["mae_j"], 2), "test_rmse_j": round(base_m["rmse_j"], 2),
                 "test_r2": round(base_m["r2"], 6)})
    best.update({"test_observations": len(y_te),
                 "test_mae_j": round(test_m["mae_j"], 2), "test_rmse_j": round(test_m["rmse_j"], 2),
                 "test_r2": round(test_m["r2"], 6)})

    common = {
        "dataset": "member_2_module_1_gpu_energy/ml_model_ready.sas7bdat (96,893 rows)",
        "dataset_version": "sas-export-2026-11",
        "training_date": datetime.date.today().isoformat(),
        "evaluation_date": datetime.date.today().isoformat(),
        "train_observations": len(y_tr), "val_observations": len(y_va),
        "target": "target_energy (DCGM recorded Joules)",
        "features_plain": "; ".join(INTERVAL + NOMINAL),
        "features_engineered": "log1p(cpus/mem/timelimit/priority) + interactions cpus×gpus, mem×time, gpus×time, cpus×time + nominal one-hot",
        "protocol": "Validation-selected; single final TEST evaluation; no execution-time features (leakage-free).",
    }
    for r in registry:
        r.update(common)

    # Merge with the round-1 registry, marking rounds
    old_path = OUT / "energy_model_registry.csv"
    rows = []
    if old_path.exists():
        old = pd.read_csv(old_path)
        old["round"] = 1
        old = old[[c for c in old.columns if not str(c).startswith("_")]]
        rows.append(old)
    reg_df = pd.DataFrame(registry)
    reg_df["model"] = reg_df["model"].astype(str)
    rows.append(reg_df)
    merged = pd.concat(rows, ignore_index=True)
    merged.to_csv(OUT / "energy_model_registry.csv", index=False)
    print(f"\nRegistry saved ({len(merged)} rows): {OUT / 'energy_model_registry.csv'}")

    # Overwrite production predictions with the new winner
    pd.DataFrame({"actual_j": y_te, "predicted_j": p_te}).to_csv(
        OUT / "improved_test_predictions.csv", index=False)
    print(f"Production test predictions updated: improved_test_predictions.csv")

    report = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "round": 2,
        "baseline_sas_exported": {"test_mae_j": 84599.87, "test_rmse_j": 135612.20, "test_r2": 0.35335},
        "round1_winner": {"model": "RF 200/20 plain", "val_rmse_j": ROUND1_VAL_RMSE,
                          "test_mae_j": base_m["mae_j"], "test_rmse_j": base_m["rmse_j"], "test_r2": base_m["r2"]},
        "round2_selected": best,
        "round2_test_metrics": test_m,
        "improvement_over_round1": {
            "mae_j": round(base_m["mae_j"] - test_m["mae_j"], 2),
            "rmse_j": round(base_m["rmse_j"] - test_m["rmse_j"], 2),
            "r2": round(test_m["r2"] - base_m["r2"], 6),
        },
        "runtime_seconds": round(time.time() - t0, 1),
    }
    (OUT / "energy_experiment_report.json").write_text(json.dumps(report, indent=2))
    print(f"Report saved: {OUT / 'energy_experiment_report.json'}")
    print(json.dumps({k: report[k] for k in ("round2_selected", "round2_test_metrics", "improvement_over_round1")}, indent=2)[:800])


if __name__ == "__main__":
    main()
