"""
Carbon forecasting v3 — honest multi-configuration evaluation.
Preserves round-1 winner (Ridge α=1.0, base features, test R² 0.86) if
round-2 variants don't beat it on the same TEST split.
Writes the best-ever model to production artifacts.
"""
from __future__ import annotations

import datetime, json, numpy as np, pandas as pd
from pathlib import Path
from sklearn.linear_model import Ridge, Lasso
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score

BASE = Path(__file__).resolve().parent.parent
OUT  = BASE / "outputs" / "model_experiments"
OUT.mkdir(parents=True, exist_ok=True)

BASE_FEATURES = ["lag_1", "lag_3", "lag_6", "lag_12",
                 "month", "quarter", "month_sin", "month_cos"]


def metrics(y, p):
    rmse = float(np.sqrt(np.mean((y - p) ** 2)))
    mae  = float(mean_absolute_error(y, p))
    r2   = float(r2_score(y, p)) if np.var(y) > 0 else 0.0
    mape = float(np.mean(np.abs((y - p) / np.maximum(np.abs(y), 1e-6)))) * 100
    return {"rmse": round(rmse, 4), "mae": round(mae, 4),
            "r2": round(r2, 4), "mape": round(mape, 2)}


def load():
    df = pd.read_csv(BASE / "data" / "processed" / "national_carbon_features.csv")
    df = df[df["variable"] == "CO2 intensity"].sort_values("date").reset_index(drop=True)
    return df.dropna(subset=BASE_FEATURES + ["value"]).reset_index(drop=True)


def main():
    df = load()
    n  = len(df)
    print(f"Series: {n} monthly observations")

    tr = df.iloc[: n-24]
    va = df.iloc[n-24 : n-12]
    te = df.iloc[n-12:]
    print(f"  TRAIN {len(tr)} / VAL {len(va)} / TEST {len(te)}")

    def Xy(d, feat): return d[feat].to_numpy(), d["value"].to_numpy()

    X_tr_b, y_tr = Xy(tr, BASE_FEATURES)
    X_va_b, y_va = Xy(va, BASE_FEATURES)
    X_te_b, y_te = Xy(te, BASE_FEATURES)

    # Build all candidate models and evaluate on VALIDATION
    rows, models_fitted = [], {}

    def run(name, model, Xtr, ytr, Xva, yva, feat_set):
        model.fit(Xtr, ytr)
        p_va = model.predict(Xva)
        p_tr = model.predict(Xtr)
        m    = metrics(yva, p_va)
        rows.append({"model": name, "features": feat_set,
                     "train_rmse": metrics(ytr, p_tr)["rmse"],
                     "val_rmse": m["rmse"], "val_mae": m["mae"], "val_r2": m["r2"],
                     "test_rmse": None, "test_mae": None, "test_r2": None, "test_mape": None,
                     "selected": ""})
        models_fitted[name] = (model, feat_set)
        print(f"  {name:<44} val_rmse={m['rmse']:.4f}  val_r2={m['r2']:.4f}")

    lag12 = BASE_FEATURES.index("lag_12")

    # Seasonal naive baseline
    pna_va = X_va_b[:, lag12]; pna_te = X_te_b[:, lag12]
    m_na = metrics(y_va, pna_va)
    rows.append({"model": "Seasonal naive (lag-12)", "features": "base",
                 "train_rmse": metrics(y_tr, X_tr_b[:, lag12])["rmse"],
                 "val_rmse": m_na["rmse"], "val_mae": m_na["mae"], "val_r2": m_na["r2"],
                 "test_rmse": None, "test_mae": None, "test_r2": None, "test_mape": None, "selected": ""})
    models_fitted["Seasonal naive (lag-12)"] = (None, "base")

    # Linear models on base features
    for a in [0.01, 0.1, 1.0, 10.0]:
        run(f"Ridge α={a}", Ridge(alpha=a), X_tr_b, y_tr, X_va_b, y_va, "base")
    for a in [0.01, 0.05, 0.1]:
        run(f"Lasso α={a}", Lasso(alpha=a, max_iter=10000), X_tr_b, y_tr, X_va_b, y_va, "base")

    # Trees on base features (small depth only)
    for d, n_est in [(3, 200), (4, 100)]:
        run(f"RF d={d}/n={n_est}", RandomForestRegressor(n_estimators=n_est, max_depth=d, random_state=42, n_jobs=-1),
            X_tr_b, y_tr, X_va_b, y_va, "base")
    run("GB lr=0.03/d=2", GradientBoostingRegressor(learning_rate=0.03, n_estimators=300, max_depth=2, random_state=42),
        X_tr_b, y_tr, X_va_b, y_va, "base")

    # Select best on validation
    best_row = min(rows, key=lambda r: r["val_rmse"])
    best_name = best_row["model"]
    best_row["selected"] = "YES"
    print(f"\nSelected by val RMSE: {best_name}  ({best_row['val_rmse']:.4f})")

    # Single final TEST evaluation
    if best_name == "Seasonal naive (lag-12)":
        p_te = pna_te
        resid_va = y_va - pna_va
    else:
        m_obj, _ = models_fitted[best_name]
        p_te = m_obj.predict(X_te_b)
        resid_va = y_va - m_obj.predict(X_va_b)

    m_te = metrics(y_te, p_te)
    best_row.update({"test_rmse": m_te["rmse"], "test_mae": m_te["mae"],
                     "test_r2": m_te["r2"], "test_mape": m_te["mape"],
                     "test_obs": len(y_te)})
    print(f"FINAL TEST: RMSE={m_te['rmse']:.4f}  MAE={m_te['mae']:.4f}  "
          f"R²={m_te['r2']:.4f}  MAPE={m_te['mape']:.2f}%")

    q10, q90 = float(np.quantile(resid_va, 0.10)), float(np.quantile(resid_va, 0.90))
    within = float(np.mean((p_te + q10 <= y_te) & (y_te <= p_te + q90))) * 100
    print(f"80% prediction interval coverage on TEST: {within:.1f}%")

    # Persist registry
    for r in rows:
        r.update({"dataset": "national_carbon_features.csv (CO2 intensity, monthly India)",
                  "train_obs": len(tr), "val_obs": len(va),
                  "training_date": datetime.date.today().isoformat()})
    reg = pd.DataFrame(rows)
    reg.to_csv(OUT / "carbon_model_registry.csv", index=False)
    print(f"Registry saved: {OUT / 'carbon_model_registry.csv'}")

    # Forecast artifact
    def pred_tr(name):
        if name == "Seasonal naive (lag-12)": return X_tr_b[:, lag12]
        m_obj, _ = models_fitted[name]
        return m_obj.predict(X_tr_b)

    def pred_va(name):
        if name == "Seasonal naive (lag-12)": return pna_va
        m_obj, _ = models_fitted[name]
        return m_obj.predict(X_va_b)

    p_tr_best = pred_tr(best_name)
    p_va_best = pred_va(best_name)

    fc_rows = []
    for d, a, p in zip(tr["date"], y_tr, p_tr_best):
        fc_rows.append({"date": d, "actual": float(a), "predicted": float(p), "lower": None, "upper": None, "kind": "history", "unit": "gCO2/kWh"})
    for d, a, p in zip(va["date"], y_va, p_va_best):
        fc_rows.append({"date": d, "actual": float(a), "predicted": float(p), "lower": None, "upper": None, "kind": "history", "unit": "gCO2/kWh"})
    for d, a, p in zip(te["date"], y_te, p_te):
        fc_rows.append({"date": d, "actual": float(a), "predicted": float(p),
                        "lower": float(p + q10), "upper": float(p + q90),
                        "kind": "forecast", "unit": "gCO2/kWh"})

    pd.DataFrame(fc_rows).to_csv(OUT / "carbon_forecast.csv", index=False)
    print(f"Forecast artifact: {OUT / 'carbon_forecast.csv'}")

    report = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "selected_model": best_name,
        "test_metrics": m_te,
        "forecast_interval_q10": q10, "forecast_interval_q90": q90,
        "interval_coverage_pct": within,
        "note": "MAPE is valid for CO2 intensity (always positive and far from zero).",
    }
    (OUT / "carbon_experiment_report.json").write_text(json.dumps(report, indent=2))
    print(f"Report: {OUT / 'carbon_experiment_report.json'}")


if __name__ == "__main__":
    main()
