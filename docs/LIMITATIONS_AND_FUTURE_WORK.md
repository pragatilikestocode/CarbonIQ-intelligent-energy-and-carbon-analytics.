# CarbonIQ — Limitations & Future Work

## Current limitations

### Data & provenance
1. **No live SAS connection.** The backend serves exported CSVs. Live CAS
   or Viya integration would enable real-time re-scoring.
2. **No GPU temperature.** The DCGM export lacks a temperature field, so the
   3D twin uses power/SM-utilisation as thermal proxies and says so.
3. **National-average carbon intensity.** Time-matched grid dispatch data
   was not available; every emissions figure is a national-average estimate.
4. **No labelled anomaly ground truth.** The five-rule engine cannot be
   evaluated as a classifier (no precision/recall/F1/confusion matrix).

### Models
5. **Energy model R² ≈ 0.44.** Requested resources (CPU/GPU/memory/
   timelimit) only weakly determine actual energy; application-level
   features (data volume, code efficiency, actual GPU utilisation during
   execution) would materially improve the model.
6. **Carbon forecast on 71 monthly points.** Tree models overfit; Ridge was
   selected. Re-train as data accumulates.
7. **Training vs test labelling.** The original SAS carbon metrics were
   training-set metrics; this has been corrected in the UI and docs, but
   the underlying SAS export files remain unchanged.

### Platform
8. **Optimization is a scenario, not a measurement.** The −10 % saving is
   applied uniformly to recorded energy and labelled as illustrative.
9. **The 3D rack layout is illustrative geometry.** Rack telemetry values
   are real aggregates, but the physical arrangement is representative.
10. **No authentication.** The API is read-only and public; for a real
    deployment add an API gateway, rate limiting and (if needed) OAuth.
11. **Datasets are cached in memory** (~120 MB). A database (DuckDB,
    PostgreSQL) would be needed for multi-instance scaling.
12. **Deployment not yet executed.** CI is ready; the deploy workflow
    requires provider secrets (see DEPLOYMENT_GUIDE.md).

## Future work

### Short term
- [ ] Label a sample of anomalies (domain-expert review) to compute
      precision/recall for the rule engine and calibrate thresholds.
- [ ] Add per-workload GPU utilisation statistics to the energy model
      features (likely the single biggest accuracy win).
- [ ] Add time-matched carbon intensity (regional/hourly dispatch data).
- [ ] Real DVFS/scheduling optimization modelling to replace the uniform
      −10 % scenario with workload-specific savings estimates.
- [ ] Frontend unit tests (Vitest) and component visual regression.
- [ ] Add gunicorn deployment + reverse-proxy rate limiting.

### Medium term
- [ ] Live SAS Viya / CAS integration for re-scoring on arrival of new
      telemetry (the API contract already isolates this).
- [ ] Migrate CSV serving to DuckDB for larger-than-memory datasets and
      SQL filtering.
- [ ] Model drift monitoring: schedule `run_energy_experiments.py` on new
      data and alert on test-metric degradation.
- [ ] User authentication and role-based access (viewer / analyst).
- [ ] Multi-cluster support (rack-level dashboards per site).

### Long term
- [ ] Carbon-aware scheduling simulation: shift workloads in time to
      low-intensity grid hours and quantify realistic savings
      (the `shifted_emissions_kg` fields already exist in the detail CSV).
- [ ] GPU-level thermal model if temperature telemetry becomes available.
- [ ] Emissions accounting aligned with GHG Protocol Scope 2 location- and
      market-based methods.
