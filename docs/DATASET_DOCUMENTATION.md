# CarbonIQ — Dataset Documentation

## Overview

| Dataset | Rows | Size | Producer | Backend consumer |
|---|---|---|---|---|
| `data/processed/master_dataset_integrated.csv` | 96,893 | 43.5 MB | Member 1 SAS preprocessing | SAS integration program |
| `outputs/carboniq_full_integrated_workload.csv` | 74,849 | 18.8 MB | Master integration | workload endpoints, twin, filters |
| `outputs/carboniq_full_integrated_detail.csv` | 96,893 | 83.8 MB | Master integration | detail endpoint, twin rack aggregation |
| `outputs/carboniq_executive_summary.csv` | 1 | 720 B | Master integration | overview endpoint |
| `outputs/module_1_gpu_energy/rf_model_performance.csv` | 2 | 152 B | Member 2 RF validation | model-performance endpoint |
| `outputs/module_1_gpu_energy/rf_test_predictions.csv` | 14,633 | 297 KB | Member 2 RF scoring | (baseline reference) |
| `outputs/module_2_carbon_intelligence/gpu_emissions_summary.csv` | 1 | 237 B | Member 3 | emissions summary |
| `outputs/module_2_carbon_intelligence/carbon_optimization_summary.csv` | 1 | 205 B | Member 3 | optimization |
| `outputs/module_2_carbon_intelligence/model_training_comparison.csv` | 2 | 132 B | Member 3 | model comparison |
| `outputs/module_2_carbon_intelligence/model_validation_summary.csv` | 2 | 136 B | Member 3 | model comparison |
| `data/processed/national_carbon_features.csv` | 284 | 29 KB | Member 3 | carbon trend, forecasting |
| `data/processed/state_carbon_features.csv` | ~400 | 1.1 MB | Member 3 | state comparison |
| `outputs/carbon_intensity_reference.csv` | 1 | 39 B | Member 3 | 615.1726506 gCO₂/kWh |

## Primary workload schema (`carboniq_full_integrated_workload.csv`)

| Column | Type | Description |
|---|---|---|
| `id_job` | int | Slurm job identifier |
| `partition` | str | Scheduler partition (normal / gaia / test) |
| `job_type` | str | OTHER / LLSUB:BATCH / LLSUB:INTERACTIVE / LLMAPREDUCE:MAP |
| `priority` | int | Scheduler priority score |
| `cpus_req` | int | Requested CPUs |
| `nodes_alloc` | int | Allocated nodes |
| `total_gpus_allocated` | int | Allocated GPU devices |
| `totalexecutiontime_sec` | int | Wall-clock execution time |
| `powerusage_watts_avg` | float | Mean GPU power draw (W) |
| `actual_energy_joules` | float | Recorded DCGM energy (J) |
| `actual_energy_kwh` | float | `actual_energy_joules / 3,600,000` |
| `predicted_energy_joules` | float | RF predicted energy (J) |
| `predicted_energy_kwh` | float | `predicted_energy_joules / 3,600,000` |
| `actual_emissions_kg` | float | `actual_energy_kwh × 615.17 / 1000` |
| `actual_emissions_tonnes` | float | `actual_emissions_kg / 1000` |
| `is_anomaly` | int | 0/1 flag from five-rule engine |
| `anomaly_type` | str | Rule code |
| `anomaly_severity` | str | CRITICAL / HIGH / MEDIUM / LOW |

## Device detail schema (`carboniq_full_integrated_detail.csv`, 73 columns)

Adds per-GPU device fields: `Node` (hostname, e.g. `r9170217-n750018`),
`gpu_id`, `powerusage_watts_{avg,max,min}`, `smutilization_pct_*`,
`memoryutilization_pct_*`, `pcie{rx,tx}bandwidth_megabytes_*`,
`maxgpumemoryused_bytes`, `energyconsumed_joules`, plus the scheduler
fields (gres_alloc, queue_time_sec, etc.) and the derived workload fields
above. `workload_instance_id` = `id_job_Node_gpu_id` composite key.

## Carbon feature schema (`national_carbon_features.csv`)

Monthly India grid CO₂ intensity (gCO₂/kWh) with:
`date`, `variable` (CO2 intensity), `value`, `lag_1/3/6/12`, `month`,
`quarter`, `month_sin`, `month_cos`, rolling means.

## Energy conversion constants

| Conversion | Formula |
|---|---|
| J → kWh | `kWh = J / 3,600,000` |
| kWh → kg CO₂ | `kg = kWh × carbon_intensity (gCO₂/kWh) / 1000` |

The carbon intensity (615.1726506 gCO₂/kWh, India national grid average) is
read from `carbon_intensity_reference.csv` at runtime, not hardcoded.

## Data quality notes

1. `mem_req_kb` is missing for some jobs (imputed as `mem_req_kb_imp`).
2. `timelimit` contains a sentinel value `4294967295` (unspecified) —
   handled via `timelimit_unspecified` flag and imputed column.
3. `energyconsumed_joules` is the authoritative recorded value; power×time
   integral is computed separately as a consistency check
   (`expected_energy_joules`).
4. GPU temperature is **not present** in the DCGM export — the 3D twin
   therefore uses power and utilisation, and states this explicitly.
