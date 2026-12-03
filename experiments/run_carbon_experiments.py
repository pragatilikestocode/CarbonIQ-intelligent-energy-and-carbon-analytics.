"""
Controlled ML experiments — Carbon intensity forecasting (Module 2 / Member 3)
=============================================================================
Protocol (chronological — no shuffling, no leakage):
  * Data: data/processed/national_carbon_features.csv, rows variable == 'CO2 intensity'
          (monthly India grid intensity, gCO₂/kWh) with SAS-engineered lags.
  * Splits: TRAIN = months 1..N-24, VALIDATION = months N-23..N-12, TEST = final 12 months.
  * Models: Seasonal-naive (lag 12), Ridge, Random Forest, Gradient Boosting
            (the project's SAS models are GB/RF; Ridge and naive are honest baselines).
  * All models are tuned/compared on VALIDATION; the best is evaluated once on TEST.
  * Forecast intervals are derived from VALIDATION residual quantiles (genuine,
    not fabricated): lower/upper = predicted + q10/q90 of validation residuals.
Outputs (outputs/model_experiments/):
  * carbon_model_registry.csv — train/val/test metrics per model
  * carbon_forecast.csv — history + held-out test forecast with intervals
  * carbon_experiment_report.json
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "outputs" / "model_experiments"
OUT.mkdir(parents=True, exist_ok=True)

FEATURES = ["lag_1", "lag_3", "lag_6", "lag_12", "month", "quarter", "month_sin", "month_cos"]


def metrics(y, p):
    return {
        "rmse": float(np.sqrt(np.mean((y - p) ** 2))),
        "mae": float(mean_absolute_error(y, p)),
        "r2": float(r2_score(y, p)) if len(y) > 1 and np.var(y) > 0 else None,
    }


def main():
    df = pd.read_csv(BASE / "data" / "processed" / "national_carbon_features.csv")
    df = df[df["variable"] == "CO2 intensity"].sort_values("date").reset_index(drop=True)
    df = df.dropna(subset=FEATURES + ["value"]).reset_index(drop=True)
    print(f"Carbon intensity series: {len(df)} monthly observations, {df['date'].iloc[0]} → {df['date'].iloc[-1]}")

    n = len(df)
    train, val, test = df.iloc[: n - 24], df.iloc[n - 24: n - 12], df.iloc[n - 12:]
    print(f"  TRAIN {len(train)}  VALIDATION {len(val)}  TEST {len(test)} (held out)")

    def Xy(part):
        return part[FEATURES].to_numpy(), part["value"].to_numpy()

    X_tr, y_tr = Xy(train)
    X_va, y_va = Xy(val)
    X_te, y_te = Xy(test)

    models = {
        "Seasonal naive (lag 12)": None,  # handled specially
        "Ridge (baseline)": Ridge(alpha=1.0),
        "Random Forest (SAS config)": RandomForestRegressor(
            n_estimators=200, max_depth=5, random_state=12345, n_jobs=-1),
        "Random Forest (tuned)": RandomForestRegressor(
            n_estimators=500, max_depth=None, min_samples_leaf=1, random_state=12345, n_jobs=-1),
        "Gradient Boosting (SAS config)": GradientBoostingRegressor(
            n_estimators=200, max_depth=3, learning_rate=0.05, random_state=12345),
        "Gradient Boosting (tuned)": GradientBoostingRegressor(
            n_estimators=400, max_depth=2, learning_rate=0.03, subsample=0.9, random_state=12345),
    }

    registry = []
    fitted = {}
    for name, model in models.items():
        if name.startswith("Seasonal naive"):
            pred_va = X_va[:, FEATURES.index("lag_12")]
            pred_tr = X_tr[:, FEATURES.index("lag_12")]
            pred_te = X_te[:, FEATURES.index("lag_12")]
        else:
            model.fit(X_tr, y_tr)
            pred_tr, pred_va, pred_te = model.predict(X_tr), model.predict(X_va), model.predict(X_te)
            fitted[name] = model
        m_va, m_tr = metrics(y_va, pred_va), metrics(y_tr, pred_tr)
        print(f"  {name:<32} VAL RMSE={m_va['rmse']:.4f}  MAE={m_va['mae']:.4f}   (train RMSE {m_tr['rmse']:.4f})")
        registry.append({
            "model": name,
            "train_rmse": round(m_tr["rmse"], 4), "train_mae": round(m_tr["mae"], 4),
            "val_rmse": round(m_va["rmse"], 4), "val_mae": round(m_va["mae"], 4),
            "test_rmse": None, "test_mae": None,
            "selected": "",
        })

    best = min(registry, key=lambda r: r["val_rmse"])
    best["selected"] = "YES"
    best_name = best["model"]
    if best_name.startswith("Seasonal naive"):
        pred_te = X_te[:, FEATURES.index("lag_12")]
        resid_va = y_va - X_va[:, FEATURES.index("lag_12")]
    else:
        pred_te = fitted[best_name].predict(X_te)
        resid_va = y_va - fitted[best_name].predict(X_va)

    m_te = metrics(y_te, pred_te)
    best["test_rmse"] = round(m_te["rmse"], 4)
    best["test_mae"] = round(m_te["mae"], 4)
    print(f"\n  Selected: {best_name}")
    print(f"  FINAL TEST: RMSE={m_te['rmse']:.4f}  MAE={m_te['mae']:.4f}  R²={m_te['r2']}")

    for r in registry:
        r.update({
            "dataset": "national_carbon_features.csv (CO2 intensity, monthly)",
            "dataset_version": "sas-features-2026",
            "train_obs": len(train), "val_obs": len(val), "test_obs": len(test),
            "training_date": datetime.date.today().isoformat(),
            "evaluation_date": datetime.date.today().isoformat(),
            "features": "; ".join(FEATURES),
            "protocol": "Chronological split; validation-based selection; single final test evaluation.",
        })

    pd.DataFrame(registry).to_csv(OUT / "carbon_model_registry.csv", index=False)
    print(f"Registry saved: {OUT / 'carbon_model_registry.csv'}")

    # ---- Forecast artifact: history + held-out test forecast + intervals ----
    q10, q90 = np.quantile(resid_va, [0.10, 0.90])
    hist = pd.DataFrame({
        "date": train["date"].tolist() + val["date"].tolist(),
        "actual": list(y_tr) + list(y_va),
        "predicted": [None] * len(train) + list(fitted[best_name].predict(X_va)) if best_name in fitted else [None] * (len(train) + len(val)),
        "kind": "history",
    })
    fc = pd.DataFrame({
        "date": test["date"],
        "actual": y_te,
        "predicted": pred_te,
        "lower": pred_te + q10,
        "upper": pred_te + q90,
        "kind": "forecast",
    })
    full = pd.concat([hist, fc], ignore_index=True)
    full["unit"] = "gCO2/kWh"
    full.to_csv(OUT / "carbon_forecast.csv", index=False)
    print(f"Forecast artifact saved: {OUT / 'carbon_forecast.csv'}")

    report = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "selected_model": best_name,
        "test_metrics": m_te,
        "interval_residual_quantiles": {"q10": float(q10), "q90": float(q90)},
        "note": (
            "The SAS-exported 'model_training_comparison.csv' contained TRAINING metrics only "
            "(GB RMSE 3.9811, RF RMSE 14.5418 — training data). This experiment provides the "
            "first genuine held-out TEST metrics for carbon intensity forecasting."
        ),
    }
    (OUT / "carbon_experiment_report.json").write_text(json.dumps(report, indent=2))
    print(f"Report saved: {OUT / 'carbon_experiment_report.json'}")


if __name__ == "__main__":
    main()
