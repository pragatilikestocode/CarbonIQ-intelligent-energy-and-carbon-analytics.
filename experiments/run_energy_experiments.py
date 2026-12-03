"""
Controlled ML experiments — GPU Energy prediction (Module 1 / Member 2)
======================================================================
Protocol:
  * Data:   member_2 ml_model_ready.sas7bdat (96,893 rows, SAS-prepared features).
  * Splits: the original SAS data_split column (TRAIN 67,516 / VALIDATION 14,744 /
            TEST 14,633). The TEST split is evaluated exactly once, at the end,
            for the selected model. All tuning decisions use VALIDATION only.
  * Baseline: replication of the SAS PROC HPFOREST configuration
            (200 trees, maxdepth 20, leafsize 1) in sklearn to verify parity.
  * Experiments: log1p-target Random Forest variants, Histogram Gradient
            Boosting, and a tuned Random Forest — all evaluated on the
            VALIDATION split with metrics computed on the RAW energy scale
            (Joules) so numbers are directly comparable with the SAS baseline.
Outputs (outputs/model_experiments/):
  * energy_model_registry.csv — every model, val + test metrics, config, timestamps
  * improved_test_predictions.csv — actual vs predicted for the selected model
  * energy_experiment_report.json — human-readable summary
"""
from __future__ import annotations

import datetime
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "outputs" / "model_experiments"
OUT.mkdir(parents=True, exist_ok=True)

INTERVAL_FEATURES = ["cpus_req", "requested_gpu_count", "mem_req_kb_imp",
                     "priority", "clean_timelimit_imp"]
NOMINAL_FEATURES = ["memory_missing_flag", "timelimit_unspecified", "job_type", "partition"]
ALL_FEATURES = INTERVAL_FEATURES + NOMINAL_FEATURES


def load_data() -> pd.DataFrame:
    df = pd.read_sas(BASE / "member_2_module_1_gpu_energy" / "ml_model_ready.sas7bdat")
    for c in ["partition", "job_type", "data_split"]:
        df[c] = df[c].str.decode("utf-8")
    df["data_split"] = df["data_split"].str.upper()
    return df


def prepare_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """One-hot encode nominal features (sklearn equivalent of SAS level=nominal)."""
    X = df[INTERVAL_FEATURES].copy()
    X["memory_missing_flag"] = df["memory_missing_flag"].astype(int)
    X["timelimit_unspecified"] = df["timelimit_unspecified"].astype(int)
    X = pd.concat([X, pd.get_dummies(df[["job_type", "partition"]], drop_first=False)], axis=1)
    return X


def raw_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    return {
        "mae_j": float(mean_absolute_error(y_true, y_pred)),
        "rmse_j": rmse,
        "r2": float(r2_score(y_true, y_pred)),
    }


def main():
    t0 = time.time()
    print("Loading SAS model-ready dataset…")
    df = load_data()
    print(f"  rows={len(df)}  splits={df['data_split'].value_counts().to_dict()}")

    train = df[df.data_split == "TRAIN"]
    val = df[df.data_split == "VALIDATION"]
    test = df[df.data_split == "TEST"]

    X_train, y_train = prepare_matrix(train), train["target_energy"].to_numpy()
    X_val, y_val = prepare_matrix(val), val["target_energy"].to_numpy()
    X_test, y_test = prepare_matrix(test), test["target_energy"].to_numpy()

    registry = []

    def record(name, model, transform, config, fitted_model=None):
        pred = fitted_model.predict(X_val)
        if transform == "log1p":
            pred = np.expm1(pred)
        pred = np.maximum(pred, 0)
        m = raw_metrics(y_val, pred)
        registry.append({
            "model": name,
            "target_transform": transform,
            "config": config,
            "val_observations": len(y_val),
            "val_mae_j": round(m["mae_j"], 2),
            "val_rmse_j": round(m["rmse_j"], 2),
            "val_r2": round(m["r2"], 6),
            "selected": "",
            **({"_fitted": fitted_model, "_transform": transform} if fitted_model else {}),
        })
        print(f"  {name:<38} MAE={m['mae_j']:>12,.0f}  RMSE={m['rmse_j']:>12,.0f}  R²={m['r2']:.4f}")
        return m

    # ------------------------------------------------------------------
    # Baseline replication: SAS HPFOREST (200 trees, depth 20, leafsize 1)
    # ------------------------------------------------------------------
    print("\n[1/4] Baseline replication (SAS HPFOREST config)…")
    base = RandomForestRegressor(
        n_estimators=200, max_depth=20, min_samples_leaf=1,
        random_state=12345, n_jobs=-1,
    )
    base.fit(X_train, y_train)
    record("SAS HPFOREST replica (baseline)", base, "none",
           "n_estimators=200, max_depth=20, min_samples_leaf=1, seed=12345", base)
    # Parity check against the exported SAS test metrics
    base_test = raw_metrics(y_test, base.predict(X_test))
    print(f"  TEST (parity check): MAE={base_test['mae_j']:,.0f} RMSE={base_test['rmse_j']:,.0f} R²={base_test['r2']:.4f}")
    print("  SAS exported TEST:  MAE=84,599.87 RMSE=135,612.20 R²=0.3533")

    # ------------------------------------------------------------------
    # Experiment group: log1p-target Random Forests
    # ------------------------------------------------------------------
    print("\n[2/4] Log-target Random Forest grid (validation tuning)…")
    y_train_log = np.log1p(y_train)
    best_log = None
    for n_est, depth in [(200, 20), (400, 20), (400, None), (300, 24)]:
        rf = RandomForestRegressor(
            n_estimators=n_est, max_depth=depth, min_samples_leaf=1,
            random_state=12345, n_jobs=-1,
        )
        rf.fit(X_train, y_train_log)
        m = record(f"RF log1p-target (n={n_est}, depth={depth})", rf, "log1p",
                   f"n_estimators={n_est}, max_depth={depth}", rf)
        if best_log is None or m["rmse_j"] < best_log[1]:
            best_log = (f"RF log1p-target (n={n_est}, depth={depth})", m["rmse_j"], rf)

    # ------------------------------------------------------------------
    # Experiment group: Histogram Gradient Boosting (raw + log)
    # ------------------------------------------------------------------
    print("\n[3/4] Histogram Gradient Boosting (validation tuning)…")
    for lr, iters in [(0.05, 500), (0.1, 300)]:
        hgb = HistGradientBoostingRegressor(
            learning_rate=lr, max_iter=iters, max_depth=None,
            early_stopping=True, validation_fraction=0.1, random_state=12345,
        )
        hgb.fit(X_train, y_train)
        record(f"HistGB raw-target (lr={lr}, iters={iters})", hgb, "none",
               f"learning_rate={lr}, max_iter={iters}", hgb)

        hgb2 = HistGradientBoostingRegressor(
            learning_rate=lr, max_iter=iters, max_depth=None,
            early_stopping=True, validation_fraction=0.1, random_state=12345,
        )
        hgb2.fit(X_train, y_train_log)
        record(f"HistGB log1p-target (lr={lr}, iters={iters})", hgb2, "log1p",
               f"learning_rate={lr}, max_iter={iters}", hgb2)

    # ------------------------------------------------------------------
    # Selection: lowest validation RMSE (raw scale)
    # ------------------------------------------------------------------
    print("\n[4/4] Selecting best model by validation RMSE (raw Joules)…")
    candidates = [r for r in registry if r["val_rmse_j"] > 0]
    best = min(candidates, key=lambda r: r["val_rmse_j"])
    for r in registry:
        r["selected"] = "YES" if r is best else ""

    fitted = best.pop("_fitted")
    transform = best.pop("_transform")
    for r in registry:
        r.pop("_fitted", None)
        r.pop("_transform", None)

    print(f"  Selected: {best['model']}  (val RMSE {best['val_rmse_j']:,.0f} J)")

    # Single final evaluation on the untouched TEST split
    pred_test = fitted.predict(X_test)
    if transform == "log1p":
        pred_test = np.expm1(pred_test)
    pred_test = np.maximum(pred_test, 0)
    test_m = raw_metrics(y_test, pred_test)
    print(f"  FINAL TEST:  MAE={test_m['mae_j']:,.2f}  RMSE={test_m['rmse_j']:,.2f}  R²={test_m['r2']:.4f}")

    # Baseline test row (already computed)
    base_reg = registry[0]
    base_reg.update({
        "test_observations": len(y_test),
        "test_mae_j": round(base_test["mae_j"], 2),
        "test_rmse_j": round(base_test["rmse_j"], 2),
        "test_r2": round(base_test["r2"], 6),
    })
    best.update({
        "test_observations": len(y_test),
        "test_mae_j": round(test_m["mae_j"], 2),
        "test_rmse_j": round(test_m["rmse_j"], 2),
        "test_r2": round(test_m["r2"], 6),
    })

    common = {
        "dataset": "member_2_module_1_gpu_energy/ml_model_ready.sas7bdat (96,893 rows)",
        "dataset_version": "sas-export-2026-11",
        "training_date": datetime.date.today().isoformat(),
        "evaluation_date": datetime.date.today().isoformat(),
        "train_observations": len(y_train),
        "features": ALL_FEATURES,
    }
    for r in registry:
        r.update(common)

    reg_df = pd.DataFrame([
        {k: v for k, v in r.items() if k not in ("_fitted", "_transform")}
        for r in registry
    ])
    reg_df.to_csv(OUT / "energy_model_registry.csv", index=False)
    print(f"\nRegistry saved: {OUT / 'energy_model_registry.csv'}")

    pd.DataFrame({
        "actual_j": y_test,
        "predicted_j": pred_test,
    }).to_csv(OUT / "improved_test_predictions.csv", index=False)
    print(f"Test predictions saved: {OUT / 'improved_test_predictions.csv'}")

    report = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "baseline_sas_exported": {"test_mae_j": 84599.87, "test_rmse_j": 135612.20, "test_r2": 0.35335},
        "baseline_replicated": base_test,
        "selected_model": best,
        "test_metrics": test_m,
        "protocol": (
            "Tuning on VALIDATION only; single final evaluation on TEST. "
            "Metrics on raw Joules scale for comparability."
        ),
        "runtime_seconds": round(time.time() - t0, 1),
    }
    (OUT / "energy_experiment_report.json").write_text(json.dumps(report, indent=2))
    print(f"Report saved: {OUT / 'energy_experiment_report.json'}")


if __name__ == "__main__":
    main()
