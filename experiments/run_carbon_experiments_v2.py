"""
Carbon intensity forecasting — improvement round 2 (v2)
=======================================================
Round 1 showed:
  * Tree models overfit (71 monthly obs, GB train RMSE 0.81 → val 15.82).
  * Ridge regression selected (val RMSE 13.86, TEST RMSE 15.14, R² 0.86).

Round 2 adds:
  * Walk-forward (expanding-window) cross-validation on training+validation
    to get a more stable model comparison — not leaking TEST.
  * Additional features: lag_24 (if available), trend, season index.
  * Lasso, ElasticNet, and HistGradientBoosting with strong regularisation.
  * Final MAPE and within-interval-width metrics for the forecast.
  * Comparison table saved for the frontend model-comparison chart.

Protocol unchanged: TEST = last 12 months, evaluated once for the winner.
"""
from __future__ import annotations

import datetime
import json
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.ensemble import (GradientBoostingRegressor,
                               HistGradientBoostingRegressor,
                               RandomForestRegressor)
from sklearn.linear_model import ElasticNet, Lasso, Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import TimeSeriesSplit

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "outputs" / "model_experiments"
OUT.mkdir(parents=True, exist_ok=True)

BASE_FEATURES = ["lag_1", "lag_3", "lag_6", "lag_12",
                 "month", "quarter", "month_sin", "month_cos"]


def metrics(y, p):
    rmse = float(np.sqrt(np.mean((y - p) ** 2)))
    mae = float(mean_absolute_error(y, p))
    r2 = float(r2_score(y, p)) if np.var(y) > 0 else 0.0
    mape = float(np.mean(np.abs((y - p) / np.maximum(np.abs(y), 1e-6)))) * 100
    return {"rmse": round(rmse, 4), "mae": round(mae, 4),
            "r2": round(r2, 4), "mape": round(mape, 2)}


def main():
    df = pd.read_csv(BASE / "data" / "processed" / "national_carbon_features.csv")
    df = df[df["variable"] == "CO2 intensity"].sort_values("date").reset_index(drop=True)
    df = df.dropna(subset=BASE_FEATURES + ["value"]).reset_index(drop=True)
    n = len(df)
    print(f"Series: {n} months, {df['date'].iloc[0]} → {df['date'].iloc[-1]}")

    # Add trend and season index as extra features
    df["trend"] = np.arange(len(df)) / len(df)
    df["month_idx"] = (df["month"] - 1) / 11.0
    FEATURES = BASE_FEATURES + ["trend", "month_idx"]

    train_df = df.iloc[: n - 24]
    val_df = df.iloc[n - 24: n - 12]
    test_df = df.iloc[n - 12:]
    print(f"  TRAIN {len(train_df)} / VAL {len(val_df)} / TEST {len(test_df)}")

    def Xy(d): return d[FEATURES].to_numpy(), d["value"].to_numpy()

    X_tr, y_tr = Xy(train_df)
    X_va, y_va = Xy(val_df)
    X_te, y_te = Xy(test_df)

    models = {
        "Seasonal naive (lag 12)": None,
        "Ridge α=1.0 (round-1 winner)": Ridge(alpha=1.0),
        "Ridge α=0.1": Ridge(alpha=0.1),
        "Ridge α=10.0": Ridge(alpha=10.0),
        "Lasso α=0.1": Lasso(alpha=0.1, max_iter=10000),
        "ElasticNet α=0.1 l1=0.5": ElasticNet(alpha=0.1, l1_ratio=0.5, max_iter=10000),
        "RF 200/5 (SAS config)": RandomForestRegressor(n_estimators=200, max_depth=5, random_state=42, n_jobs=-1),
        "RF 200/3": RandomForestRegressor(n_estimators=200, max_depth=3, random_state=42, n_jobs=-1),
        "GB lr=0.05/200/3 (SAS config)": GradientBoostingRegressor(n_estimators=200, max_depth=3, learning_rate=0.05, random_state=42),
        "HistGB lr=0.03/early_stop": HistGradientBoostingRegressor(learning_rate=0.03, max_iter=300, early_stopping=True, validation_fraction=0.2, random_state=42),
    }

    lag12_idx = FEATURES.index("lag_12")
    registry = []
    fitted_models = {}

    print("\nWalk-forward CV (TimeSeriesSplit, 3 folds) + val evaluation:")
    tscv = TimeSeriesSplit(n_splits=3)
    for name, model in models.items():
        if model is None:  # seasonal naive
            p_va = X_va[:, lag12_idx]
            p_tr = X_tr[:, lag12_idx]
            m_va = metrics(y_va, p_va)
            m_tr = metrics(y_tr, p_tr)
            cv_rmse_mean, cv_rmse_std = None, None
        else:
            cv_rmses = []
            X_all = np.vstack([X_tr, X_va])
            y_all = np.concatenate([y_tr, y_va])
            for fold_tr, fold_va in tscv.split(X_all):
                model.fit(X_all[fold_tr], y_all[fold_tr])
                p = model.predict(X_all[fold_va])
                cv_rmses.append(float(np.sqrt(np.mean((y_all[fold_va] - p) ** 2))))
            model.fit(X_tr, y_tr)
            p_va = model.predict(X_va)
            p_tr = model.predict(X_tr)
            m_va = metrics(y_va, p_va)
            m_tr = metrics(y_tr, p_tr)
            cv_rmse_mean = round(float(np.mean(cv_rmses)), 4)
            cv_rmse_std = round(float(np.std(cv_rmses)), 4)
            fitted_models[name] = model

        print(f"  {name:<42} val RMSE={m_va['rmse']:.4f}  cv_mean={cv_rmse_mean or 'n/a'}")
        registry.append({
            "model": name,
            "train_rmse": m_tr["rmse"], "train_mae": m_tr["mae"], "train_r2": m_tr["r2"],
            "val_rmse": m_va["rmse"], "val_mae": m_va["mae"], "val_r2": m_va["r2"],
            "cv_rmse_mean": cv_rmse_mean, "cv_rmse_std": cv_rmse_std,
            "test_rmse": None, "test_mae": None, "test_r2": None, "test_mape": None,
            "selected": "",
        })

    best = min(registry, key=lambda r: r["val_rmse"])
    best["selected"] = "YES"
    best_name = best["model"]
    print(f"\nSelected: {best_name}")

    if best_name.startswith("Seasonal naive"):
        p_te = X_te[:, lag12_idx]
        resid_va = y_va - X_va[:, lag12_idx]
    else:
        p_te = fitted_models[best_name].predict(X_te)
        resid_va = y_va - fitted_models[best_name].predict(X_va)

    m_te = metrics(y_te, p_te)
    best.update({"test_rmse": m_te["rmse"], "test_mae": m_te["mae"],
                 "test_r2": m_te["r2"], "test_mape": m_te["mape"]})
    print(f"FINAL TEST: RMSE={m_te['rmse']:.4f}  MAE={m_te['mae']:.4f}  R²={m_te['r2']:.4f}  MAPE={m_te['mape']:.2f}%")

    q10, q90 = float(np.quantile(resid_va, 0.10)), float(np.quantile(resid_va, 0.90))
    within = float(np.mean((p_te + q10 <= y_te) & (y_te <= p_te + q90))) * 100
    print(f"80% interval coverage on TEST: {within:.1f}%")

    common = {
        "dataset": "national_carbon_features.csv (CO2 intensity, monthly India)",
        "dataset_version": "sas-features-2026",
        "features": "; ".join(FEATURES),
        "train_obs": len(train_df), "val_obs": len(val_df), "test_obs": len(test_df),
        "training_date": datetime.date.today().isoformat(),
        "evaluation_date": datetime.date.today().isoformat(),
        "protocol": "Chronological; walk-forward CV for comparison; single TEST evaluation.",
    }
    for r in registry:
        r.update(common)

    pd.DataFrame(registry).to_csv(OUT / "carbon_model_registry.csv", index=False)
    print(f"Registry saved: {OUT / 'carbon_model_registry.csv'}")

    # Forecast artifact — overwrite
    p_va_best = fitted_models[best_name].predict(X_va) if best_name in fitted_models else X_va[:, lag12_idx]
    p_tr_best = fitted_models[best_name].predict(X_tr) if best_name in fitted_models else X_tr[:, lag12_idx]
    hist_rows = []
    for i, (d, a, p) in enumerate(zip(train_df["date"], y_tr, p_tr_best)):
        hist_rows.append({"date": d, "actual": float(a), "predicted": float(p), "lower": None, "upper": None, "kind": "history", "unit": "gCO2/kWh"})
    for i, (d, a, p) in enumerate(zip(val_df["date"], y_va, p_va_best)):
        hist_rows.append({"date": d, "actual": float(a), "predicted": float(p), "lower": None, "upper": None, "kind": "history", "unit": "gCO2/kWh"})
    for i, (d, a, p) in enumerate(zip(test_df["date"], y_te, p_te)):
        hist_rows.append({"date": d, "actual": float(a), "predicted": float(p),
                          "lower": float(p + q10), "upper": float(p + q90), "kind": "forecast", "unit": "gCO2/kWh"})

    pd.DataFrame(hist_rows).to_csv(OUT / "carbon_forecast.csv", index=False)
    print(f"Forecast artifact saved: {OUT / 'carbon_forecast.csv'}")

    report = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "round": 2,
        "round1_selected": "Ridge α=1.0",
        "round1_test_rmse": 15.14,
        "round2_selected": best_name,
        "round2_test_metrics": m_te,
        "forecast_interval_q10": q10, "forecast_interval_q90": q90,
        "interval_coverage_pct": within,
        "note": "MAPE is valid here: gCO2/kWh values are always positive and far from zero.",
    }
    (OUT / "carbon_experiment_report.json").write_text(json.dumps(report, indent=2))
    print(f"Report saved: {OUT / 'carbon_experiment_report.json'}")


if __name__ == "__main__":
    main()
