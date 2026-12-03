# CarbonIQ — Machine Learning Documentation

## Module 1: GPU Energy Prediction (Member 2)

### Algorithm
Random Forest Regression, originally SAS PROC HPFOREST
(`member_2_module_1_gpu_energy/02_model_training/rf_model_training.sas`).

### Hyperparameters
- `maxtrees = 200`
- `maxdepth = 20`
- `leafsize = 1`
- `seed = 12345`

### Target
`target_energy` — recorded DCGM energy (Joules) for the workload.

### Input features (interval)
- `cpus_req`
- `requested_gpu_count`
- `mem_req_kb_imp` (imputed)
- `priority`
- `clean_timelimit_imp` (imputed)

### Input features (nominal)
- `memory_missing_flag`
- `timelimit_unspecified`
- `job_type`
- `partition`

### Data splits
Fixed in the SAS-prepared dataset (`ml_model_ready.sas7bdat`,
`data_split` column): TRAIN 67,516 / VALIDATION 14,744 / TEST 14,633.

### Feature engineering notes
- `mem_req_kb_imp`: median imputation of missing memory requests.
- `clean_timelimit_imp`: imputation of unspecified timelimits
  (sentinel 4294967295 → flag + imputed value).
- `log_energy = log1p(target_energy)` is present in the SAS dataset for
  distribution analysis; final model uses the raw target.

### Experimental protocol
All experiments (`experiments/run_energy_experiments.py`):
- Same data, same splits as the SAS model.
- One-hot encoding of nominal features (sklearn equivalent of
  `level=nominal` in PROC HPFOREST).
- Models compared: RF (raw target), RF (log1p target), HistGradientBoosting
  (raw and log1p).
- Hyperparameter variants: n_estimators ∈ {200, 300, 400},
  max_depth ∈ {20, 24, None}, learning_rate ∈ {0.05, 0.1}.
- Selection metric: **validation RMSE on the raw energy scale** (Joules).
- TEST split evaluated once, for the selected model only.

### Winning model
The SAS HPFOREST configuration (200 trees, depth 20) replicated in sklearn
is the best model on this dataset. All log-target and gradient-boosting
variants performed worse in raw-scale RMSE.

### Production deployment
`backend/routes/energy.py` `/api/energy/model-evaluation` serves
`outputs/model_experiments/improved_test_predictions.csv` (the selected
model's test predictions) as the current model, with the SAS baseline
retained in the comparison table.

## Module 2: Carbon Intensity Forecasting (Member 3)

### Data
71 monthly observations of India grid CO₂ intensity (gCO₂/kWh).
Features: lag_1, lag_3, lag_6, lag_12, month, quarter, month_sin, month_cos.

### Models compared
- Seasonal naive (lag-12)
- Ridge regression (alpha=1.0)
- Random Forest (SAS config: 200 trees, depth 5)
- Random Forest (tuned: 500 trees, unlimited depth, min_samples_leaf=1)
- Gradient Boosting (SAS config: 200 trees, depth 3, lr=0.05)
- Gradient Boosting (tuned: 400 trees, depth 2, lr=0.03, subsample=0.9)

### Splits (chronological)
- TRAIN: months 1–47
- VALIDATION: months 48–59
- TEST: months 60–71 (final 12 months, held out)

### Selection
Ridge regression (lowest validation RMSE 13.86 vs ~15–16 for others).
The tree models overfit the small training set.

### Final test metrics
- RMSE: 15.14 gCO₂/kWh
- MAE: 12.30
- R²: 0.86

### Prediction intervals
Empirical, from validation residuals: q10 ≈ −19, q90 ≈ +19 gCO₂/kWh
(80 % interval). Not assumed-Normal.

## Module 3: Anomaly Detection

Rule-based (five rules). See MODEL_PERFORMANCE_REPORT.md §3.

**No labelled ground truth** exists, so supervised-classification accuracy
cannot be established. The engine is **not** a trained classifier.

## Leakage prevention

1. All splits are either pre-defined (energy model, from SAS) or
   chronological (carbon models).
2. Tuning used validation only; test sets were evaluated once.
3. Feature engineering (imputation, encoding) is fit within training
   data only (median imputation from SAS; one-hot categories identical
   across splits — verified).
4. Residual-based anomaly rules use the model's test-RMSE scale, not
   training residuals.

## Model registry

- Energy: `outputs/model_experiments/energy_model_registry.csv`
  (all models, val/test metrics, config, dates, train/val/test counts).
- Carbon: `outputs/model_experiments/carbon_model_registry.csv`.
- Reports: `outputs/model_experiments/{energy,carbon}_experiment_report.json`.
