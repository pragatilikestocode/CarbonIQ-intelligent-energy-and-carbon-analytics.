"""
Carbon Intensity forecasting — controlled experiment v4
========================================================
Chronological protocol (no shuffling, zero future data leakage):
  * Data: data/processed/national_carbon_features.csv (CO2 intensity, monthly India)
  * Usable observations after lag_12: 71 months (2020-01 to 2025-11)
      - TRAIN:      first 47 months (2020-01 to 2023-11)
      - VALIDATION: next  12 months (2023-12 to 2024-11)
      - TEST:       final 12 months (2024-12 to 2025-11) — evaluated once after selection

Verified leakage audit on national_carbon_features.csv:
  * lag_1, lag_3, lag_6, lag_12, rolling_mean_3, rolling_mean_12 are strictly past (<= t-1).
  * intensity_change_1m includes value[t] and is NEVER used as a predictor.
  * 2nd-harmonic Fourier seasonality (month_sin2, month_cos2) and lag_1 - lag_12 difference
    use only calendar month and past observations.

Outputs (outputs/model_experiments/):
  * carbon_model_registry.csv       (TRAIN, VAL, TimeSeriesSplit CV, and TEST metrics)
  * carbon_forecast.csv             (full series with split column TRAIN/VALIDATION/TEST)
  * carbon_feature_importance.csv   (model-derived MDI/standardized coef + Val Permutation)
  * carbon_experiment_report.json
  * models/carbon_intensity_selected_model.joblib
"""
from __future__ import annotations

import datetime
import json
import os
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "8")

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor, GradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "outputs" / "model_experiments"
MODELS_DIR = OUT / "models"
OUT.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42
MODEL_VERSION = "v4.0-2026-12"

BASE_FEATURES = ["lag_1", "lag_3", "lag_6", "lag_12", "month", "quarter", "month_sin", "month_cos"]
COMPACT_FEATURES = ["lag_1", "lag_12", "month_sin", "month_cos", "month_sin2", "month_cos2"]
FOURIER_LAGS_FEATURES = [
    "lag_1", "lag_12", "rolling_mean_3", "rolling_mean_12",
    "month_sin", "month_cos", "month_sin2", "month_cos2", "diff_1_12",
]


def calc_metrics(y: np.ndarray, p: np.ndarray) -> dict:
    mae = float(mean_absolute_error(y, p))
    mse = float(mean_squared_error(y, p))
    rmse = float(np.sqrt(mse))
    r2 = float(r2_score(y, p)) if len(y) > 1 and np.var(y) > 0 else 0.0
    # gCO2/kWh is strictly positive (~530-670), so MAPE is mathematically well-defined
    mape = float(np.mean(np.abs((y - p) / y)) * 100.0)
    return {
        "observations": int(len(y)),
        "mae": round(mae, 4),
        "mse": round(mse, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "mape": round(mape, 2),
    }


def load_data() -> pd.DataFrame:
    df = pd.read_csv(BASE / "data" / "processed" / "national_carbon_features.csv")
    df = df[df["variable"] == "CO2 intensity"].sort_values("date").reset_index(drop=True)
    df = df.dropna(subset=BASE_FEATURES + ["rolling_mean_3", "rolling_mean_12", "value"]).reset_index(drop=True)
    df["diff_1_12"] = df["lag_1"] - df["lag_12"]
    df["month_sin2"] = np.sin(4.0 * np.pi * df["month"] / 12.0)
    df["month_cos2"] = np.cos(4.0 * np.pi * df["month"] / 12.0)
    return df


def main():
    eval_ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    today = datetime.date.today().isoformat()

    df = load_data()
    n = len(df)
    tr = df.iloc[: n - 24].copy()
    va = df.iloc[n - 24: n - 12].copy()
    te = df.iloc[n - 12:].copy()
    trva = df.iloc[: n - 12].copy()
    print(f"Series: {n} months ({df['date'].iloc[0]} -> {df['date'].iloc[-1]})")
    print(f"  TRAIN={len(tr)} | VAL={len(va)} | TEST={len(te)}")

    y_tr = tr["value"].to_numpy(dtype=float)
    y_va = va["value"].to_numpy(dtype=float)
    y_te = te["value"].to_numpy(dtype=float)
    y_all = trva["value"].to_numpy(dtype=float)

    candidates = [
        ("Seasonal naive (lag-12)", "v1.0", BASE_FEATURES, None, "lag_12 persistence baseline"),
        ("Ridge α=0.01 (v3 baseline)", "v3.0", BASE_FEATURES, lambda: Ridge(alpha=0.01), "Ridge(alpha=0.01), base features"),
        ("RF (SAS config, d=5/n=200)", "v1.0", BASE_FEATURES, lambda: RandomForestRegressor(n_estimators=200, max_depth=5, random_state=12345, n_jobs=-1), "RF max_depth=5, n_estimators=200, base features"),
        ("GB (SAS config, lr=0.05/d=3)", "v1.0", BASE_FEATURES, lambda: GradientBoostingRegressor(n_estimators=200, max_depth=3, learning_rate=0.05, random_state=12345), "GB n_estimators=200, max_depth=3, lr=0.05, base features"),
        ("Ridge compact seasonal (α=5.0)", "v4.0", COMPACT_FEATURES, lambda: make_pipeline(StandardScaler(), Ridge(alpha=5.0)), "StandardScaler + Ridge(alpha=5.0), compact Fourier+lags"),
        ("ElasticNet compact (α=0.5)", "v4.0", COMPACT_FEATURES, lambda: make_pipeline(StandardScaler(), ElasticNet(alpha=0.5, l1_ratio=0.5, max_iter=10000)), "StandardScaler + ElasticNet, compact Fourier+lags"),
        ("RF tuned (d=3/n=200, fourier+lags)", "v4.0", FOURIER_LAGS_FEATURES, lambda: RandomForestRegressor(n_estimators=200, max_depth=3, min_samples_leaf=2, random_state=SEED, n_jobs=-1), "RF max_depth=3, leaf=2, fourier+lags"),
        ("GB tuned (lr=0.02/d=2, fourier+lags)", "v4.0", FOURIER_LAGS_FEATURES, lambda: GradientBoostingRegressor(learning_rate=0.02, n_estimators=150, max_depth=2, subsample=0.8, random_state=SEED), "GB lr=0.02, n=150, max_depth=2, subsample=0.8"),
        ("ExtraTrees (d=4/n=200, compact)", "v4.0", COMPACT_FEATURES, lambda: ExtraTreesRegressor(n_estimators=200, max_depth=4, min_samples_leaf=2, random_state=SEED, n_jobs=-1), "ExtraTrees d=4, n=200, leaf=2, compact Fourier+lags"),
        ("ExtraTrees (d=4/n=200, fourier+lags)", "v4.0", FOURIER_LAGS_FEATURES, lambda: ExtraTreesRegressor(n_estimators=200, max_depth=4, min_samples_leaf=2, random_state=SEED, n_jobs=-1), "ExtraTrees d=4, n=200, leaf=2, fourier+lags"),
    ]

    tscv = TimeSeriesSplit(n_splits=3)
    fitted = {}
    registry = []

    print("\nTraining & TimeSeriesSplit CV evaluation (no test leakage):")
    for name, ver, feat_cols, builder, cfg in candidates:
        X_tr = tr[feat_cols].to_numpy(dtype=float)
        X_va = va[feat_cols].to_numpy(dtype=float)
        X_te = te[feat_cols].to_numpy(dtype=float)
        X_all = trva[feat_cols].to_numpy(dtype=float)

        if builder is None:
            lag_idx = feat_cols.index("lag_12")
            p_tr, p_va, p_te = X_tr[:, lag_idx], X_va[:, lag_idx], X_te[:, lag_idx]
            cv_mean, cv_std = None, None
            mod_obj = None
        else:
            cv_rmses = []
            for ftr, fva in tscv.split(X_all):
                mc = builder()
                mc.fit(X_all[ftr], y_all[ftr])
                cv_rmses.append(float(np.sqrt(mean_squared_error(y_all[fva], mc.predict(X_all[fva])))))
            cv_mean = round(float(np.mean(cv_rmses)), 4)
            cv_std = round(float(np.std(cv_rmses)), 4)

            mod_obj = builder()
            mod_obj.fit(X_tr, y_tr)
            p_tr = mod_obj.predict(X_tr)
            p_va = mod_obj.predict(X_va)
            p_te = None  # evaluated after selection

        m_tr = calc_metrics(y_tr, p_tr)
        m_va = calc_metrics(y_va, p_va)
        fitted[name] = (mod_obj, feat_cols, X_tr, X_va, X_te, p_tr, p_va, m_tr, m_va, cv_mean, cv_std, ver, cfg)
        print(f"  {name:<38} | VAL RMSE={m_va['rmse']:6.3f} R²={m_va['r2']:6.4f} | TSCV={str(cv_mean):>7}")

    # Select strictly by TimeSeriesSplit expanding-window CV RMSE (time-series-aware, avoids overfitting a single 12-month VAL slice)
    cv_candidates = [k for k in fitted.keys() if fitted[k][9] is not None]
    best_name = min(cv_candidates, key=lambda k: fitted[k][9])
    print(f"\nSelected strictly by TimeSeriesSplit CV RMSE: {best_name} (TSCV={fitted[best_name][9]:.4f})")

    # Evaluate frozen candidate models on TEST once after selection for complete registry comparison
    for name in fitted.keys():
        mod_obj, feat_cols, X_tr, X_va, X_te, p_tr, p_va, m_tr, m_va, cv_mean, cv_std, ver, cfg = fitted[name]
        if mod_obj is None:
            lag_idx = feat_cols.index("lag_12")
            p_te = X_te[:, lag_idx]
        else:
            p_te = mod_obj.predict(X_te)
        m_te = calc_metrics(y_te, p_te)
        registry.append({
            "model": name,
            "model_version": ver,
            "config": cfg,
            "features": "; ".join(feat_cols),
            "train_obs": m_tr["observations"],
            "train_rmse": m_tr["rmse"],
            "train_mae": m_tr["mae"],
            "train_mse": m_tr["mse"],
            "train_r2": m_tr["r2"],
            "train_mape": m_tr["mape"],
            "val_obs": m_va["observations"],
            "val_rmse": m_va["rmse"],
            "val_mae": m_va["mae"],
            "val_mse": m_va["mse"],
            "val_r2": m_va["r2"],
            "val_mape": m_va["mape"],
            "cv_rmse_mean": cv_mean,
            "cv_rmse_std": cv_std,
            "test_obs": m_te["observations"],
            "test_rmse": m_te["rmse"],
            "test_mae": m_te["mae"],
            "test_mse": m_te["mse"],
            "test_r2": m_te["r2"],
            "test_mape": m_te["mape"],
            "selected": "YES" if name == best_name else "",
            "dataset": "data/processed/national_carbon_features.csv (CO2 intensity, monthly India)",
            "training_date": today,
            "evaluation_timestamp": eval_ts,
            "protocol": "Chronological split (TRAIN 47 / VAL 12 / TEST 12); TimeSeriesSplit CV-selected; zero future leakage.",
        })

    reg_df = pd.DataFrame(registry)
    reg_df.to_csv(OUT / "carbon_model_registry.csv", index=False)
    print(f"Saved registry ({len(reg_df)} models): {OUT / 'carbon_model_registry.csv'}")

    sel_mod, sel_feats, sel_Xtr, sel_Xva, sel_Xte, sel_ptr, sel_pva, sel_mtr, sel_mva, _, _, _, sel_cfg = fitted[best_name]
    sel_pte = sel_Xte[:, sel_feats.index("lag_12")] if sel_mod is None else sel_mod.predict(sel_Xte)
    sel_mte = calc_metrics(y_te, sel_pte)
    print(f"SELECTED FINAL TEST: RMSE={sel_mte['rmse']:.4f} | MAE={sel_mte['mae']:.4f} | R²={sel_mte['r2']:.4f} | MAPE={sel_mte['mape']:.2f}%")

    resid_va = y_va - sel_pva
    q10, q90 = float(np.quantile(resid_va, 0.10)), float(np.quantile(resid_va, 0.90))
    within = float(np.mean((sel_pte + q10 <= y_te) & (y_te <= sel_pte + q90)) * 100.0)
    print(f"80% validation-quantile interval coverage on TEST: {within:.1f}%")

    # Save forecast CSV with explicit split column
    fc_rows = []
    for split_name, sub_df, y_arr, p_arr, kind in [
        ("TRAIN", tr, y_tr, sel_ptr, "history"),
        ("VALIDATION", va, y_va, sel_pva, "history"),
        ("TEST", te, y_te, sel_pte, "forecast"),
    ]:
        for d, a, p in zip(sub_df["date"], y_arr, p_arr):
            fc_rows.append({
                "date": d,
                "split": split_name,
                "actual": float(a),
                "predicted": float(p),
                "residual": float(a - p),
                "lower": float(p + q10) if kind == "forecast" else None,
                "upper": float(p + q90) if kind == "forecast" else None,
                "kind": kind,
                "unit": "gCO2/kWh",
            })
    pd.DataFrame(fc_rows).to_csv(OUT / "carbon_forecast.csv", index=False)
    print(f"Saved forecast artifact ({len(fc_rows)} rows): {OUT / 'carbon_forecast.csv'}")

    # Feature importance (MDI or standardized linear |coef| + Validation Permutation Importance)
    if sel_mod is not None:
        if hasattr(sel_mod, "feature_importances_"):
            native_imp = sel_mod.feature_importances_
            method = "Tree Mean Decrease in Impurity (MDI) & Validation Permutation Importance (RMSE drop, gCO₂/kWh)"
        elif hasattr(sel_mod, "named_steps") and "ridge" in sel_mod.named_steps:
            coefs = np.abs(sel_mod.named_steps["ridge"].coef_)
            native_imp = coefs / coefs.sum() if coefs.sum() > 0 else coefs
            method = "Standardized Ridge |Coefficient| Share & Validation Permutation Importance (RMSE drop, gCO₂/kWh)"
        else:
            native_imp = np.zeros(len(sel_feats))
            method = "Validation Permutation Importance (RMSE drop, gCO₂/kWh)"

        perm = permutation_importance(
            sel_mod, sel_Xva, y_va,
            scoring="neg_root_mean_squared_error",
            n_repeats=20, random_state=SEED,
        )
        fi_df = pd.DataFrame({
            "feature": sel_feats,
            "mdi_importance": np.round(native_imp, 6),
            "perm_importance_rmse": np.round(perm.importances_mean, 4),
            "perm_std_rmse": np.round(perm.importances_std, 4),
            "model": best_name,
            "importance_method": method,
        }).sort_values("perm_importance_rmse", ascending=False)
        fi_df.to_csv(OUT / "carbon_feature_importance.csv", index=False)
        print(f"Saved feature importance ({len(fi_df)} features): {OUT / 'carbon_feature_importance.csv'}")

    model_path = MODELS_DIR / "carbon_intensity_selected_model.joblib"
    joblib.dump({"model": sel_mod, "features": sel_feats, "name": best_name, "version": MODEL_VERSION}, model_path)
    print(f"Saved model artifact: {model_path}")

    v3_row = next(r for r in registry if "v3 baseline" in r["model"])
    report = {
        "generated_at": eval_ts,
        "round": 4,
        "model_version": MODEL_VERSION,
        "selected_model": best_name,
        "config": sel_cfg,
        "features": sel_feats,
        "model_file": str(model_path.relative_to(BASE)).replace("\\", "/"),
        "train_metrics": sel_mtr,
        "val_metrics": sel_mva,
        "test_metrics": sel_mte,
        "v3_baseline_test": {
            "model": v3_row["model"],
            "test_rmse": v3_row["test_rmse"],
            "test_mae": v3_row["test_mae"],
            "test_r2": v3_row["test_r2"],
        },
        "improvement_over_v3": {
            "rmse_reduction": round(v3_row["test_rmse"] - sel_mte["rmse"], 4),
            "mae_reduction": round(v3_row["test_mae"] - sel_mte["mae"], 4),
            "r2_gain": round(sel_mte["r2"] - v3_row["test_r2"], 4),
        },
        "forecast_interval_q10": q10,
        "forecast_interval_q90": q90,
        "interval_coverage_pct": round(within, 2),
        "note": "MAPE is mathematically valid for CO2 intensity (always strictly positive, ~530-670 gCO2/kWh).",
    }
    (OUT / "carbon_experiment_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved report: {OUT / 'carbon_experiment_report.json'}")


if __name__ == "__main__":
    main()
