"""
GPU Energy prediction — controlled experiment v3
================================================
Preserves strict workload-level data separation from Member 2's SAS dataset
(`member_2_module_1_gpu_energy/ml_model_ready.sas7bdat`):
  * TRAIN:      67,516 rows (52,421 unique id_job)
  * VALIDATION: 14,744 rows (11,301 unique id_job)
  * TEST:       14,633 rows (11,127 unique id_job)
  Zero id_job overlap across splits.

All features are strictly submission/request-time only (no execution-time
telemetry such as power draw, SM utilisation, or runtime — zero data leakage).

Protocol:
  1. Replicate SAS PROC HPFOREST baseline and Round-2 RF winner on TRAIN.
  2. Train candidate models with rich leakage-free request-time features
     (log1p skewed transforms, resource ratios cpus_per_gpu / mem_per_cpu /
     mem_per_gpu, work-proxy interactions, missingness flags, one-hot).
  3. Select the single best model STRICTLY by VALIDATION RMSE (raw Joules).
     If no new candidate improves over Round-2 on VALIDATION, retain Round-2.
  4. Compute and store Training, Validation, and Test metrics separately
     (R², MAE, MSE, RMSE, plus guarded MAPE excluding < 1,000 J / zeros).
  5. Compute genuine model-derived feature importances (MDI + Validation
     Permutation Importance) and save the trained model + split samples.
"""
from __future__ import annotations

import datetime
import json
import os
import time
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "8")

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "outputs" / "model_experiments"
MODELS_DIR = OUT / "models"
OUT.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

SEED = 12345
MODEL_VERSION = "v3.0-2026-12"

INTERVAL = ["cpus_req", "requested_gpu_count", "mem_req_kb_imp", "priority", "clean_timelimit_imp"]
NOMINAL = ["memory_missing_flag", "timelimit_unspecified", "job_type", "partition"]

SAS_BASELINE = {
    "val_mae_j": 84720.99,
    "val_rmse_j": 135665.29,
    "val_mse_j": round(135665.29 ** 2, 2),
    "val_r2": 0.368296,
    "test_mae_j": 84599.87,
    "test_rmse_j": 135612.20,
    "test_mse_j": round(135612.20 ** 2, 2),
    "test_r2": 0.353348,
}


def load_data() -> pd.DataFrame:
    df = pd.read_sas(BASE / "member_2_module_1_gpu_energy" / "ml_model_ready.sas7bdat")
    for c in ["partition", "job_type", "data_split"]:
        df[c] = df[c].str.decode("utf-8")
    df["data_split"] = df["data_split"].str.upper()
    return df


def build_plain_features(d: pd.DataFrame) -> pd.DataFrame:
    X = d[INTERVAL].copy()
    X["memory_missing_flag"] = d["memory_missing_flag"].astype(int)
    X["timelimit_unspecified"] = d["timelimit_unspecified"].astype(int)
    return pd.concat([X, pd.get_dummies(d[["job_type", "partition"]], dtype=float)], axis=1)


def build_v2_features(d: pd.DataFrame) -> pd.DataFrame:
    X = pd.DataFrame(index=d.index)
    X["log_cpus"] = np.log1p(d["cpus_req"])
    X["log_mem"] = np.log1p(d["mem_req_kb_imp"])
    X["log_time"] = np.log1p(d["clean_timelimit_imp"])
    X["log_priority"] = np.log1p(d["priority"])
    X["gpus"] = d["requested_gpu_count"]
    X["cpus"] = d["cpus_req"]
    X["cpus_x_gpus"] = d["cpus_req"] * d["requested_gpu_count"]
    X["mem_x_time"] = np.log1p(d["mem_req_kb_imp"]) + np.log1p(d["clean_timelimit_imp"])
    X["gpus_x_time"] = d["requested_gpu_count"] * np.log1p(d["clean_timelimit_imp"])
    X["cpus_x_time"] = d["cpus_req"] * np.log1p(d["clean_timelimit_imp"])
    X["memory_missing_flag"] = d["memory_missing_flag"].astype(int)
    X["timelimit_unspecified"] = d["timelimit_unspecified"].astype(int)
    return pd.concat([X, pd.get_dummies(d[["job_type", "partition"]], dtype=float)], axis=1)


def build_rich_features(d: pd.DataFrame) -> pd.DataFrame:
    """Leakage-free request-time features with resource ratios & skewed transforms."""
    X = pd.DataFrame(index=d.index)
    cpus = d["cpus_req"].to_numpy(dtype=float)
    gpus = np.maximum(d["requested_gpu_count"].to_numpy(dtype=float), 1.0)
    mem = d["mem_req_kb_imp"].to_numpy(dtype=float)
    tlim = d["clean_timelimit_imp"].to_numpy(dtype=float)
    prio = d["priority"].to_numpy(dtype=float)

    X["cpus_req"] = cpus
    X["requested_gpu_count"] = d["requested_gpu_count"].to_numpy(dtype=float)
    X["mem_req_kb_imp"] = mem
    X["clean_timelimit_imp"] = tlim
    X["priority"] = prio

    X["log1p_cpus"] = np.log1p(np.maximum(cpus, 0.0))
    X["log1p_mem"] = np.log1p(np.maximum(mem, 0.0))
    X["log1p_timelimit"] = np.log1p(np.maximum(tlim, 0.0))
    X["log1p_priority"] = np.log1p(np.maximum(prio, 0.0))

    X["cpus_per_gpu"] = cpus / gpus
    X["mem_per_cpu"] = mem / np.maximum(cpus, 1.0)
    X["mem_per_gpu"] = mem / gpus
    X["cpus_x_gpus"] = cpus * d["requested_gpu_count"].to_numpy(dtype=float)
    X["gpus_x_log_time"] = d["requested_gpu_count"].to_numpy(dtype=float) * X["log1p_timelimit"]
    X["cpus_x_log_time"] = cpus * X["log1p_timelimit"]
    X["log_mem_x_log_time"] = X["log1p_mem"] * X["log1p_timelimit"]

    X["memory_missing_flag"] = d["memory_missing_flag"].astype(int)
    X["timelimit_unspecified"] = d["timelimit_unspecified"].astype(int)
    return pd.concat([X, pd.get_dummies(d[["job_type", "partition"]], dtype=float)], axis=1)


def calc_metrics(y: np.ndarray, p: np.ndarray) -> dict:
    p = np.maximum(p, 0.0)
    mae = float(mean_absolute_error(y, p))
    mse = float(mean_squared_error(y, p))
    rmse = float(np.sqrt(mse))
    r2 = float(r2_score(y, p))
    # Unguarded MAPE is undefined for zero-energy targets (5.15% of dataset) and blows up near zero.
    # Compute guarded MAPE only on actual >= 1,000 J, and record exact exclusion count.
    valid_mask = y >= 1000.0
    excluded = int((~valid_mask).sum())
    mape_ge1kj = float(np.mean(np.abs(y[valid_mask] - p[valid_mask]) / y[valid_mask]) * 100.0) if valid_mask.any() else None
    return {
        "observations": int(len(y)),
        "mae_j": round(mae, 2),
        "mse_j": round(mse, 2),
        "rmse_j": round(rmse, 2),
        "r2": round(r2, 6),
        "mape_ge1kj_pct": round(mape_ge1kj, 2) if mape_ge1kj is not None else None,
        "mape_excluded_lt1kj": excluded,
    }


def main():
    t0 = time.time()
    eval_ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    today = datetime.date.today().isoformat()

    print("Loading SAS ML_MODEL_READY dataset...")
    df = load_data()
    train = df[df.data_split == "TRAIN"].copy()
    val = df[df.data_split == "VALIDATION"].copy()
    test = df[df.data_split == "TEST"].copy()
    y_tr = train["target_energy"].to_numpy(dtype=float)
    y_va = val["target_energy"].to_numpy(dtype=float)
    y_te = test["target_energy"].to_numpy(dtype=float)
    print(f"  TRAIN={len(train)} | VAL={len(val)} | TEST={len(test)}")

    # Build aligned feature matrices per feature tier
    Xp_tr, Xp_va, Xp_te = build_plain_features(train), build_plain_features(val), build_plain_features(test)
    Xp_va = Xp_va.reindex(columns=Xp_tr.columns, fill_value=0.0)
    Xp_te = Xp_te.reindex(columns=Xp_tr.columns, fill_value=0.0)

    Xv2_tr, Xv2_va, Xv2_te = build_v2_features(train), build_v2_features(val), build_v2_features(test)
    Xv2_va = Xv2_va.reindex(columns=Xv2_tr.columns, fill_value=0.0)
    Xv2_te = Xv2_te.reindex(columns=Xv2_tr.columns, fill_value=0.0)

    Xr_tr, Xr_va, Xr_te = build_rich_features(train), build_rich_features(val), build_rich_features(test)
    Xr_va = Xr_va.reindex(columns=Xr_tr.columns, fill_value=0.0)
    Xr_te = Xr_te.reindex(columns=Xr_tr.columns, fill_value=0.0)

    candidates = [
        ("SAS HPFOREST replica (v1 baseline)", "v1.0", "plain", Xp_tr, Xp_va, Xp_te,
         "n_estimators=200, max_depth=20, min_samples_leaf=1, features=plain",
         RandomForestRegressor(n_estimators=200, max_depth=20, min_samples_leaf=1, random_state=SEED, n_jobs=-1)),

        ("RF engineered v2 (n=400, d=22, mf=0.7)", "v2.0", "v2", Xv2_tr, Xv2_va, Xv2_te,
         "n_estimators=400, max_depth=22, max_features=0.7, features=v2_engineered",
         RandomForestRegressor(n_estimators=400, max_depth=22, max_features=0.7, random_state=SEED, n_jobs=-1)),

        ("RF rich v3 (n=400, d=22, mf=0.6, leaf=2)", "v3.0", "rich", Xr_tr, Xr_va, Xr_te,
         "n_estimators=400, max_depth=22, max_features=0.6, min_samples_leaf=2, features=rich_ratios",
         RandomForestRegressor(n_estimators=400, max_depth=22, max_features=0.6, min_samples_leaf=2, random_state=SEED, n_jobs=-1)),

        ("RF rich v3 (n=400, d=22, mf=0.7, leaf=1)", "v3.0", "rich", Xr_tr, Xr_va, Xr_te,
         "n_estimators=400, max_depth=22, max_features=0.7, min_samples_leaf=1, features=rich_ratios",
         RandomForestRegressor(n_estimators=400, max_depth=22, max_features=0.7, min_samples_leaf=1, random_state=SEED, n_jobs=-1)),

        ("RF rich v3 (n=500, d=24, mf=0.6, leaf=2)", "v3.0", "rich", Xr_tr, Xr_va, Xr_te,
         "n_estimators=500, max_depth=24, max_features=0.6, min_samples_leaf=2, features=rich_ratios",
         RandomForestRegressor(n_estimators=500, max_depth=24, max_features=0.6, min_samples_leaf=2, random_state=SEED, n_jobs=-1)),

        ("ExtraTrees rich v3 (n=400, d=24, mf=0.7)", "v3.0", "rich", Xr_tr, Xr_va, Xr_te,
         "n_estimators=400, max_depth=24, max_features=0.7, min_samples_leaf=2, features=rich_ratios",
         ExtraTreesRegressor(n_estimators=400, max_depth=24, max_features=0.7, min_samples_leaf=2, random_state=SEED, n_jobs=-1)),

        ("HistGB rich v3 (iters=400, lr=0.05)", "v3.0", "rich", Xr_tr, Xr_va, Xr_te,
         "max_iter=400, learning_rate=0.05, max_leaf_nodes=63, min_samples_leaf=20, features=rich_ratios",
         HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, max_leaf_nodes=63, min_samples_leaf=20, random_state=SEED)),

        ("XGBoost rich v3 (n=500, d=10, lr=0.03)", "v3.0", "rich", Xr_tr, Xr_va, Xr_te,
         "n_estimators=500, max_depth=10, learning_rate=0.03, subsample=0.8, colsample_bytree=0.7, min_child_weight=10",
         xgb.XGBRegressor(n_estimators=500, max_depth=10, learning_rate=0.03, subsample=0.8, colsample_bytree=0.7, min_child_weight=10, reg_lambda=5.0, random_state=SEED, n_jobs=-1)),
    ]

    registry = []
    fitted_store = {}

    print("\nTraining & evaluating candidate models on TRAIN and VALIDATION (no test tuning):")
    for name, ver, tier, Xtr, Xva, Xte, cfg, model in candidates:
        model.fit(Xtr, y_tr)
        p_tr = np.maximum(model.predict(Xtr), 0.0)
        p_va = np.maximum(model.predict(Xva), 0.0)
        m_tr = calc_metrics(y_tr, p_tr)
        m_va = calc_metrics(y_va, p_va)
        fitted_store[name] = (model, tier, Xtr, Xva, Xte, p_tr, p_va, m_tr, m_va)
        print(f"  {name:<42} | TRAIN R²={m_tr['r2']:.4f} | VAL RMSE={m_va['rmse_j']:>9,.1f} R²={m_va['r2']:.4f}")

    # Select strictly by VALIDATION RMSE (no test leakage!)
    best_name = min(fitted_store.keys(), key=lambda k: fitted_store[k][8]["rmse_j"])
    print(f"\nSelected strictly by VALIDATION RMSE: {best_name}")

    # Evaluate frozen candidate models on TEST ONLY AFTER selection is finalized (for complete comparison table)
    for name, ver, tier, Xtr, Xva, Xte, cfg, _ in candidates:
        model, _, _, _, _, p_tr, p_va, m_tr, m_va = fitted_store[name]
        p_te = np.maximum(model.predict(Xte), 0.0)
        m_te = calc_metrics(y_te, p_te)
        is_sel = name == best_name
        registry.append({
            "model": name,
            "model_version": ver,
            "feature_tier": tier,
            "config": cfg,
            "round": 3 if ver == "v3.0" else (2 if ver == "v2.0" else 1),
            "train_observations": m_tr["observations"],
            "train_mae_j": m_tr["mae_j"],
            "train_mse_j": m_tr["mse_j"],
            "train_rmse_j": m_tr["rmse_j"],
            "train_r2": m_tr["r2"],
            "val_observations": m_va["observations"],
            "val_mae_j": m_va["mae_j"],
            "val_mse_j": m_va["mse_j"],
            "val_rmse_j": m_va["rmse_j"],
            "val_r2": m_va["r2"],
            "test_observations": m_te["observations"],
            "test_mae_j": m_te["mae_j"],
            "test_mse_j": m_te["mse_j"],
            "test_rmse_j": m_te["rmse_j"],
            "test_r2": m_te["r2"],
            "test_mape_ge1kj_pct": m_te["mape_ge1kj_pct"],
            "mape_excluded_lt1kj": m_te["mape_excluded_lt1kj"],
            "selected": "YES" if is_sel else "",
            "dataset": "member_2_module_1_gpu_energy/ml_model_ready.sas7bdat (96,893 rows)",
            "training_date": today,
            "evaluation_timestamp": eval_ts,
            "protocol": "Workload-level SAS split (0 id_job overlap); validation-selected; leakage-free request-time features.",
        })

    reg_df = pd.DataFrame(registry)
    reg_df.to_csv(OUT / "energy_model_registry.csv", index=False)
    print(f"Saved registry ({len(reg_df)} models): {OUT / 'energy_model_registry.csv'}")

    # Selected model details & predictions
    sel_model, sel_tier, sel_Xtr, sel_Xva, sel_Xte, sel_ptr, sel_pva, sel_mtr, sel_mva = fitted_store[best_name]
    sel_pte = np.maximum(sel_model.predict(sel_Xte), 0.0)
    sel_mte = calc_metrics(y_te, sel_pte)
    print(f"SELECTED FINAL TEST: MAE={sel_mte['mae_j']:,.2f} | RMSE={sel_mte['rmse_j']:,.2f} | R²={sel_mte['r2']:.5f}")

    # Overwrite full test predictions (preserves existing API & tests)
    pd.DataFrame({"actual_j": y_te, "predicted_j": sel_pte}).to_csv(
        OUT / "improved_test_predictions.csv", index=False
    )

    # Save deterministic sample predictions for all 3 splits (TRAIN, VALIDATION, TEST)
    # Ordered by id_job (NOT calendar timestamps, since submit timestamps are 1970 anonymized)
    rng = np.random.default_rng(42)
    split_frames = []
    for split_name, split_df, y_arr, p_arr in [
        ("TRAIN", train, y_tr, sel_ptr),
        ("VALIDATION", val, y_va, sel_pva),
        ("TEST", test, y_te, sel_pte),
    ]:
        n_samp = min(1500, len(split_df))
        idx = np.sort(rng.choice(len(split_df), size=n_samp, replace=False))
        sub = split_df.iloc[idx]
        part = pd.DataFrame({
            "split": split_name,
            "id_job": sub["id_job"].astype(int).to_numpy(),
            "partition": sub["partition"].to_numpy(),
            "job_type": sub["job_type"].to_numpy(),
            "actual_j": np.round(y_arr[idx], 2),
            "predicted_j": np.round(p_arr[idx], 2),
            "residual_j": np.round(y_arr[idx] - p_arr[idx], 2),
        }).sort_values("id_job").reset_index(drop=True)
        part["sample_order"] = np.arange(1, len(part) + 1)
        split_frames.append(part)

    split_sample_df = pd.concat(split_frames, ignore_index=True)
    split_sample_df.to_csv(OUT / "energy_split_predictions.csv", index=False)
    print(f"Saved per-split evaluation sample ({len(split_sample_df)} rows): {OUT / 'energy_split_predictions.csv'}")

    # Compute genuine model-derived feature importances
    feat_names = list(sel_Xtr.columns)
    mdi = getattr(sel_model, "feature_importances_", None)
    if mdi is None:
        mdi = np.zeros(len(feat_names), dtype=float)
    print("Computing Validation Permutation Importance (5 repeats)...")
    perm = permutation_importance(
        sel_model, sel_Xva, y_va,
        scoring="neg_root_mean_squared_error",
        n_repeats=5, random_state=SEED, n_jobs=-1,
    )
    fi_df = pd.DataFrame({
        "feature": feat_names,
        "mdi_importance": np.round(mdi, 6),
        "perm_importance_rmse_j": np.round(perm.importances_mean, 2),
        "perm_std_rmse_j": np.round(perm.importances_std, 2),
        "model": best_name,
        "importance_method": "Tree Mean Decrease in Impurity (MDI) & Validation Permutation Importance (RMSE drop, J)",
    }).sort_values("mdi_importance", ascending=False)
    fi_df.to_csv(OUT / "energy_feature_importance.csv", index=False)
    print(f"Saved feature importance ({len(fi_df)} features): {OUT / 'energy_feature_importance.csv'}")

    # Persist trained model artifact
    model_path = MODELS_DIR / "gpu_energy_selected_model.joblib"
    joblib.dump({"model": sel_model, "features": feat_names, "name": best_name, "version": MODEL_VERSION},
                model_path, compress=5)
    model_size_mb = round(model_path.stat().st_size / (1024 * 1024), 2)
    print(f"Saved model artifact ({model_size_mb} MB): {model_path}")

    # Compare vs Round-2 & SAS baseline
    r2_row = next(r for r in registry if "v2" in r["model"])
    v1_row = next(r for r in registry if "v1 baseline" in r["model"])

    report = {
        "generated_at": eval_ts,
        "round": 3,
        "model_version": MODEL_VERSION,
        "baseline_sas_exported": SAS_BASELINE,
        "round1_winner": {
            "model": v1_row["model"],
            "train_metrics": {k.replace("train_", ""): v1_row[k] for k in ["train_mae_j", "train_mse_j", "train_rmse_j", "train_r2"]},
            "val_mae_j": v1_row["val_mae_j"], "val_rmse_j": v1_row["val_rmse_j"], "val_r2": v1_row["val_r2"],
            "test_mae_j": v1_row["test_mae_j"], "test_rmse_j": v1_row["test_rmse_j"], "test_r2": v1_row["test_r2"],
        },
        "round2_selected": {
            "model": r2_row["model"],
            "val_mae_j": r2_row["val_mae_j"], "val_rmse_j": r2_row["val_rmse_j"], "val_r2": r2_row["val_r2"],
            "test_mae_j": r2_row["test_mae_j"], "test_rmse_j": r2_row["test_rmse_j"], "test_r2": r2_row["test_r2"],
        },
        "selected_model": {
            "model": best_name,
            "version": MODEL_VERSION,
            "config": next(r["config"] for r in registry if r["selected"] == "YES"),
            "feature_tier": sel_tier,
            "feature_count": len(feat_names),
            "model_file": str(model_path.relative_to(BASE)).replace("\\", "/"),
            "model_size_mb": model_size_mb,
            "test_mae_j": sel_mte["mae_j"],
            "test_rmse_j": sel_mte["rmse_j"],
            "test_r2": sel_mte["r2"],
        },
        "train_metrics": sel_mtr,
        "val_metrics": sel_mva,
        "test_metrics": sel_mte,
        "round2_test_metrics": sel_mte,  # backward compatibility field
        "improvement_over_sas_baseline": {
            "mae_reduction_j": round(SAS_BASELINE["test_mae_j"] - sel_mte["mae_j"], 2),
            "rmse_reduction_j": round(SAS_BASELINE["test_rmse_j"] - sel_mte["rmse_j"], 2),
            "rmse_reduction_pct": round((SAS_BASELINE["test_rmse_j"] - sel_mte["rmse_j"]) / SAS_BASELINE["test_rmse_j"] * 100, 2),
            "r2_gain": round(sel_mte["r2"] - SAS_BASELINE["test_r2"], 6),
        },
        "improvement_over_round2": {
            "mae_reduction_j": round(r2_row["test_mae_j"] - sel_mte["mae_j"], 2),
            "rmse_reduction_j": round(r2_row["test_rmse_j"] - sel_mte["rmse_j"], 2),
            "r2_gain": round(sel_mte["r2"] - r2_row["test_r2"], 6),
        },
        "mape_note": (
            f"Raw MAPE across all {sel_mte['observations']:,} test rows is undefined because "
            f"{int((y_te == 0).sum())} test rows have target_energy = 0 J and "
            f"{sel_mte['mape_excluded_lt1kj']} rows are < 1,000 J. Guarded MAPE on workloads >= 1,000 J "
            f"is {sel_mte['mape_ge1kj_pct']}%."
        ),
        "runtime_seconds": round(time.time() - t0, 1),
    }
    (OUT / "energy_experiment_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved report: {OUT / 'energy_experiment_report.json'}")
    print(f"Completed in {report['runtime_seconds']}s.")


if __name__ == "__main__":
    main()
