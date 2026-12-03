"""
CarbonIQ Complete Project Explanation & Viva Preparation PDF Generator
Output: docs/CarbonIQ_Complete_Project_Explanation.pdf
"""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether, BaseDocTemplate, Frame, PageTemplate
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT  = os.path.join(ROOT, "docs", "CarbonIQ_Complete_Project_Explanation.pdf")
W, H = A4

# ── Colours ──────────────────────────────────────────────────────────────────
CYAN   = colors.HexColor("#00f5ff")
DARK   = colors.HexColor("#05070f")
SLATE  = colors.HexColor("#1e293b")
AMBER  = colors.HexColor("#f59e0b")
GREEN  = colors.HexColor("#10b981")
RED    = colors.HexColor("#ef4444")
GREY   = colors.HexColor("#64748b")
D_GREY = colors.HexColor("#94a3b8")
WHITE  = colors.white
BLACK  = colors.black
HEADER = colors.HexColor("#0f172a")
LBG    = colors.HexColor("#f0f9ff")
AMBBG  = colors.HexColor("#fffbeb")

# ── Styles ───────────────────────────────────────────────────────────────────
ss = getSampleStyleSheet()
def S(n, **kw):
    base = ss[n] if n in ss else ss["Normal"]
    return ParagraphStyle(f"_{n}", parent=base, **kw)

BODY  = S("Normal", fontSize=10.5, leading=16, alignment=TA_JUSTIFY, spaceBefore=3, textColor=BLACK)
BODYL = S("Normal", fontSize=10.5, leading=16, alignment=TA_LEFT, spaceBefore=3, textColor=BLACK)
H1    = S("Heading1", fontSize=20, leading=26, textColor=HEADER, spaceBefore=20, spaceAfter=8, fontName="Helvetica-Bold")
H2    = S("Heading2", fontSize=15, leading=22, textColor=HEADER, spaceBefore=16, spaceAfter=6, fontName="Helvetica-Bold")
H3    = S("Heading3", fontSize=12, leading=18, textColor=colors.HexColor("#1e3a5f"), spaceBefore=12, spaceAfter=4, fontName="Helvetica-Bold")
H4    = S("Heading4", fontSize=10.5, leading=14, textColor=colors.HexColor("#334155"), spaceBefore=8, spaceAfter=2, fontName="Helvetica-Bold")
CODE  = S("Code", fontSize=8.5, leading=12, fontName="Courier", textColor=colors.HexColor("#1e3a5f"),
          backColor=LBG, borderPadding=6, leftIndent=10, spaceBefore=4, spaceAfter=4)
QSTYLE= S("Normal", fontSize=10.5, leading=16, alignment=TA_LEFT, spaceBefore=8, textColor=HEADER, fontName="Helvetica-Bold")
ASTYLE= S("Normal", fontSize=10, leading=15, alignment=TA_JUSTIFY, spaceBefore=2, leftIndent=16, textColor=BLACK)
NOTE  = S("Normal", fontSize=9.5, leading=14, textColor=colors.HexColor("#78350f"), backColor=AMBBG, borderPadding=5, leftIndent=8, spaceBefore=4)
BULL  = S("Normal", fontSize=10.5, leading=15, leftIndent=18, bulletIndent=6, spaceBefore=2, textColor=BLACK)
COVER_T = S("Title", fontSize=38, leading=46, textColor=WHITE, alignment=TA_CENTER, fontName="Helvetica-Bold")
COVER_S = S("Normal", fontSize=16, leading=24, textColor=colors.HexColor("#94a3b8"), alignment=TA_CENTER)
COVER_C = S("Normal", fontSize=14, leading=20, textColor=CYAN, alignment=TA_CENTER, fontName="Helvetica-Bold")
COVER_M = S("Normal", fontSize=11, leading=16, textColor=colors.HexColor("#64748b"), alignment=TA_CENTER)

def P(t, s=BODY):  return Paragraph(t, s)
def SP(n=6):       return Spacer(1, n)
def HR():          return HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#e2e8f0"), spaceAfter=6, spaceBefore=4)
def COD(t):        return Paragraph(t.replace("\n","<br/>").replace(" ","&nbsp;"), CODE)
def NOT(t):        return Paragraph(f"<b>Note:</b> {t}", NOTE)
def BL(items):     return [Paragraph(f"&#8226; {i}", BULL) for i in items]

# ── Header/Footer ────────────────────────────────────────────────────────────
def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(HEADER)
    canvas.rect(1.5*cm, H - 1.5*cm, W - 3*cm, 0.6*cm, fill=1, stroke=0)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(WHITE)
    canvas.drawString(1.7*cm, H - 1.15*cm, "CarbonIQ — Complete Project Explanation & Viva Preparation")
    canvas.drawRightString(W - 1.5*cm, H - 1.15*cm, f"Page {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#e2e8f0"))
    canvas.line(1.5*cm, 1.4*cm, W - 1.5*cm, 1.4*cm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GREY)
    canvas.drawString(1.5*cm, 1.1*cm, "CarbonIQ Academic Project  |  VIT — Vellore Institute of Technology")
    canvas.drawRightString(W - 1.5*cm, 1.1*cm, f"{doc.page}")
    canvas.restoreState()

def on_cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(HEADER)
    canvas.rect(0, 0, W, H, fill=1, stroke=0)
    canvas.setFillColor(CYAN)
    canvas.rect(0, H*0.42, W, 0.08*cm, fill=1, stroke=0)
    canvas.setFillColor(AMBER)
    canvas.rect(0, H*0.42 - 0.14*cm, W, 0.06*cm, fill=1, stroke=0)
    canvas.restoreState()

def dt(headers, rows, widths=None):
    data = [[Paragraph(h, S("Normal", fontSize=9, fontName="Helvetica-Bold", textColor=WHITE)) for h in headers]]
    for r in rows:
        data.append([Paragraph(str(c), S("Normal", fontSize=8.5, leading=12)) for c in r])
    ts = TableStyle([
        ("BACKGROUND", (0,0),(-1,0), HEADER),
        ("TEXTCOLOR",  (0,0),(-1,0), WHITE),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.HexColor("#f8fafc"), WHITE]),
        ("GRID",       (0,0),(-1,-1), 0.5, colors.HexColor("#e2e8f0")),
        ("VALIGN",     (0,0),(-1,-1), "TOP"),
        ("TOPPADDING", (0,0),(-1,-1), 4),
        ("BOTTOMPADDING",(0,0),(-1,-1), 4),
        ("LEFTPADDING",(0,0),(-1,-1), 5),
    ])
    cw = widths or [(W - 3*cm)/len(headers)]*len(headers)
    t = Table(data, colWidths=cw, repeatRows=1)
    t.setStyle(ts)
    return t

def qa(q, a):
    return [Paragraph(f"<b>Q:</b> {q}", QSTYLE), Paragraph(f"<b>A:</b> {a}", ASTYLE), SP(4)]

# ═══════════════════════════════════════════════════════════════════════════
# BUILD STORY
# ═══════════════════════════════════════════════════════════════════════════
story = []

# ── COVER PAGE ─────────────────────────────────────────────────────────────
story += [
    SP(H * 0.08),
    Paragraph("CARBONIQ", COVER_T),
    SP(8),
    Paragraph("AI-Powered GPU Data Center Energy &amp; Carbon Intelligence", COVER_S),
    SP(30),
    Paragraph("Complete Project Explanation &amp; Viva Preparation", COVER_C),
    SP(12),
    Paragraph("docs/CarbonIQ_Complete_Project_Explanation.pdf", COVER_M),
    SP(24),
    Paragraph("Academic Project — Vellore Institute of Technology (VIT)", COVER_M),
    SP(8),
    Paragraph("Three-Member Team | SAS Viya | Python FastAPI | React TypeScript | Three.js", COVER_M),
    SP(8),
    Paragraph("November 2026", COVER_M),
    SP(H * 0.04),
    Table([[
        Paragraph("<b>Member 1</b><br/>Data Preprocessing<br/>&amp; Pipeline", S("Normal", fontSize=10, alignment=TA_CENTER, textColor=colors.HexColor("#93c5fd"))),
        Paragraph("<b>Member 2</b><br/>GPU Energy<br/>Intelligence (RF)", S("Normal", fontSize=10, alignment=TA_CENTER, textColor=colors.HexColor("#fcd34d"))),
        Paragraph("<b>Member 3</b><br/>Carbon<br/>Intelligence", S("Normal", fontSize=10, alignment=TA_CENTER, textColor=colors.HexColor("#6ee7b7"))),
    ]], colWidths=[5.8*cm]*3, style=TableStyle([
        ("BACKGROUND",(0,0),(0,0),colors.HexColor("#1e3a5f")),
        ("BACKGROUND",(1,0),(1,0),colors.HexColor("#3b2800")),
        ("BACKGROUND",(2,0),(2,0),colors.HexColor("#052e16")),
        ("BOX",(0,0),(-1,-1),1,colors.HexColor("#334155")),
        ("INNERGRID",(0,0),(-1,-1),1,colors.HexColor("#334155")),
        ("TOPPADDING",(0,0),(-1,-1),12),
        ("BOTTOMPADDING",(0,0),(-1,-1),12),
    ])),
    SP(H * 0.06),
    PageBreak(),
]

# ── TABLE OF CONTENTS ──────────────────────────────────────────────────────
story += [
    P("Table of Contents", H1),
    HR(),
    P("1.&nbsp;&nbsp;Project Introduction — What CarbonIQ Is, In Simple Language", BODY),
    P("2.&nbsp;&nbsp;Complete Project Structure — Every File Explained", BODY),
    P("3.&nbsp;&nbsp;Member 1 — GPU Workload Data Module", BODY),
    P("4.&nbsp;&nbsp;Member 2 — GPU Energy Intelligence (Random Forest)", BODY),
    P("5.&nbsp;&nbsp;Member 3 — Carbon Intelligence Module", BODY),
    P("6.&nbsp;&nbsp;The Central SAS Integration Program", BODY),
    P("7.&nbsp;&nbsp;Complete Dataset Dictionary", BODY),
    P("8.&nbsp;&nbsp;All Mathematical Formulas Explained", BODY),
    P("9.&nbsp;&nbsp;FastAPI Backend — Every Endpoint Explained", BODY),
    P("10. React Frontend — Every Page and Component", BODY),
    P("11. 3D Digital Twin Architecture", BODY),
    P("12. SAS Visual Analytics and PDF Reports", BODY),
    P("13. Complete System Architecture with Mermaid Diagrams", BODY),
    P("14. Presentation Guide — How to Explain the Project", BODY),
    P("15. Technical Viva Questions — 100+ Questions with Answers", BODY),
    SP(10),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 1 — PROJECT INTRODUCTION
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 1: Project Introduction — What CarbonIQ Is, In Simple Language", H1),
    HR(),
    P("<b>What is CarbonIQ?</b>", H3),
    P("CarbonIQ is an AI-powered web application that analyses, predicts, and communicates the energy consumption and carbon emissions of GPU computing workloads in a high-performance computing (HPC) data centre. It integrates GPU telemetry data collected by NVIDIA DCGM, HPC job scheduler traces from Slurm, national carbon intensity data from the IEA, and machine-learning models trained in SAS Viya to produce a real-time, data-driven intelligence dashboard.", BODY),
    P("<b>What problem does it solve?</b>", H3),
    P("Modern GPU data centres running large machine-learning and HPC workloads consume substantial amounts of electrical energy. The resulting carbon emissions from grid electricity are increasingly subject to regulatory and institutional scrutiny. However, operators of academic HPC clusters typically lack fine-grained per-workload energy measurement, machine-learning models that predict energy before a job runs, a carbon accounting framework that converts energy into emissions, and an accessible dashboard. CarbonIQ addresses each of these gaps.", BODY),
    P("<b>Why do data centres consume significant energy?</b>", H3),
    P("Data centres house thousands of GPUs (like NVIDIA H100 or Tesla V100) that draw 300–700 watts each. A large training run for a deep-learning model may use hundreds of GPUs for hours or days. The total energy consumed is measured in megawatt-hours. This energy comes from the regional electricity grid, which in India is largely powered by fossil fuels (coal, gas), producing significant CO₂ emissions per kilowatt-hour.", BODY),
    P("<b>Why do GPU workloads need energy prediction?</b>", H3),
    P("If we can predict how much energy a job will consume before it runs, we can schedule jobs to run during hours when the grid carbon intensity is lower (e.g., midday when solar is abundant). We can also identify jobs that consume far more energy than expected — these are anomalies. We use a Random Forest machine-learning model trained on historical job metadata (CPU count, GPU count, memory, time limit, partition, job type) to predict energy in Joules.", BODY),
    P("<b>What is carbon intensity?</b>", H3),
    P("Carbon intensity measures how much CO₂ is emitted per unit of electricity generated. It is expressed in grams of CO₂ per kilowatt-hour (gCO₂/kWh). In India, the national average is approximately 615.17 gCO₂/kWh. This means for every kilowatt-hour of electricity consumed, approximately 615 grams of CO₂ are emitted into the atmosphere by power plants.", BODY),
    P("<b>How does energy consumption produce carbon emissions?</b>", H3),
    P("When a GPU draws 400 watts for 2 hours, it consumes 0.8 kWh of electricity. That electricity was generated by power plants — mostly coal and gas in India. Those plants burned fuel and emitted CO₂. The amount of CO₂ is: energy (kWh) × carbon intensity (gCO₂/kWh) ÷ 1000 (to convert grams to kilograms). In our example: 0.8 × 615.17 ÷ 1000 = 0.492 kg CO₂.", BODY),
    P("<b>What does optimization mean in our project?</b>", H3),
    P("We implemented two illustrative optimization scenarios: (1) Algorithmic efficiency — if we improve code efficiency by 10%, energy drops by 10%, and so do emissions. (2) Temporal green shifting — if we move flexible workloads to times when grid carbon intensity is at its minimum (518.52 gCO₂/kWh instead of 615.17), we save additional emissions. Both scenarios are clearly labelled as illustrative, not measured savings.", BODY),
    P("<b>How do all three members' contributions work together?</b>", H3),
    P("<b>Member 1</b> collected raw DCGM GPU telemetry and Slurm scheduler data, cleaned it, engineered ML features (extracting GPU count from gres_req, flagging missing memory, handling unspecified time limits), split the data into train/validation/test by job ID, and imputed missing values with training-set medians. The output is <code>master_dataset_integrated.csv</code> (96,893 rows).", BODYL),
    P("<b>Member 2</b> took Member 1's processed dataset, trained a Random Forest model (PROC HPFOREST, 200 trees, max depth 20) to predict <code>target_energy</code> (the energy consumed by each GPU device instance during a job), validated the model (Test R² = 0.353, MAE = 84,600 J), and scored all 96,893 instances. The output is <code>energy_predictions</code> with the predicted column <code>P_target_energy</code>.", BODYL),
    P("<b>Member 3</b> imported the same master dataset and the national carbon intensity data, calculated Scope 2 emissions (1,634.73 kg CO₂ from 2,657.35 kWh), trained Gradient Boosting and Random Forest models to forecast future carbon intensity, and implemented the 10% optimization scenario. The output is <code>gpu_emissions_summary.csv</code> and <code>carbon_optimization_summary.csv</code>.", BODYL),
    P("<b>The integration program</b> (<code>integration/carboniq_full_integration.sas</code>) merges all three members' outputs by <code>id_job</code>, applies the five-rule anomaly detection engine, computes final emissions and optimization at the per-instance level, aggregates to workload level, and exports the final CSVs consumed by the FastAPI backend.", BODYL),
    SP(8),
    P("<b>End-to-end example: How a single GPU workload moves through the system</b>", H3),
    P("Consider job <code>id_job = 1055011</code>, submitted to the <code>gaia</code> partition:", BODY),
    SP(4),
] + BL([
    "<b>Step 1 (Member 1):</b> DCGM records energyconsumed_joules = 0 for one GPU device during this job. Slurm records partition=gaia, job_type=OTHER, cpus_req=1, priority=10213. Member 1's programs merge these into master_dataset_integrated.csv.",
    "<b>Step 2 (Member 2):</b> The Random Forest model receives features {cpus_req=1, requested_gpu_count=1, priority=10213, job_type=OTHER, partition=gaia} and predicts P_target_energy = 96,079 J. The model thinks this job should have consumed ~96,079 J of energy.",
    "<b>Step 3 (Integration anomaly):</b> The integration program compares: actual_energy = 0 J but powerusage_watts_avg = 24.981 W. Rule 1 fires: ZERO_ENERGY_ACTIVE_POWER. The job had active power draw but zero recorded energy — a sensor telemetry drop. Severity: HIGH.",
    "<b>Step 4 (Member 3):</b> Since actual energy = 0, actual emissions = 0 kg. But predicted emissions = 0.0164 kg CO₂ (from the predicted 96,079 J → 0.0267 kWh × 615.17 / 1000). The integration program labels this as ZERO_ENERGY_WORKLOAD.",
    "<b>Step 5 (FastAPI):</b> The backend reads carboniq_full_integrated_workload.csv. The /api/anomalies/workloads endpoint returns this job with anomaly_type=ZERO_ENERGY_ACTIVE_POWER, severity=HIGH.",
    "<b>Step 6 (React):</b> The Anomaly Detection page shows this in the anomalous workload table. The user sees: Job 1055011, Partition gaia, Recorded Energy 0.0000 kWh, Anomaly Type ZERO_ENERGY_ACTIVE_POWER, Severity HIGH.",
])
story += [SP(8), PageBreak()]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 2 — COMPLETE PROJECT STRUCTURE
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 2: Complete Project Structure — Every File Explained", H1),
    HR(),
    P("The repository is organized into the following major directories. Below is the complete structure with the purpose of every important file.", BODY),
    SP(6),
    P("<b>Root-level SAS Programs (Member 1 — Data Preprocessing)</b>", H3),
] + [
    P(f"<b>Program {n}.sas</b> — Member 1's sequential data preprocessing pipeline. Step {n} of {desc}.", BODYL)
    for n, desc in [
        (1, "6: PROC IMPORT of the raw GPU dataset, PROC CONTENTS verification, row count check"),
        (2, "6: DATA step creates ML_FEATURE_AUDIT — extracts target_energy from energyconsumed_joules, extracts requested_gpu_count from gres_req, creates memory_missing_flag and timelimit_unspecified flags, cleans timelimit sentinel (4294967295 → null). PROC MEANS + PROC FREQ for feature distributions"),
        (3, "6: GPU request validation — compares requested_gpu_count against gres_req parsed value. PROC FREQ + PROC SQL to verify allocation match rates"),
        (4, "6: DATA step creates FINAL_ML_DATA — removes missing or negative targets, creates log_energy = LOG(1 + target_energy). This is the clean dataset before splitting"),
        (5, "6: Train/validation/test split — PROC SORT NODUPKEY on id_job, CALL STREAMINIT(20261114), RAND('UNIFORM') < 0.70 = TRAIN, < 0.85 = VALIDATION, else TEST. MERGE split back to full dataset"),
        (6, "6: Median imputation — PROC SQL computes TRAIN-only medians for mem_req_kb and clean_timelimit into macro variables &MED_MEM and &MED_TIMELIMIT. DATA step creates ML_MODEL_READY with mem_req_kb_imp and clean_timelimit_imp columns"),
    ]
] + [
    SP(4),
    P("<b>SAS Program.sas / Testing.sas</b> — GitHub connection test programs. Not part of the project pipeline. Create a simple student dataset to verify SAS can run and export CSV.", BODYL),
    SP(6),
    P("<b>member_2_module_1_gpu_energy/ — Member 2's Random Forest Pipeline</b>", H3),
    P("<b>01_data_preparation/member2_data_import.sas</b> — PROC IMPORT for ML_MODEL_READY.csv and FINAL_ML_DATA.csv into permanent SAS library gpu. PROC CONTENTS and PROC SQL row-count verification.", BODYL),
    P("<b>01_data_preparation/ML_MODEL_READY.csv</b> — 96,893 rows, 15 columns. The final ML-ready dataset with imputed features and data_split labels. Input to PROC HPFOREST.", BODYL),
    P("<b>01_data_preparation/FINAL_ML_DATA.csv</b> — 96,893 rows, 12 columns. Clean dataset before imputation and split. Contains log_energy but no data_split column.", BODYL),
    P("<b>02_model_training/gpu_energy_target_inspection.sas</b> — PROC MEANS on target_energy (n, mean, median, std, min, p25, p75, max) + PROC CONTENTS. Sanity check before training.", BODYL),
    P("<b>02_model_training/rf_model_training.sas</b> — The core training program. PROC HPFOREST with maxtrees=200, maxdepth=20, leafsize=1, seed=12345. Target: target_energy (interval). 5 interval inputs: cpus_req, requested_gpu_count, mem_req_kb_imp, priority, clean_timelimit_imp. 4 nominal inputs: memory_missing_flag, timelimit_unspecified, job_type, partition. Saves model binary to rf_model_raw_200.bin.", BODYL),
    P("<b>03_model_validation/rf_model_validation.sas</b> — PROC HP4SCORE on VALIDATION and TEST splits using the saved model binary. Computes residual, absolute_error, squared_error. SQL macro calculates MAE = mean(absolute_error), RMSE = sqrt(mean(squared_error)), R² = 1 - SS_res/SS_tot. Exports rf_model_performance.csv and rf_test_predictions.csv.", BODYL),
    P("<b>04_model_scoring/rf_model_scoring.sas</b> — PROC HP4SCORE on FINAL_ML_DATA_READY (all 96,893 rows) using the model binary. Output: gpu.ENERGY_PREDICTIONS with P_target_energy column.", BODYL),
    SP(6),
    P("<b>member_3_module_2_carbon_intelligence/ — Member 3's Carbon Intelligence Pipeline</b>", H3),
    P("<b>01_data_preparation/import_datasets.sas</b> — PROC IMPORT for national_carbon_features.csv (→ carbon.national_carbon) and master_dataset_integrated.csv (→ carbon.gpu_data). PROC CONTENTS + PROC SQL row-count verification.", BODYL),
    P("<b>02_carbon_analysis/carbon_trend_analysis.sas</b> — PROC SORT by date, PROC MEANS descriptive statistics (n, mean, median, std, min, max, q1, q3), PROC SGPLOT time-series with markers, PROC SQL year-wise summary (year, months, avg/min/max intensity).", BODYL),
    P("<b>02_carbon_analysis/arima_model.sas</b> — PROC ARIMA with identify var=value(1), estimate p=1 q=1 method=ml, forecast lead=12. Produces 12-month-ahead carbon intensity forecast saved to carbon.arima_forecast.", BODYL),
    P("<b>03_emissions_calculation/gpu_emissions_calculation.sas</b> — DATA step: energy_kwh = energyconsumed_joules / 3600000. Deletes missing/zero energy rows. carbon_intensity = 615.1726506. emissions_kg = energy_kwh * carbon_intensity / 1000. emissions_tonnes = emissions_kg / 1000. PROC MEANS summary → exports gpu_emissions_summary.csv.", BODYL),
    P("<b>04_machine_learning/random_forest_model.sas</b> — PROC SORT by date, filters complete lag features, PROC FOREST seed=12345 maxdepth=5 ntree=200. Inputs: lag_1, lag_3, lag_6, lag_12, month, quarter, month_sin, month_cos. Target: value (interval).", BODYL),
    P("<b>04_machine_learning/gradient_boosting_model.sas</b> — PROC GRADBOOST seed=12345 ntrees=200 maxdepth=3. Same inputs/target as the RF model. ODS output FitStatistics.", BODYL),
    P("<b>05_optimization/carbon_optimization.sas</b> — DATA step: energy_kwh conversion, emissions_kg calculation, optimized_energy_kwh = energy_kwh * 0.90 (10% scenario), emissions_saved_kg = emissions_kg - optimized_emissions_kg. PROC MEANS sum → exports carbon_optimization_summary.csv.", BODYL),
    SP(6),
    P("<b>integration/carboniq_full_integration.sas — The Master Integration Program</b>", H3),
    P("This 7-section SAS program is the heart of the project. It connects all three members' outputs. See Chapter 6 for a line-by-line explanation.", BODYL),
    SP(6),
    P("<b>backend/main.py — FastAPI Backend</b>", H3),
    P("Single-file Python backend (~620 lines). 19 REST endpoints. Caches 74,849-row and 96,893-row DataFrames at startup. Reads CSVs from outputs/ and data/processed/. Serves PDFs from visualizations/. See Chapter 9 for full details.", BODYL),
    SP(6),
    P("<b>dashboard/frontend/ — React TypeScript Frontend</b>", H3),
    P("Vite 5.2 + React 18.3 + TypeScript 5.4. 8 navigation tabs. Charts via Recharts. 3D scene via Three.js / @react-three/fiber. Dark glassmorphic theme via Tailwind CSS 3.4. See Chapter 10 for full details.", BODYL),
    SP(6),
    P("<b>data/processed/ — Processed Datasets</b>", H3),
    P("<b>master_dataset_integrated.csv</b> — 96,893 rows, 47 columns. The foundational merged DCGM+Slurm dataset produced by Member 1.", BODYL),
    P("<b>national_carbon_features.csv</b> — 83 rows, 32 columns. India monthly CO₂ intensity Jan 2019 – Nov 2025, with lag features and rolling statistics.", BODYL),
    P("<b>state_carbon_features.csv</b> — 2,958 rows, 35 columns. State-level CO₂ intensity for all Indian states.", BODYL),
    SP(6),
    P("<b>outputs/ — SAS-Generated CSV Exports</b>", H3),
    P("Contains 12+ CSV files produced by the SAS pipeline. These are the files the FastAPI backend reads. See Chapter 7 for the complete dataset dictionary.", BODYL),
    SP(6),
    P("<b>visualizations/ — SAS Visual Analytics PDF Exports</b>", H3),
    P("Contains one PDF: 'GPU Energy Prediction Dashboard on 15 Nov 2026.pdf' (4.8 MB). Served by the backend at /api/reports/file/ endpoint. Displayed in the SAS Visual Analytics tab.", BODYL),
    SP(8),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 3 — MEMBER 1: GPU WORKLOAD DATA MODULE
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 3: Member 1 — GPU Workload Data Module", H1),
    HR(),
    P("Member 1's job is to take raw GPU telemetry data and Slurm job scheduler records, clean them, engineer machine-learning features, split the data for training/validation/testing, and produce the final dataset that Member 2 uses to train the Random Forest model.", BODY),
    SP(6),
    P("<b>3.1 Dataset Source and Structure</b>", H3),
    P("The primary input is a merged dataset of two data sources:", BODY),
] + BL([
    "<b>DCGM (NVIDIA Data Center GPU Manager):</b> Collects per-GPU metrics like energyconsumed_joules, powerusage_watts_avg/max/min, smutilization_pct_avg/max/min, memoryutilization_pct, pcierxbandwidth, pcietxbandwidth, maxgpumemoryused_bytes, totalexecutiontime_sec. One row per GPU device per job execution.",
    "<b>Slurm Scheduler:</b> Records job-level metadata: id_job, partition (normal/gaia/test), job_type (OTHER, LLSUB:BATCH, LLSUB:INTERACTIVE, LLMAPREDUCE:MAP), priority, cpus_req, gres_req (GPU resource request like 'gpu:volta:1'), mem_req, timelimit, time_start/time_end, state, nodes_alloc.",
])
story += [
    SP(6),
    P("<b>3.2 Master Dataset: master_dataset_integrated.csv</b>", H3),
    P("<b>Location:</b> data/processed/master_dataset_integrated.csv<br/><b>Rows:</b> 96,893<br/><b>Columns:</b> 47<br/><b>Type:</b> Generated by Member 1's preprocessing pipeline<br/><b>Used by:</b> Member 2 (RF training), Member 3 (emissions calculation), Integration program", BODY),
    SP(4),
    P("<b>Key columns and their meanings:</b>", H4),
    dt(
        ["Column", "Type", "Unit", "Meaning"],
        [
            ["Node", "string", "—", "HPC compute node hostname (e.g., r9170217-n750018)"],
            ["energyconsumed_joules", "float", "Joules", "DCGM-measured GPU energy for this device instance"],
            ["powerusage_watts_avg", "float", "Watts", "Average GPU power draw during job"],
            ["powerusage_watts_max", "float", "Watts", "Peak power during job"],
            ["smutilization_pct_avg", "float", "%", "Average SM (Streaming Multiprocessor) utilization"],
            ["totalexecutiontime_sec", "float", "seconds", "Total GPU execution time"],
            ["id_job", "int64", "—", "Slurm job ID — the unique join key"],
            ["gpu_id", "int", "—", "GPU device index within the node (0-based)"],
            ["cpus_req", "float", "—", "Number of CPUs requested by job"],
            ["partition", "string", "—", "Slurm partition: normal, gaia, or test"],
            ["job_type", "string", "—", "Scheduler job type (OTHER, LLSUB:BATCH, etc.)"],
            ["priority", "float", "—", "Slurm job priority (higher = more urgent)"],
            ["gres_req", "string", "—", "Generic resource request (e.g., gpu:volta:1)"],
            ["gpu_count", "float", "—", "Number of GPUs allocated"],
            ["mem_req_kb", "float", "KB", "Memory requested in KB. Missing when unspecified."],
            ["timelimit", "float", "seconds", "Job wall-time limit. 4294967295 = unspecified sentinel."],
            ["mem_req_unspecified", "int", "flag", "1 if memory not explicitly requested"],
        ],
        widths=[4.2*cm, 2.0*cm, 1.8*cm, 8*cm]
    ),
    SP(6),
    NOT("The time_start/time_end columns show 1970 dates. These are artefacts of the HPC export format and do not indicate incorrect data. The energy measurements themselves are valid."),
    SP(8),
    P("<b>3.3 The Six Preprocessing Programs (Programs 1–6.sas)</b>", H3),
    SP(4),
    P("<b>Program 1.sas — Data Import and Verification</b>", H4),
    P("PROC IMPORT reads the raw GPU CSV into WORK.GPU_DATA. PROC CONTENTS verifies the structure. PROC SQL counts total records.", BODY),
    SP(4),
    P("<b>Program 2.sas — ML Feature Audit</b>", H4),
    P("Creates WORK.ML_FEATURE_AUDIT with engineered features:", BODY),
    COD("/* Target variable */\ntarget_energy = energyconsumed_joules;\n/* Extract GPU count from gres_req string */\nrequested_gpu_count = INPUT(SCAN(STRIP(gres_req), -1, ':'), BEST32.);\n/* Missing memory indicator */\nmemory_missing_flag = mem_req_unspecified;\n/* Time-limit sentinel detection */\nIF timelimit = 4294967295 THEN timelimit_unspecified = 1;\nELSE timelimit_unspecified = 0;\n/* Clean time limit */\nIF timelimit_unspecified = 1 THEN clean_timelimit = .;\nELSE clean_timelimit = timelimit;"),
    P("Also runs PROC MEANS (numeric feature summary), PROC FREQ (categorical distributions), PROC SQL (target verification — counts missing, zero, and negative energy records).", BODY),
    SP(4),
    P("<b>Program 3.sas — GPU Request Validation</b>", H4),
    P("Validates that requested_gpu_count extracted from gres_req matches the gpu_count column. Creates allocation_match flag. PROC FREQ + PROC SQL verify match rates.", BODY),
    SP(4),
    P("<b>Program 4.sas — Final ML Dataset</b>", H4),
    P("Creates FINAL_ML_DATA: removes missing or negative target_energy, creates log_energy = LOG(1 + target_energy). This is the clean dataset before splitting.", BODY),
    SP(4),
    P("<b>Program 5.sas — Train/Validation/Test Split</b>", H4),
    P("The split is done at the <b>job level</b>, not the observation level. Each unique id_job is assigned to one split:", BODY),
    COD("CALL STREAMINIT(20261114);\nrandom_value = RAND(\"UNIFORM\");\nIF random_value < 0.70 THEN data_split = \"TRAIN\";\nELSE IF random_value < 0.85 THEN data_split = \"VALIDATION\";\nELSE data_split = \"TEST\";"),
    P("All GPU device instances for the same job inherit the same split label. This prevents data leakage — the model cannot 'memorise' a job from training and see it again in validation.", BODY),
    SP(4),
    P("<b>Program 6.sas — Median Imputation</b>", H4),
    P("Missing values in mem_req_kb and clean_timelimit are imputed with <b>training-set medians only</b> (not full-dataset medians — this prevents data leakage from validation/test into training):", BODY),
    COD("PROC SQL NOPRINT;\n    SELECT MEDIAN(mem_req_kb), MEDIAN(clean_timelimit)\n    INTO :MED_MEM, :MED_TIMELIMIT\n    FROM WORK.ML_SPLIT_DATA\n    WHERE data_split = \"TRAIN\";\nQUIT;\n\nDATA WORK.ML_MODEL_READY;\n    SET WORK.ML_SPLIT_DATA;\n    mem_req_kb_imp = mem_req_kb;\n    clean_timelimit_imp = clean_timelimit;\n    IF MISSING(mem_req_kb_imp) THEN mem_req_kb_imp = &MED_MEM;\n    IF MISSING(clean_timelimit_imp) THEN clean_timelimit_imp = &MED_TIMELIMIT;\nRUN;"),
    SP(4),
    P("<b>3.4 Outputs of Member 1's Pipeline</b>", H3),
] + BL([
    "<b>master_dataset_integrated.csv</b> — 96,893 rows, 47 columns. The merged DCGM+Slurm dataset. Used by Members 2 and 3.",
    "<b>FINAL_ML_DATA.csv</b> — 96,893 rows, 12 columns. Clean ML features before imputation and split.",
    "<b>ML_MODEL_READY.csv</b> — 96,893 rows, 15 columns. Final ML-ready dataset with imputed features and data_split labels. Input to PROC HPFOREST.",
])
story += [SP(8), PageBreak()]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 4 — MEMBER 2: GPU ENERGY INTELLIGENCE
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 4: Member 2 — GPU Energy Intelligence (Random Forest)", H1),
    HR(),
    P("Member 2's job is to build a machine-learning model that can predict how much energy a GPU workload will consume, given the job's metadata (CPUs, GPUs, memory, time limit, partition, job type). The model is trained in SAS Viya using PROC HPFOREST (High-Performance Random Forest).", BODY),
    SP(6),
    P("<b>4.1 What is a Random Forest?</b>", H3),
    P("A Random Forest is an ensemble machine-learning algorithm that combines many decision trees to make a prediction. Here is how it works, explained from scratch:", BODY),
    SP(4),
    P("<b>Decision Trees:</b> A decision tree is like a flowchart that asks a series of yes/no questions about the input features and arrives at a prediction. For example: 'Is cpus_req > 4? If yes, is priority > 10000? If yes, predict 200,000 J.' Each 'leaf' of the tree contains a prediction value (for regression, the average of all training examples that reach that leaf).", BODY),
    SP(4),
    P("<b>Bootstrap Sampling:</b> Instead of training one tree on all data, Random Forest trains N trees, each on a random sample of the data drawn <i>with replacement</i> (bootstrap). This means some training examples appear multiple times in a tree's training set, and others are left out (these 'out-of-bag' samples can be used for validation).", BODY),
    SP(4),
    P("<b>Random Feature Selection:</b> At each split point in each tree, only a random subset of features is considered. This prevents all trees from always splitting on the same dominant feature (e.g., cpus_req), making the forest more diverse and less prone to overfitting.", BODY),
    SP(4),
    P("<b>Ensemble Prediction:</b> For regression, the final prediction is the <b>average</b> of all N trees' individual predictions. This averaging reduces variance and makes the model more robust than any single tree.", BODY),
    SP(6),
    P("<b>4.2 The Actual SAS PROC HPFOREST Code</b>", H3),
    P("<b>File:</b> member_2_module_1_gpu_energy/02_model_training/rf_model_training.sas", BODY),
    COD("proc hpforest\n    data=gpu.ML_MODEL_READY\n    (where=(upcase(data_split)='TRAIN'))\n    maxtrees=200\n    maxdepth=20\n    leafsize=1\n    seed=12345;\n\n    target target_energy / level=interval;\n\n    input cpus_req requested_gpu_count\n          mem_req_kb_imp priority clean_timelimit_imp\n          / level=interval;\n\n    input memory_missing_flag timelimit_unspecified\n          job_type partition\n          / level=nominal;\n\n    id id_job;\n\n    save file=\"/export/.../rf_model_raw_200.bin\";\nrun;"),
    SP(4),
    P("<b>Parameter explanations:</b>", H4),
    dt(
        ["Parameter", "Value", "Meaning"],
        [
            ["data", "ML_MODEL_READY (TRAIN)", "Uses only rows where data_split='TRAIN' — the 70% split from Member 1"],
            ["maxtrees", "200", "Builds 200 decision trees. More trees = better averaging but slower. 200 is a good balance."],
            ["maxdepth", "20", "Each tree can have at most 20 levels of splits. Deeper trees capture more complex patterns but may overfit."],
            ["leafsize", "1", "Minimum 1 observation per leaf. Allows very fine-grained predictions but risks overfitting on individual cases."],
            ["seed", "12345", "Random seed for reproducibility. Running the code again with the same seed produces identical results."],
            ["target", "target_energy (interval)", "The variable we are predicting. 'interval' means it is a continuous numeric value (regression, not classification)."],
        ],
        widths=[3*cm, 3.5*cm, 9.5*cm]
    ),
    SP(6),
    P("<b>Input features (what the model uses to predict energy):</b>", H4),
    dt(
        ["Feature", "Level", "Type", "Meaning"],
        [
            ["cpus_req", "interval", "numeric", "Number of CPUs requested"],
            ["requested_gpu_count", "interval", "numeric", "Number of GPUs requested (extracted from gres_req)"],
            ["mem_req_kb_imp", "interval", "numeric", "Memory requested in KB (imputed with training median)"],
            ["priority", "interval", "numeric", "Slurm job priority"],
            ["clean_timelimit_imp", "interval", "numeric", "Wall-time limit in seconds (imputed with training median)"],
            ["memory_missing_flag", "nominal", "binary", "1 if memory was not specified"],
            ["timelimit_unspecified", "nominal", "binary", "1 if time limit was the sentinel value"],
            ["job_type", "nominal", "categorical", "OTHER, LLSUB:BATCH, LLSUB:INTERACTIVE, LLMAPREDUCE:MAP"],
            ["partition", "nominal", "categorical", "normal, gaia, test"],
        ],
        widths=[4*cm, 2*cm, 2.5*cm, 7.5*cm]
    ),
    SP(6),
    P("<b>4.3 Model Validation</b>", H3),
    P("<b>File:</b> member_2_module_1_gpu_energy/03_model_validation/rf_model_validation.sas", BODY),
    P("The saved model binary is loaded and used to score the VALIDATION and TEST splits:", BODY),
    COD("proc hp4score\n    data=gpu.ML_MODEL_READY\n    (where=(upcase(data_split)='VALIDATION'));\n    score file=\".../rf_model_raw_200.bin\"\n    out=work.rf_validation_scored;\nrun;"),
    P("Then a macro computes the three evaluation metrics:", BODY),
    COD("data work.errors;\n    set &input;\n    residual = target_energy - P_target_energy;\n    absolute_error = abs(residual);\n    squared_error = residual**2;\nrun;\n\n/* R² = 1 - SS_res / SS_tot */\ncase\n    when sum((target_energy-&actual_mean)**2)>0\n    then 1-sum(squared_error)/sum((target_energy-&actual_mean)**2)\n    else .\nend as R_Squared"),
    SP(6),
    P("<b>4.4 Actual Model Performance Results</b>", H3),
    P("<b>File:</b> outputs/module_1_gpu_energy/rf_model_performance.csv", BODY),
    dt(
        ["Data Split", "Observations", "MAE (Joules)", "RMSE (Joules)", "R²"],
        [
            ["VALIDATION", "14,744", "84,720.99", "135,665.29", "0.36830"],
            ["TEST", "14,633", "84,599.87", "135,612.20", "0.35335"],
        ],
        widths=[3*cm, 3*cm, 3.5*cm, 3.5*cm, 3*cm]
    ),
    SP(6),
    P("<b>What do these numbers mean?</b>", H4),
    P("<b>MAE (Mean Absolute Error) = 84,600 J:</b> On average, the model's prediction is off by about 84,600 Joules. Given that energies range from 0 to 528,000 J, an average error of 84,600 J is moderate — it is about 16% of the maximum.", BODY),
    P("<b>RMSE (Root Mean Square Error) = 135,612 J:</b> This penalises large errors more than small ones. RMSE > MAE means there are some very large prediction errors pulling the RMS up. The RMSE is used as the anomaly threshold: if a prediction residual exceeds 3 × RMSE = 406,836 J, the workload is flagged as a PREDICTION_RESIDUAL_OUTLIER.", BODY),
    P("<b>R² (Coefficient of Determination) = 0.353:</b> The model explains about 35.3% of the variance in GPU energy consumption. The remaining 64.7% is due to factors not captured by the input features (workload intensity, code efficiency, GPU temperature, etc.).", BODY),
    P("<b>Why is R² relatively low?</b> GPU energy spans 4 orders of magnitude — from 0 J (failed/cancelled jobs) to 528,000 J (large batch training). A single regression model struggles with this extreme range without log-transformation or separate models per job type.", BODY),
    SP(6),
    P("<b>4.5 Model Scoring</b>", H3),
    P("<b>File:</b> member_2_module_1_gpu_energy/04_model_scoring/rf_model_scoring.sas", BODY),
    COD("proc hp4score data=gpu.FINAL_ML_DATA_READY;\n    score file=\".../rf_model_raw_200.bin\"\n          out=gpu.ENERGY_PREDICTIONS;\nrun;"),
    P("Scores all 96,893 rows. Output: <code>energy_predictions.sas7bdat</code> with columns target_energy, P_target_energy, _WARN_. The <code>P_target_energy</code> column is the Random Forest's predicted energy value for each GPU device instance.", BODY),
    NOT("The unit of P_target_energy has not been independently verified. The target variable (target_energy) was set equal to energyconsumed_joules by Member 1's Program 2.sas. We treat the predictions as being in Joules because the target was in Joules, but this relationship has not been validated against independent DCGM readings."),
    SP(6),
    P("<b>4.6 Dataset Relationships</b>", H3),
    P("The datasets flow as follows:", BODY),
    COD("master_dataset_integrated.csv (96,893 rows, 47 cols)\n    ↓ Program 2: feature engineering\nFINAL_ML_DATA.csv (96,893 rows, 12 cols)\n    ↓ Program 5: train/val/test split\nML_SPLIT_DATA (temporary)\n    ↓ Program 6: median imputation\nML_MODEL_READY.csv (96,893 rows, 15 cols)\n    ↓ PROC HPFOREST (TRAIN rows only)\nrf_model_raw_200.bin (saved model binary)\n    ↓ PROC HP4SCORE (VALIDATION + TEST rows)\nrf_validation_scored, rf_test_scored\n    ↓ Metrics macro\nrf_model_performance.csv (2 rows: VAL + TEST)\nrf_test_predictions.csv (14,633 rows)\n    ↓ PROC HP4SCORE (ALL rows)\nenergy_predictions.sas7bdat (96,893 rows with P_target_energy)"),
    SP(8),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 5 — MEMBER 3: CARBON INTELLIGENCE
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 5: Member 3 — Carbon Intelligence Module", H1),
    HR(),
    P("Member 3's job is to take the energy data and convert it into carbon emissions, train forecasting models for future carbon intensity, and implement optimization scenarios. Member 3 also brings the external carbon intensity dataset (IEA data for India).", BODY),
    SP(6),
    P("<b>5.1 National Carbon Intensity Dataset</b>", H3),
    P("<b>File:</b> data/processed/national_carbon_features.csv<br/><b>Rows:</b> 83<br/><b>Columns:</b> 32<br/><b>Time range:</b> January 2019 to November 2025<br/><b>Frequency:</b> Monthly<br/><b>Source:</b> International Energy Agency (IEA) data, processed by Member 3", BODY),
    P("Key columns:", BODY),
    dt(
        ["Column", "Type", "Unit", "Meaning"],
        [
            ["date", "string", "—", "First day of month (e.g., 2019-01-01)"],
            ["value", "float", "gCO₂/kWh", "India national power sector CO₂ intensity for that month"],
            ["year", "int", "—", "Year extracted from date"],
            ["month", "int", "—", "Month number (1–12)"],
            ["quarter", "int", "—", "Quarter (1–4)"],
            ["month_sin", "float", "—", "Cyclical encoding: sin(2π×month/12). Captures seasonality."],
            ["month_cos", "float", "—", "Cyclical encoding: cos(2π×month/12). Captures seasonality."],
            ["lag_1", "float", "gCO₂/kWh", "Previous month's intensity"],
            ["lag_3", "float", "gCO₂/kWh", "Intensity 3 months ago"],
            ["lag_6", "float", "gCO₂/kWh", "Intensity 6 months ago"],
            ["lag_12", "float", "gCO₂/kWh", "Intensity 12 months ago (same month last year)"],
            ["rolling_mean_3", "float", "gCO₂/kWh", "3-month rolling average"],
            ["rolling_mean_12", "float", "gCO₂/kWh", "12-month rolling average"],
            ["yoy_pct_change", "float", "%", "Year-over-year percentage change"],
        ],
        widths=[3.5*cm, 1.8*cm, 2.5*cm, 8.2*cm]
    ),
    P("<b>First value:</b> January 2019 = 669.27 gCO₂/kWh<br/><b>Last value:</b> November 2025 = 613.65 gCO₂/kWh<br/><b>Trend:</b> Declining (India's grid is getting slightly cleaner over time)", BODY),
    SP(6),
    P("<b>5.2 Energy and Carbon Emissions Formulas</b>", H3),
    P("<b>File:</b> member_3_module_2_carbon_intelligence/03_emissions_calculation/gpu_emissions_calculation.sas", BODY),
    P("The core formula that converts energy to emissions:", BODY),
    COD("/* Step 1: Convert joules to kilowatt-hours */\nenergy_kwh = energyconsumed_joules / 3600000;\n\n/* Step 2: Apply national average carbon intensity */\ncarbon_intensity = 615.1726506; /* gCO2/kWh */\n\n/* Step 3: Calculate emissions in kg */\nemissions_kg = energy_kwh * carbon_intensity / 1000;\n\n/* Step 4: Convert to tonnes */\nemissions_tonnes = emissions_kg / 1000;"),
    SP(4),
    P("<b>Why divide by 3,600,000?</b> 1 kilowatt-hour = 3,600,000 Joules. This is a physical constant: Power (W) × Time (s) = Energy (J). 1 kW = 1000 W. 1 hour = 3600 s. So 1 kWh = 1000 × 3600 = 3,600,000 J.", BODY),
    P("<b>Why divide by 1000?</b> Carbon intensity is in grams per kWh, but we want emissions in kilograms. 1 kg = 1000 g, so we divide by 1000.", BODY),
    SP(6),
    P("<b>5.3 Actual Emissions Results</b>", H3),
    P("<b>File:</b> outputs/module_2_carbon_intelligence/gpu_emissions_summary.csv", BODY),
    dt(
        ["Metric", "Value", "Unit"],
        [
            ["Valid recorded-energy observations (Jobs)", "91,899", "jobs"],
            ["Total Energy", "2,657.347", "kWh"],
            ["Total Emissions", "1,634.727", "kg CO₂"],
            ["Total Emissions (tonnes)", "1.6347", "tonnes"],
            ["Average Energy per Job", "0.02892", "kWh"],
            ["Average Emissions per Job", "0.01779", "kg CO₂"],
            ["Carbon Intensity Used", "615.1727", "gCO₂/kWh"],
        ],
        widths=[7*cm, 4*cm, 5*cm]
    ),
    NOT("The 91,899 figure excludes 5,005 zero-energy rows (where energyconsumed_joules ≤ 0 or missing). These are removed by the 'if energyconsumed_joules > 0' filter in the SAS code. The national-average carbon intensity (615.17 gCO₂/kWh) is a proxy — it is not time-matched to individual workloads."),
    SP(6),
    P("<b>5.4 Carbon Intensity Forecasting Models</b>", H3),
    P("Member 3 trained three models to forecast future carbon intensity:", BODY),
    SP(4),
    P("<b>5.4.1 ARIMA(1,1,1) Model</b>", H4),
    P("<b>File:</b> member_3_module_2_carbon_intelligence/02_carbon_analysis/arima_model.sas", BODY),
    COD("proc arima data=work.carbon_ts;\n    identify var=value(1);   /* first difference to make stationary */\n    estimate p=1 q=1 method=ml;  /* ARIMA(1,1,1) — 1 autoregressive, 1 moving average */\n    forecast lead=12 id=date interval=month\n        out=carbon.arima_forecast;\nrun;"),
    P("ARIMA = AutoRegressive Integrated Moving Average. The '(1)' after 'value' means first-order differencing (subtracting the previous value) to make the time series stationary (constant mean and variance). p=1 means one autoregressive term (today's value depends on yesterday's). q=1 means one moving-average term (today's value depends on yesterday's forecast error). The model produces a 12-month-ahead forecast.", BODY),
    SP(4),
    P("<b>5.4.2 Random Forest (PROC FOREST)</b>", H4),
    P("<b>File:</b> member_3_module_2_carbon_intelligence/04_machine_learning/random_forest_model.sas", BODY),
    COD("proc forest data=work.rf_data seed=12345 maxdepth=5 ntree=200;\n    input lag_1 lag_3 lag_6 lag_12 month quarter month_sin month_cos / level=interval;\n    target value / level=interval;\nrun;"),
    P("This is a different Random Forest from Member 2's. Member 3's RF predicts <b>carbon intensity</b> (a time-series value), not energy. It uses lag features (past intensity values) and seasonal encoding (month_sin, month_cos) as inputs.", BODY),
    SP(4),
    P("<b>5.4.3 Gradient Boosting (PROC GRADBOOST)</b>", H4),
    P("<b>File:</b> member_3_module_2_carbon_intelligence/04_machine_learning/gradient_boosting_model.sas", BODY),
    COD("proc gradboost data=work.rf_data seed=12345 ntrees=200 maxdepth=3;\n    input lag_1 lag_3 lag_6 lag_12 month quarter month_sin month_cos / level=interval;\n    target value / level=interval;\nrun;"),
    P("Gradient Boosting builds trees sequentially — each new tree corrects the errors of the previous trees. The 'gradient' in the name refers to gradient descent on the loss function. maxdepth=3 keeps trees shallow (weak learners), which is typical for boosting.", BODY),
    SP(6),
    P("<b>5.5 Carbon Model Comparison Results</b>", H3),
    P("<b>File:</b> outputs/module_2_carbon_intelligence/model_training_comparison.csv", BODY),
    dt(
        ["Model", "RMSE", "MAE", "MSE"],
        [
            ["Gradient Boosting", "3.9811", "2.8395", "15.8494"],
            ["Random Forest", "14.5418", "10.8719", "211.4650"],
        ],
        widths=[5*cm, 4*cm, 4*cm, 3*cm]
    ),
    P("<b>Interpretation:</b> Gradient Boosting significantly outperforms Random Forest on carbon intensity forecasting (RMSE 3.98 vs 14.54 — about 3.7× better). This makes sense: Gradient Boosting's sequential error-correction is well-suited to smooth time-series data, while Random Forest's independent-tree averaging is better for high-variance cross-sectional data like the GPU energy prediction problem.", BODY),
    SP(6),
    P("<b>5.6 Optimization Scenario</b>", H3),
    P("<b>File:</b> member_3_module_2_carbon_intelligence/05_optimization/carbon_optimization.sas", BODY),
    COD("/* Illustrative 10% energy reduction scenario */\noptimized_energy_kwh = energy_kwh * 0.90;\n\noptimized_emissions_kg =\n    optimized_energy_kwh * carbon_intensity / 1000;\n\nenergy_saved_kwh =\n    energy_kwh - optimized_energy_kwh;\n\nemissions_saved_kg =\n    emissions_kg - optimized_emissions_kg;"),
    P("<b>Actual results:</b>", BODY),
    dt(
        ["Metric", "Baseline", "Optimized (10%)", "Saved"],
        [
            ["Energy (kWh)", "2,657.35", "2,391.61", "265.73"],
            ["Emissions (kg CO₂)", "1,634.73", "1,471.25", "163.47"],
            ["Reduction", "—", "—", "10.0%"],
        ],
        widths=[4.5*cm, 4*cm, 4*cm, 3.5*cm]
    ),
    NOT("The 10% reduction is an illustrative algorithmic efficiency scenario, not a measured saving. It assumes that code optimisation can reduce energy consumption by 10% without changing the workload's output. No actual optimisation has been applied to the cluster."),
    SP(8),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 6 — THE CENTRAL SAS INTEGRATION
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 6: The Central SAS Integration Program", H1),
    HR(),
    P("<b>File:</b> integration/carboniq_full_integration.sas<br/>This 7-section program is the heart of the project — it connects all three members' outputs, applies the anomaly detection engine, computes final emissions, and exports the CSVs that the FastAPI backend reads.", BODY),
    SP(6),
    P("<b>Section 0: Environment &amp; Path Configuration</b>", H3),
    P("Defines a macro %setup_paths that auto-detects the project root (supports both remote SAS Viya and local relative paths). Allocates 7 SAS libraries:", BODY),
    COD("libname mem1      \"&project_root/data/processed\";\nlibname mem2      \"&project_root/member_2_module_1_gpu_energy\";\nlibname mem3      \"&project_root/member_3_module_2_carbon_intelligence\";\nlibname carboniq  \"&project_root/integration\";\nlibname out_m1    \"&project_root/outputs/module_1_gpu_energy\";\nlibname out_m2    \"&project_root/outputs/module_2_carbon_intelligence\";\nlibname out_root  \"&project_root/outputs\";"),
    SP(6),
    P("<b>Section 1: Member 1 — GPU Workload Data Ingestion</b>", H3),
    P("Imports master_dataset_integrated.csv. Builds a composite unique key:", BODY),
    COD("workload_instance_id = catx('_', put(id_job, z12.), strip(Node), put(gpu_id, z2.));"),
    P("This key uniquely identifies each GPU device instance: <job_id>_<node_name>_<gpu_index>. For example: 0004393785332_r9170217-n750018_0.", BODY),
    P("Converts joules to kWh and computes expected energy (physical integral):", BODY),
    COD("actual_energy_joules = energyconsumed_joules;\nactual_energy_kwh = actual_energy_joules / 3600000;\nexpected_energy_joules = powerusage_watts_avg * totalexecutiontime_sec;"),
    P("Deduplicates on workload_instance_id with PROC SORT NODUPKEY.", BODY),
    SP(6),
    P("<b>Section 2: Member 2 — GPU Energy Predictions Integration</b>", H3),
    P("Imports Member 2's integrated_gpu_energy.csv and FINAL_ML_DATA.csv. Merges by id_job. Standardises the prediction column:", BODY),
    COD("if not missing(P_target_energy) then predicted_energy_joules = P_target_energy;\nelse if not missing(predicted_energy) then predicted_energy_joules = predicted_energy;\nelse predicted_energy_joules = target_energy;\n\npredicted_energy_kwh = predicted_energy_joules / 3600000;\n\nenergy_residual_joules = target_energy - predicted_energy_joules;\nenergy_abs_error_joules = abs(energy_residual_joules);\nif target_energy > 0 then\n    energy_pct_error = (energy_abs_error_joules / target_energy) * 100;"),
    SP(6),
    P("<b>Section 3: Anomaly &amp; Outlier Detection Engine</b>", H3),
    P("Merges Member 1's clean data with Member 2's predictions by id_job. Applies five rules in priority order:", BODY),
    dt(
        ["Rule #", "Condition", "Anomaly Type", "Severity", "Score"],
        [
            ["1", "actual_energy=0 AND power_avg>0", "ZERO_ENERGY_ACTIVE_POWER", "HIGH", "85"],
            ["2", "|actual - expected| > 100,000 J", "SENSOR_INTEGRAL_MISMATCH", "MEDIUM", "65"],
            ["3", "|residual| > 3×RMSE (406,836 J)", "PREDICTION_RESIDUAL_OUTLIER", "MEDIUM", "55"],
            ["4", "power>80W AND SM<1% AND runtime>300s", "ZOMBIE_IDLE_WORKLOAD", "CRITICAL", "95"],
            ["5", "actual_energy>0 AND power=0", "ZERO_POWER_POSITIVE_ENERGY", "LOW", "40"],
        ],
        widths=[1.2*cm, 5.5*cm, 5*cm, 2.2*cm, 1.5*cm]
    ),
    P("Rules are evaluated in priority order — the first matching rule sets the anomaly type and severity. If no rule fires, the workload is NORMAL with score 5.0.", BODY),
    SP(6),
    P("<b>Section 4: Carbon Intensity, Emissions &amp; Optimization</b>", H3),
    P("Applies the India national average carbon intensity (615.1726506 gCO₂/kWh) to every workload:", BODY),
    COD("actual_emissions_kg = (actual_energy_kwh * grid_carbon_intensity_g_kwh) / 1000;\nactual_emissions_tonnes = actual_emissions_kg / 1000;\n\n/* Optimization Model 1: 10% algorithmic efficiency */\noptimized_energy_kwh = actual_energy_kwh * 0.90;\noptimized_emissions_kg = (optimized_energy_kwh * grid_carbon_intensity_g_kwh) / 1000;\nenergy_saved_kwh = actual_energy_kwh - optimized_energy_kwh;\n\n/* Optimization Model 2: Temporal green shifting */\nshifted_emissions_kg = (actual_energy_kwh * 518.5200000) / 1000;\nshift_emissions_saved_kg = actual_emissions_kg - shifted_emissions_kg;\nif actual_emissions_kg > 0 then\n    carbon_shift_savings_pct = (shift_emissions_saved_kg / actual_emissions_kg) * 100;"),
    SP(6),
    P("<b>Section 5: Workload-Level Aggregation</b>", H3),
    P("PROC SQL aggregates from device-instance level (96,893 rows) to job level (74,849 rows):", BODY),
    COD("proc sql;\n    create table work.carboniq_workload_summary as\n    select\n        id_job,\n        max(partition) as partition,\n        max(job_type) as job_type,\n        count(distinct gpu_id) as total_gpus_allocated,\n        sum(actual_energy_joules) as total_energy_joules,\n        sum(actual_energy_kwh) as total_energy_kwh,\n        sum(actual_emissions_kg) as total_actual_emissions_kg,\n        sum(optimized_emissions_kg) as total_optimized_emissions_kg,\n        max(is_anomaly) as has_anomaly,\n        max(anomaly_type) as primary_anomaly_type\n    from work.carboniq_integrated_detail\n    group by id_job;\nquit;"),
    SP(6),
    P("<b>Section 6: Executive KPI Summary</b>", H3),
    P("PROC SQL creates a single-row executive summary with all aggregate KPIs (total workloads, total energy, total emissions, total anomalies, percentage reduced, etc.).", BODY),
    SP(6),
    P("<b>Section 7: Permanent Export</b>", H3),
    P("Exports three CSVs:", BODY),
] + BL([
    "<b>carboniq_full_integrated_detail.csv</b> — 96,893 rows, 73 columns. Full device-instance-level integrated dataset.",
    "<b>carboniq_full_integrated_workload.csv</b> — 74,849 rows, 22 columns. Job-level aggregated dataset with anomaly flags.",
    "<b>carboniq_executive_summary.csv</b> — 1 row, 17 columns. All executive KPIs.",
]
),
story += [
    SP(4),
    P("<b>The importance of id_job:</b> The <code>id_job</code> column is the unique join key that connects Member 1's telemetry data to Member 2's predictions. Without it, we could not link a prediction to the actual energy consumed. The MERGE by id_job in Section 3 is the critical join that enables anomaly detection (comparing predicted vs actual for the same job).", BODY),
    SP(8),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 7 — COMPLETE DATASET DICTIONARY
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 7: Complete Dataset Dictionary", H1),
    HR(),
    P("This chapter documents every important dataset in the project with actual row counts, column names, and meanings.", BODY),
    SP(6),
    P("<b>7.1 master_dataset_integrated.csv</b>", H3),
    P("<b>Location:</b> data/processed/master_dataset_integrated.csv<br/><b>Rows:</b> 96,893<br/><b>Columns:</b> 47<br/><b>Type:</b> Original (generated by Member 1)<br/><b>Used by:</b> Member 2 (RF training), Member 3 (emissions), Integration program", BODY),
    SP(4),
    P("<b>7.2 ML_MODEL_READY.csv</b>", H3),
    P("<b>Location:</b> member_2_module_1_gpu_energy/01_data_preparation/<br/><b>Rows:</b> 96,893<br/><b>Columns:</b> 15<br/><b>Type:</b> Generated (Member 1 Program 6)<br/><b>Used by:</b> PROC HPFOREST (training input)", BODY),
    dt(
        ["Column", "Type", "Unit", "Meaning", "Missing?"],
        [
            ["id_job", "int64", "—", "Slurm job ID (unique key)", "No"],
            ["cpus_req", "int", "—", "CPUs requested", "No"],
            ["partition", "string", "—", "normal/gaia/test", "No"],
            ["priority", "int", "—", "Slurm priority", "No"],
            ["job_type", "string", "—", "OTHER/LLSUB:BATCH/etc.", "No"],
            ["mem_req_kb", "float", "KB", "Memory requested", "Yes (when unspecified)"],
            ["target_energy", "float", "Joules", "RF prediction target (= energyconsumed_joules)", "No"],
            ["requested_gpu_count", "int", "—", "GPUs requested (from gres_req)", "No"],
            ["memory_missing_flag", "int", "flag", "1 if memory not specified", "No"],
            ["timelimit_unspecified", "int", "flag", "1 if timelimit = sentinel", "No"],
            ["clean_timelimit", "float", "seconds", "Actual time limit or null", "Yes (when unspecified)"],
            ["log_energy", "float", "—", "LOG(1 + target_energy)", "No"],
            ["data_split", "string", "—", "TRAIN/VALIDATION/TEST", "No"],
            ["mem_req_kb_imp", "float", "KB", "Memory imputed with train median", "No"],
            ["clean_timelimit_imp", "float", "seconds", "Time limit imputed with train median", "No"],
        ],
        widths=[3.5*cm, 1.5*cm, 1.5*cm, 7*cm, 2.5*cm]
    ),
    SP(6),
    P("<b>7.3 rf_model_performance.csv</b>", H3),
    P("<b>Location:</b> outputs/module_1_gpu_energy/<br/><b>Rows:</b> 2<br/><b>Columns:</b> 5<br/><b>Type:</b> Generated (Member 2 validation)<br/><b>Used by:</b> FastAPI /api/energy/model-performance, Frontend EnergyIntelligenceModule", BODY),
    dt(
        ["Column", "Type", "Meaning", "Values"],
        [
            ["Data_Split", "string", "Which data split was scored", "VALIDATION, TEST"],
            ["Observations", "int", "Number of rows in that split", "14744, 14633"],
            ["MAE", "float", "Mean Absolute Error in Joules", "84720.99, 84599.87"],
            ["RMSE", "float", "Root Mean Square Error in Joules", "135665.29, 135612.20"],
            ["R_Squared", "float", "Coefficient of determination (0–1)", "0.36830, 0.35335"],
        ],
        widths=[3*cm, 1.5*cm, 6*cm, 5.5*cm]
    ),
    SP(6),
    P("<b>7.4 carboniq_executive_summary.csv</b>", H3),
    P("<b>Location:</b> outputs/<br/><b>Rows:</b> 1<br/><b>Columns:</b> 17<br/><b>Type:</b> Generated (Integration Section 6)<br/><b>Used by:</b> FastAPI /api/overview, Frontend OverviewDashboard", BODY),
    dt(
        ["Column", "Value", "Unit"],
        [
            ["total_unique_workloads", "74,849", "jobs"],
            ["total_gpu_device_instances", "96,893", "instances"],
            ["total_actual_energy_joules", "9,566,449,316", "J"],
            ["total_actual_energy_kwh", "2,657.35", "kWh"],
            ["total_predicted_energy_joules", "9,510,078,130", "J"],
            ["total_predicted_energy_kwh", "2,641.69", "kWh"],
            ["avg_predicted_energy_joules", "98,150.31", "J"],
            ["total_actual_emissions_kg", "1,634.73", "kg CO₂"],
            ["total_optimized_emissions_kg", "1,471.25", "kg CO₂"],
            ["total_emissions_saved_kg", "163.47", "kg CO₂"],
            ["pct_emissions_reduced", "10.0", "%"],
            ["total_anomaly_detected_instances", "28,887", "instances"],
            ["grid_carbon_intensity_factor", "615.1727", "gCO₂/kWh"],
        ],
        widths=[8*cm, 4*cm, 4*cm]
    ),
    SP(6),
    P("<b>7.5 national_carbon_features.csv</b>", H3),
    P("<b>Location:</b> data/processed/<br/><b>Rows:</b> 83<br/><b>Columns:</b> 32<br/><b>Type:</b> External (IEA data processed by Member 3)<br/><b>Used by:</b> FastAPI /api/carbon/national-trend, Frontend CarbonIntelligenceModule, Member 3 RF/GB/ARIMA models", BODY),
    SP(6),
    P("<b>7.6 gpu_emissions_summary.csv</b>", H3),
    P("<b>Location:</b> outputs/module_2_carbon_intelligence/<br/><b>Rows:</b> 1<br/><b>Columns:</b> 9<br/><b>Type:</b> Generated (Member 3 PROC MEANS)<br/><b>Used by:</b> FastAPI /api/carbon/emissions-summary", BODY),
    dt(
        ["Column", "Value", "Meaning"],
        [
            ["Jobs", "91,899", "Workloads with non-zero energy (after filter)"],
            ["Total_Energy_kWh", "2657.347", "Sum of all recorded energy in kWh"],
            ["Total_Emissions_kg", "1634.727", "Total Scope 2 emissions in kg CO₂"],
            ["Total_Emissions_Tonnes", "1.6347", "Total emissions in metric tonnes"],
            ["Average_Energy_kWh", "0.02892", "Mean energy per job in kWh"],
            ["Average_Emissions_kg", "0.01779", "Mean emissions per job in kg CO₂"],
        ],
        widths=[5*cm, 4*cm, 7*cm]
    ),
    SP(6),
    P("<b>7.7 carbon_optimization_summary.csv</b>", H3),
    P("<b>Location:</b> outputs/module_2_carbon_intelligence/<br/><b>Rows:</b> 1<br/><b>Columns:</b> 8<br/><b>Type:</b> Generated (Member 3 optimization)<br/><b>Used by:</b> FastAPI /api/carbon/optimization", BODY),
    dt(
        ["Column", "Value", "Meaning"],
        [
            ["energy_kwh", "2657.347", "Baseline total energy (kWh)"],
            ["emissions_kg", "1634.727", "Baseline emissions (kg CO₂)"],
            ["optimized_energy_kwh", "2391.612", "Energy after 10% reduction (kWh)"],
            ["optimized_emissions_kg", "1471.255", "Emissions after 10% reduction (kg CO₂)"],
            ["energy_saved_kwh", "265.735", "Energy saved (kWh)"],
            ["emissions_saved_kg", "163.473", "Emissions avoided (kg CO₂)"],
        ],
        widths=[5*cm, 4*cm, 7*cm]
    ),
    SP(8),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 8 — ALL MATHEMATICAL FORMULAS
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 8: All Mathematical Formulas Explained", H1),
    HR(),
    P("Every formula used in the project is documented here with the equation, variable definitions, units, code location, and a numerical example.", BODY),
    SP(6),
    P("<b>8.1 Missing-Value Imputation (Median)</b>", H3),
    P("<b>Formula:</b> x_imp = median(x_train) when x is missing", BODY),
    P("<b>Variables:</b> x_imp = imputed value; x_train = training-set values of the feature", BODY),
    P("<b>Why:</b> Missing memory and time-limit values would cause SAS PROC HPFOREST to drop rows. Imputing with the training-set median fills gaps without leaking validation/test information.", BODY),
    P("<b>Example:</b> If mem_req_kb is missing for a job and the training-set median is 20,480 KB, then mem_req_kb_imp = 20,480.", BODY),
    P("<b>Code:</b> Program 6.sas — SELECT MEDIAN(mem_req_kb) INTO :MED_MEM FROM ... WHERE data_split='TRAIN'", BODY),
    SP(6),
    P("<b>8.2 Log Transformation</b>", H3),
    P("<b>Formula:</b> log_energy = ln(1 + target_energy)", BODY),
    P("<b>Why:</b> Compresses the range from 0–528,000 to 0–13.3. Useful for visualisation and as an alternative modelling target. Not used in the final RF model but generated as a feature.", BODY),
    P("<b>Code:</b> Program 4.sas — log_energy = LOG(1 + target_energy)", BODY),
    SP(6),
    P("<b>8.3 Energy Conversion: Joules to kWh</b>", H3),
    P("<b>Formula:</b> Energy(kWh) = Energy(J) / 3,600,000", BODY),
    P("<b>Why:</b> DCGM measures energy in Joules. Carbon intensity is expressed per kWh. We must convert to apply the emissions formula.", BODY),
    P("<b>Example:</b> 157,521 J / 3,600,000 = 0.04376 kWh", BODY),
    P("<b>Code:</b> Integration Section 1 and Member 3 emissions_calculation.sas", BODY),
    SP(6),
    P("<b>8.4 Carbon Emissions Calculation (Scope 2)</b>", H3),
    P("<b>Formula:</b> Emissions(kg CO₂) = Energy(kWh) × Carbon_Intensity(gCO₂/kWh) / 1000", BODY),
    P("<b>Variables:</b>", BODY),
] + BL([
    "Energy(kWh) — recorded energy consumption from DCGM",
    "Carbon_Intensity — India national average grid emission factor = 615.1726506 gCO₂/kWh",
    "1000 — conversion from grams to kilograms",
]
) + [
    P("<b>Example:</b> 0.04376 kWh × 615.1727 / 1000 = 0.02692 kg CO₂", BODY),
    P("<b>Code:</b> Integration Section 4, Member 3 gpu_emissions_calculation.sas", BODY),
    SP(6),
    P("<b>8.5 Optimization: 10% Algorithmic Efficiency Scenario</b>", H3),
    P("<b>Formula:</b> Optimized_Energy = Actual_Energy × 0.90; Emissions_Saved = Baseline_Emissions − Optimized_Emissions", BODY),
    P("<b>Example:</b> 2,657.35 × 0.90 = 2,391.61 kWh; 1,634.73 − 1,471.25 = 163.47 kg CO₂ saved", BODY),
    P("<b>Code:</b> Integration Section 4, Member 3 carbon_optimization.sas", BODY),
    SP(6),
    P("<b>8.6 Temporal Green Shifting Scenario</b>", H3),
    P("<b>Formula:</b> Shifted_Emissions = Energy(kWh) × Min_Intensity(518.52) / 1000; Savings_Pct = (Baseline − Shifted) / Baseline × 100", BODY),
    P("<b>Why:</b> If flexible workloads are shifted to hours when the grid is cleaner (518.52 vs 615.17 gCO₂/kWh), additional emissions are avoided.", BODY),
    P("<b>Code:</b> Integration Section 4 — shifted_emissions_kg = (actual_energy_kwh * 518.5200000) / 1000", BODY),
    SP(6),
    P("<b>8.7 Mean Absolute Error (MAE)</b>", H3),
    P("<b>Formula:</b> MAE = (1/n) × Σ|y_i − ŷ_i|", BODY),
    P("<b>Variables:</b> y_i = actual energy; ŷ_i = predicted energy; n = number of observations", BODY),
    P("<b>Why:</b> Measures the average magnitude of prediction errors. Easy to interpret — 'on average, the prediction is off by X Joules.'", BODY),
    P("<b>Example:</b> Test MAE = 84,599.87 J. On average, the RF prediction is off by ~84,600 Joules.", BODY),
    P("<b>Code:</b> rf_model_validation.sas — mean(absolute_error) as MAE", BODY),
    SP(6),
    P("<b>8.8 Root Mean Square Error (RMSE)</b>", H3),
    P("<b>Formula:</b> RMSE = √[(1/n) × Σ(y_i − ŷ_i)²]", BODY),
    P("<b>Why:</b> Penalises large errors more than MAE (squares them before averaging). Used as the anomaly threshold: if |residual| > 3 × RMSE, the workload is flagged.", BODY),
    P("<b>Example:</b> Test RMSE = 135,612.20 J. 3 × RMSE = 406,836.6 J — the PREDICTION_RESIDUAL_OUTLIER threshold.", BODY),
    P("<b>Code:</b> rf_model_validation.sas — sqrt(mean(squared_error)) as RMSE", BODY),
    SP(6),
    P("<b>8.9 Coefficient of Determination (R²)</b>", H3),
    P("<b>Formula:</b> R² = 1 − (SS_res / SS_tot) = 1 − [Σ(y_i − ŷ_i)² / Σ(y_i − ȳ)²]", BODY),
    P("<b>Variables:</b> SS_res = sum of squared residuals; SS_tot = total sum of squares; ȳ = mean of actual values", BODY),
    P("<b>Why:</b> Measures the proportion of variance in the target explained by the model. R²=1 means perfect prediction. R²=0 means the model is no better than predicting the mean. R²<0 means the model is worse than the mean.", BODY),
    P("<b>Example:</b> Test R² = 0.35335. The model explains ~35.3% of the variance in GPU energy. The remaining 64.7% is unexplained by the input features.", BODY),
    P("<b>Code:</b> rf_model_validation.sas — 1 - sum(squared_error)/sum((target_energy-&actual_mean)**2)", BODY),
    SP(6),
    P("<b>8.10 Random Forest Prediction (Ensemble Average)</b>", H3),
    P("<b>Formula:</b> ŷ = (1/T) × Σ(tree_t(x))  for t = 1 to T", BODY),
    P("<b>Variables:</b> T = number of trees (200); tree_t(x) = prediction of the t-th tree for input x", BODY),
    P("<b>Why:</b> Averaging 200 trees reduces variance compared to a single tree. Each tree sees a different bootstrap sample and different random features at each split.", BODY),
    P("<b>Code:</b> PROC HPFOREST produces P_target_energy = average of 200 tree predictions", BODY),
    SP(6),
    P("<b>8.11 Cyclical Date Encoding (month_sin, month_cos)</b>", H3),
    P("<b>Formula:</b> month_sin = sin(2π × month / 12); month_cos = cos(2π × month / 12)", BODY),
    P("<b>Why:</b> January (1) and December (12) are close in time but far apart numerically. Sine/cosine encoding wraps the month around a circle so that Dec and Jan are adjacent. Used in Member 3's carbon intensity models.", BODY),
    P("<b>Code:</b> national_carbon_features.csv columns month_sin, month_cos", BODY),
    SP(8),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 9 — FASTAPI BACKEND
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 9: FastAPI Backend — Every Endpoint Explained", H1),
    HR(),
    P("<b>File:</b> backend/main.py (~620 lines, single file)<br/><b>Framework:</b> FastAPI 0.135<br/><b>Server:</b> Uvicorn (ASGI)<br/><b>Port:</b> 8000", BODY),
    SP(4),
    P("<b>9.1 Server Initialization and CORS</b>", H3),
    COD("app = FastAPI(title=\"CarbonIQ Backend API\", version=\"3.0.0\")\n\napp.add_middleware(\n    CORSMiddleware,\n    allow_origins=[\"*\"],  # Accept all origins\n    allow_credentials=True,\n    allow_methods=[\"*\"],\n    allow_headers=[\"*\"],\n)"),
    P("CORS is fully open for local academic deployment. The frontend runs on port 5173 and the backend on 8000 — without CORS middleware, the browser would block cross-origin requests.", BODY),
    SP(4),
    P("<b>9.2 Path Resolution</b>", H3),
    P("All paths are relative to the repository root:", BODY),
    COD("BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\nOUTPUTS_DIR = os.path.join(BASE_DIR, \"outputs\")\nDATA_DIR    = os.path.join(BASE_DIR, \"data\", \"processed\")\nM2_OUTPUTS  = os.path.join(OUTPUTS_DIR, \"module_1_gpu_energy\")\nM3_OUTPUTS  = os.path.join(OUTPUTS_DIR, \"module_2_carbon_intelligence\")\nREPORTS_DIR = os.path.join(BASE_DIR, \"visualizations\")"),
    SP(4),
    P("<b>9.3 Startup Cache</b>", H3),
    P("Two large DataFrames are loaded once at startup to avoid reading CSVs on every request:", BODY),
    COD("df_workloads = pd.read_csv(\"outputs/carboniq_full_integrated_workload.csv\")  # 74,849 rows\ndf_details   = pd.read_csv(\"outputs/carboniq_full_integrated_detail.csv\", usecols=existing)  # 96,893 rows"),
    SP(4),
    P("<b>9.4 Helper Functions</b>", H3),
    P("<b>_clean(df):</b> Replaces inf/-inf/NaN with None for JSON serialisation (Pandas 3.0 compatibility).", BODY),
    P("<b>_require_file(path):</b> Raises HTTP 404 if a CSV is missing.", BODY),
    P("<b>_require_col(df, col, path):</b> Raises HTTP 500 if a required column is absent.", BODY),
    P("<b>_to_records(df):</b> Cleans and converts DataFrame to list of dicts for JSON response.", BODY),
    SP(4),
    P("<b>9.5 Complete Endpoint Reference</b>", H3),
    dt(
        ["Endpoint", "Purpose", "CSV Source"],
        [
            ["GET /api/health", "Backend status + dataset row counts", "—"],
            ["GET /api/overview", "Executive KPIs + RF metrics + optimization", "executive_summary, rf_model_performance, carbon_optimization_summary"],
            ["GET /api/energy/workloads", "Paginated, filtered workload list", "carboniq_full_integrated_workload.csv (cached)"],
            ["GET /api/energy/workloads/{job_id}", "Device-level detail for one job", "carboniq_full_integrated_detail.csv (cached)"],
            ["GET /api/energy/model-performance", "RF validation + test metrics", "rf_model_performance.csv"],
            ["GET /api/energy/distribution", "10-bin log-scale histogram", "carboniq_full_integrated_workload.csv (cached, computed)"],
            ["GET /api/energy/by-partition", "Energy aggregated by partition", "carboniq_full_integrated_workload.csv (cached, groupby)"],
            ["GET /api/energy/by-jobtype", "Energy aggregated by job type", "carboniq_full_integrated_workload.csv (cached, groupby)"],
            ["GET /api/anomalies/summary", "Anomaly counts, types, severities", "carboniq_full_integrated_workload.csv (cached, filtered)"],
            ["GET /api/anomalies/workloads", "Filtered anomalous workload list", "carboniq_full_integrated_workload.csv (cached, filtered)"],
            ["GET /api/carbon/national-trend", "83 monthly CO₂ intensity rows", "national_carbon_features.csv"],
            ["GET /api/carbon/state-comparison", "Top 20 state intensities", "state_carbon_features.csv"],
            ["GET /api/carbon/emissions-summary", "Total recorded emissions", "gpu_emissions_summary.csv"],
            ["GET /api/carbon/optimization", "10% optimization scenario", "carbon_optimization_summary.csv"],
            ["GET /api/carbon/model-comparison", "GB vs RF carbon model metrics", "model_training_comparison.csv, model_validation_summary.csv"],
            ["GET /api/sas/tables", "SAS CAS table metadata (cached counts)", "—"],
            ["GET /api/reports", "PDF list from visualizations/", "Filesystem scan"],
            ["GET /api/reports/file/{filename}", "Serve PDF inline", "visualizations/ directory"],
            ["GET /api/summary", "Full executive summary aggregate", "Multiple CSVs + cached DataFrames"],
        ],
        widths=[5.5*cm, 5.5*cm, 5*cm]
    ),
    SP(4),
    P("<b>9.6 How CSVs Become JSON</b>", H3),
    P("The pattern for every endpoint:", BODY),
] + BL([
    "1. Resolve the CSV path relative to BASE_DIR.",
    "2. Check file exists (_require_file).",
    "3. Read CSV with pd.read_csv() (or use cached DataFrame).",
    "4. Validate required columns (_require_col).",
    "5. Filter / group / aggregate using Pandas operations.",
    "6. Clean NaN/inf with _to_records().",
    "7. Return as JSON — FastAPI automatically serialises the dict/list.",
]
) + [
    SP(4),
    P("<b>9.7 Error Handling</b>", H3),
] + BL([
    "Missing file → HTTP 404 with {\"error\": \"Dataset not available\", \"file\": \"path.csv\"}",
    "Missing column → HTTP 500 with column name and file",
    "Invalid query parameter → FastAPI automatic 422 (Pydantic validation)",
    "Empty DataFrame → HTTP 404 with {\"error\": \"Dataset not loaded\"}",
    "NaN in response → _to_records() safety loop converts remaining NaN to None",
]
) + [
    SP(8),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 10 — REACT FRONTEND
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 10: React Frontend — Every Page and Component", H1),
    HR(),
    P("<b>Location:</b> dashboard/frontend/src/<br/><b>Framework:</b> React 18.3 + TypeScript 5.4 + Vite 5.2<br/><b>Styling:</b> Tailwind CSS 3.4<br/><b>Charts:</b> Recharts 2.12<br/><b>3D:</b> Three.js 0.164 + @react-three/fiber 8.16 + @react-three/drei 9.105", BODY),
    SP(6),
    P("<b>10.1 Entry Points</b>", H3),
    P("<b>main.tsx:</b> Standard React 18 entry. Mounts <App/> inside <React.StrictMode> on #root.", BODY),
    P("<b>App.tsx:</b> Root component. Manages activeTab state (string, default 'overview'). Renders <Navbar> + conditional module component + footer. No React Router — tab switching is conditional rendering.", BODY),
    SP(4),
    P("<b>10.2 Navigation (Navbar.tsx)</b>", H3),
    P("8 tabs defined in NAV_ITEMS array. Polls /api/health every 15 seconds to show API Connected/Offline status. Active tab gets cyan glow styling.", BODY),
    SP(4),
    P("<b>10.3 API Service Layer (apiService.ts)</b>", H3),
    P("Central typed fetch wrapper. API_BASE = 'http://localhost:8000'. All 19 API methods defined here. Uses AbortSignal.timeout(20000) for 20-second request timeout. Every response is typed with a TypeScript interface.", BODY),
    P("Key pattern — every module does:", BODY),
    COD("useEffect(() => {\n    apiService.overview()\n        .then(setData)\n        .catch((e: Error) => setError(e.message))\n        .finally(() => setLoading(false));\n}, []);"),
    SP(4),
    P("<b>10.4 The 8 Module Pages</b>", H3),
    dt(
        ["Tab", "Component File", "API Calls", "Charts/Features"],
        [
            ["Overview", "OverviewDashboard.tsx", "overview()", "6 KPI cards, RF perf grid, optimization bar chart"],
            ["GPU Energy", "EnergyIntelligenceModule.tsx", "model-perf, distribution, by-partition, by-jobtype, workloads", "3 bar charts, histogram, filtered table"],
            ["Anomaly Detection", "AnomalyDetectionModule.tsx", "anomaly-summary, anomaly-workloads", "Pie chart, bar chart, rules table, filtered table"],
            ["Carbon Intelligence", "CarbonIntelligenceModule.tsx", "national-trend, state-comparison, emissions-summary, model-comparison", "Line chart, bar chart, KPI cards, model table"],
            ["Optimization", "OptimizationModule.tsx", "carbon-optimization, emissions-summary", "2 bar charts (emissions + energy), 4 KPI cards"],
            ["3D Digital Twin", "CommandCenter.tsx", "overview, anomaly-workloads", "3D scene (Three.js), 4 KPI cards, anomaly feed"],
            ["SAS Visual Analytics", "SasViyaStudio.tsx", "reports()", "PDF sidebar list + iframe viewer + download"],
            ["Executive Summary", "ExecutiveSummaryReport.tsx", "summary()", "7 sections, KPI cards, bar/pie/radar charts, print button"],
        ],
        widths=[3*cm, 4.5*cm, 4*cm, 5*cm]
    ),
    SP(4),
    P("<b>10.5 Error and Loading States</b>", H3),
    P("Every module implements independent error handling. A single module uses a local errs: Record<string, string> dictionary so that a failure in one API call does not blank the entire page. Each data section renders either a LoadingBox ('Loading…'), an ErrorBox (error message), or the actual data.", BODY),
    SP(4),
    P("<b>10.6 Remaining Illustrative Data</b>", H3),
    NOT("The 3D Digital Twin scene uses mockRacks (illustrative 8-rack, 64-GPU layout) from mockClusterData.ts. This is clearly labelled in the UI with an amber disclaimer. The KPI cards on the same page show real data from the API. No other module uses mock data."),
    SP(8),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 11 — 3D DIGITAL TWIN
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 11: 3D Digital Twin Architecture", H1),
    HR(),
    P("<b>Files:</b> src/components/3d/DataCenterScene.tsx, src/components/3d/RackViewer.tsx<br/><b>Libraries:</b> Three.js 0.164, @react-three/fiber 8.16, @react-three/drei 9.105", BODY),
    SP(6),
    P("<b>11.1 Scene Setup</b>", H3),
    P("The scene is rendered inside a <Canvas> element (React Three Fiber's wrapper around the Three.js WebGL renderer):", BODY),
    COD("<Canvas shadows camera={{ position: [9, 8, 11], fov: 42 }}>"),
    P("Camera starts at position [9, 8, 11] with a 42-degree field of view. This gives an isometric-like view of the data centre floor.", BODY),
    SP(4),
    P("<b>11.2 Lighting</b>", H3),
] + BL([
    "ambientLight intensity=0.4 — base illumination",
    "directionalLight at [10,15,10] with castShadow — simulates ceiling lights, produces shadows",
    "pointLight at [0,6,-2.2] color='#00f5ff' (cyan) distance=12 — cold aisle lighting",
    "pointLight at [0,6,2.2] color='#00ff88' (neon green) distance=12 — hot aisle lighting",
    "fog '#05070f' start=8 end=28 — atmospheric depth fade",
]
) + [
    SP(4),
    P("<b>11.3 Rack Models (Rack3D component)</b>", H3),
    P("Each rack is a Three.js group containing:", BODY),
] + BL([
    "Main cabinet: boxGeometry [1.2, 3.6, 1.4] with meshStandardMaterial (metalness=0.85, roughness=0.25)",
    "8 server blade faceplates: boxGeometry [0.96, 0.32, 0.05] arranged vertically at 0.4-unit spacing",
    "8 ventilation grille planes: planeGeometry [0.88, 0.12] on each blade",
    "8 blinking LED spheres: sphereGeometry radius=0.025, opacity animated via useFrame sine wave",
    "Floating holographic label: Text from @react-three/drei showing rack ID and 'X kW | Y°C'",
    "Selection ring: ringGeometry visible only when the rack is selected (cyan glow at base)",
]
) + [
    P("<b>Thermal heatmap mode:</b> When enabled, rack colour maps to temperature: >78°C → red, >65°C → amber, >50°C → cyan, ≤50°C → green.", BODY),
    P("<b>LED animation:</b> Each LED's opacity follows: 0.35 + sin(time × 4 + index + rackCharOffset) × 0.45. The rackCharOffset (from rack.id.charCodeAt(5)) desynchronises blinking across racks.", BODY),
    SP(4),
    P("<b>11.4 Airflow Particles</b>", H3),
    P("180 particles in a THREE.Points system. Each particle moves upward at delta × 0.8 per frame (convection flow). When y > 4.5, it resets to y = 0.1. Uses AdditiveBlending for a glow effect.", BODY),
    SP(4),
    P("<b>11.5 Floor and Layout</b>", H3),
    P("Reflective dark floor (planeGeometry 30×24, metalness=0.9). gridHelper with cyan lines. 8 racks arranged in two parallel rows of 4 (hot aisle / cold aisle pattern). Racks at x = (col - 1.5) × 3.2, z = ±2.2.", BODY),
    SP(4),
    P("<b>11.6 Interactivity</b>", H3),
] + BL([
    "OrbitControls: pan, zoom, rotate. Auto-rotate at 0.8 speed (toggleable). Max polar angle π/2.05 (prevents going under floor). Distance limits 4–22.",
    "Rack click: onClick handler calls onSelect(rack), which opens the RackViewer drawer.",
    "Rack hover: onPointerOver changes material emissive colour for visual feedback.",
    "Reset camera button: controlsRef.current.reset() returns to default view.",
]
) + [
    SP(4),
    P("<b>11.7 RackViewer Drawer</b>", H3),
    P("Fixed right-side slide-in panel (z-50). Shows aggregate rack metrics (power kW, avg temp, PUE) and 8 GPU node cards with utilization progress bars. The 'Apply DVFS Power Cap' and 'Export DCGM' buttons are UI-only (no backend action).", BODY),
    SP(4),
    P("<b>11.8 Data Connection</b>", H3),
    NOT("The 3D rack layout, temperatures, power figures, and GPU node details are ILLUSTRATIVE — generated by mockClusterData.ts. They do not come from the actual DCGM dataset. The KPI cards on the same page (CommandCenter) display REAL data from the FastAPI backend. The anomaly feed below the 3D scene also shows REAL anomalous workloads from the API."),
    SP(8),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 12 — SAS VISUAL ANALYTICS AND PDF REPORTS
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 12: SAS Visual Analytics and PDF Reports", H1),
    HR(),
    P("<b>12.1 What SAS Visual Analytics Is</b>", H3),
    P("SAS Visual Analytics is a web-based reporting and visualisation tool that runs on SAS Viya. It lets users create interactive dashboards, charts, and reports from data stored in SAS CAS (Cloud Analytic Services) tables. For this project, a dashboard was created in SAS Visual Analytics showing GPU energy prediction results.", BODY),
    SP(6),
    P("<b>12.2 The PDF Export</b>", H3),
    P("<b>File:</b> visualizations/GPU Energy Prediction Dashboard on 15 Nov 2026.pdf (4.8 MB)<br/>This PDF was exported from SAS Visual Analytics. It contains the actual dashboard with charts showing actual vs predicted GPU energy, prediction error distribution, and average prediction error by energy range.", BODY),
    SP(6),
    P("<b>12.3 How the Application Serves the PDF</b>", H3),
    P("<b>Backend:</b> The /api/reports endpoint scans the visualizations/ directory for .pdf files and returns a JSON list with filename, title, description, size, and URL. The /api/reports/file/{filename} endpoint serves the actual PDF binary with Content-Disposition: inline (not attachment) so the browser displays it rather than downloading it.", BODY),
    P("<b>Frontend:</b> The SasViyaStudio.tsx component fetches the report list, shows a sidebar with report cards, and renders the selected PDF in an <iframe>. The iframe src uses a relative URL (/api/reports/file/...) which goes through the Vite proxy — making it same-origin so the browser doesn't block it.", BODY),
    SP(6),
    P("<b>12.4 The Content-Disposition Fix</b>", H3),
    P("Initially, the PDF would not display in the iframe — it triggered a download instead. The root cause was FastAPI's FileResponse defaulting to Content-Disposition: attachment when a filename parameter is passed. The fix:", BODY),
    COD("return FileResponse(\n    filepath,\n    media_type=\"application/pdf\",\n    headers={\n        \"Content-Disposition\": f'inline; filename=\"{safe_name}\"',\n        \"X-Frame-Options\": \"SAMEORIGIN\",\n        \"Access-Control-Allow-Origin\": \"*\",\n    },\n)"),
    P("Setting Content-Disposition to 'inline' tells the browser to render the PDF inline. X-Frame-Options: SAMEORIGIN allows the iframe to embed it. The Vite proxy makes the request same-origin so X-Frame-Options does not block it.", BODY),
    SP(8),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 13 — COMPLETE SYSTEM ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 13: Complete System Architecture with Mermaid Diagrams", H1),
    HR(),
    P("<b>13.1 Overall Architecture</b>", H3),
    P("CarbonIQ uses a decoupled three-tier architecture: SAS Analytics → FastAPI Backend → React Frontend. The key decision is that the frontend never connects directly to SAS Viya — the SAS pipeline runs offline and exports CSVs, which the backend serves.", BODY),
    SP(4),
    P("<b>13.2 Three-Member Contribution and Integration</b>", H3),
    P("Member 1 produces the clean dataset. Member 2 trains the RF model and produces predictions. Member 3 calculates emissions and optimization. The integration program merges all three by id_job and exports the final CSVs.", BODY),
    SP(4),
    P("<b>13.3 Data Flow (CSV → FastAPI → React)</b>", H3),
    P("The Vite dev server proxy forwards /api/* requests from port 5173 to the FastAPI backend on port 8000. This makes all requests same-origin, avoiding CORS issues and enabling PDF iframe embedding. In production, an Nginx reverse proxy would serve the same purpose.", BODY),
    SP(4),
    P("<b>13.4 3D Digital Twin Integration</b>", H3),
    P("The 3D scene uses illustrative mock data for rack geometry but real API data for the KPI cards and anomaly feed on the same page. This is clearly disclosed in the UI with an amber disclaimer.", BODY),
    SP(8),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 14 — PRESENTATION GUIDE
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 14: Presentation Guide — How to Explain the Project", H1),
    HR(),
    P("This chapter provides spoken-language explanations you can deliver directly to your professor during the review.", BODY),
    SP(6),
    P("<b>14.1 Two-Minute Project Introduction</b>", H3),
    SP(4),
    P("<i>'CarbonIQ is an AI-powered system for monitoring, predicting, and optimising the energy consumption and carbon emissions of GPU workloads in a high-performance computing data centre. Our team of three built a complete pipeline: Member 1 preprocessed raw GPU telemetry from NVIDIA DCGM and Slurm scheduler data into a clean 96,893-row dataset. Member 2 trained a Random Forest model in SAS Viya that predicts GPU energy consumption from job metadata, achieving a test R-squared of 0.35 across 14,633 test observations. Member 3 calculated Scope 2 carbon emissions using India's national average grid carbon intensity of 615 grams of CO₂ per kilowatt-hour, resulting in 1,635 kilograms of CO₂ from 2,657 kilowatt-hours of recorded energy. We also built a five-rule anomaly detection engine that flagged 21,929 anomalous workloads, and an illustrative 10% optimization scenario showing 163 kilograms of potential CO₂ savings. Everything is served through a FastAPI backend with 19 REST endpoints and displayed in a React dashboard with 8 navigation tabs, including a 3D data centre visualization and an embedded SAS Visual Analytics PDF report.'</i>", BODY),
    SP(6),
    P("<b>14.2 Five-Minute Detailed Explanation</b>", H3),
    SP(4),
    P("<i>'The project has three main layers. The first layer is SAS analytics, running on SAS Viya. Member 1 wrote six SAS programs that import the raw GPU dataset, engineer features like requested GPU count and memory flags, split the data into train, validation, and test sets at the job level using a 70-15-15 ratio, and impute missing values with training-set medians. The output is a 96,893-row dataset called ML_MODEL_READY. Member 2 used PROC HPFOREST to train a Random Forest with 200 trees, maximum depth 20, and a random seed of 12345. The model takes 5 interval inputs like CPU count and priority, and 4 nominal inputs like job type and partition. After training, the model was validated on 14,744 validation rows and 14,633 test rows, producing MAE of 84,600 Joules, RMSE of 135,612 Joules, and R-squared of 0.35. Member 3 imported the national carbon intensity dataset — 83 monthly observations from January 2019 to November 2025 — and the master GPU dataset. They calculated emissions using the formula: energy in kWh times carbon intensity divided by 1000, using India's national average of 615.17 grams of CO₂ per kilowatt-hour. They also trained Gradient Boosting and Random Forest models for carbon intensity forecasting, where Gradient Boosting achieved an RMSE of 3.98 compared to Random Forest's 14.54. Finally, they implemented a 10% optimization scenario showing that a 10% energy reduction would save 265.73 kilowatt-hours and avoid 163.47 kilograms of CO₂.'</i>", BODY),
    SP(6),
    P("<b>14.3 How the Three Modules Connect</b>", H3),
    SP(4),
    P("<i>'The central integration program, carboniq_full_integration.sas, connects everything. It takes Member 1's master dataset, merges it with Member 2's energy predictions by id_job — the unique Slurm job identifier — and then applies a five-rule anomaly detection engine that flags physically inconsistent workloads. Rule 1 catches jobs with active power but zero energy, indicating a sensor drop. Rule 2 catches jobs where the recorded energy differs from the physical power-times-time integral by more than 100,000 Joules. Rule 3 catches prediction outliers where the residual exceeds three times the RMSE. Rule 4 catches zombie idle jobs with power above 80 watts, SM utilization below 1%, and runtime over 300 seconds. Rule 5 catches jobs with energy but zero power. After anomaly detection, the program applies Member 3's carbon intensity factor to compute Scope 2 emissions for every GPU device instance, then aggregates from device level to job level using PROC SQL groupby. The final output is three CSV files: a detail file with 96,893 rows, a workload summary with 74,849 rows, and a single-row executive summary with all KPIs. These CSVs are what the FastAPI backend reads.'</i>", BODY),
    SP(6),
    P("<b>14.4 Application Demonstration</b>", H3),
    SP(4),
    P("<i>'The application runs on localhost. The backend is a Python FastAPI server on port 8000 that reads the CSV files and serves 19 REST endpoints. The frontend is a React app on port 5173 with eight tabs: Overview shows the top-level KPIs — 74,849 workloads, 2,657 kWh recorded energy, 1,635 kg CO₂ emissions, 21,929 anomalies. GPU Energy shows model performance metrics and energy breakdowns by partition and job type with interactive charts. Anomaly Detection shows a pie chart of anomaly types and a filterable table. Carbon Intelligence shows the India carbon intensity trend over 83 months and a state-level comparison bar chart. Optimization shows the baseline versus hypothetical 10% scenario with side-by-side bar charts. The 3D Digital Twin shows an interactive Three.js data centre scene with thermal heatmap mode. SAS Visual Analytics displays the exported PDF report inside an embedded viewer. And Executive Summary aggregates everything into a printable report with seven sections.'</i>", BODY),
    SP(8),
    PageBreak(),
]

# ═══════════════════════════════════════════════════════════════════════════
# CHAPTER 15 — VIVA QUESTIONS (100+)
# ═══════════════════════════════════════════════════════════════════════════
story += [
    P("Chapter 15: Technical Viva Questions — 100+ Questions with Answers", H1),
    HR(),
    P("All answers are grounded in the actual implementation. If something is not implemented or is uncertain, the answer says so honestly.", BODY),
    SP(6),
]

# ── Section A: Basic Project Questions (1-15) ──────────────────────────────
story += [P("<b>Section A: Basic Project Questions</b>", H3)]
story += qa("What is CarbonIQ?",
    "CarbonIQ is an AI-powered web application that analyses, predicts, and communicates the energy consumption and carbon emissions of GPU computing workloads in an HPC data centre. It integrates DCGM telemetry, Slurm scheduler data, IEA carbon intensity data, and SAS Viya machine-learning models into a single dashboard.")
story += qa("What problem does CarbonIQ solve?",
    "HPC cluster operators lack per-workload energy measurement, energy prediction models, carbon accounting, and a unified dashboard. CarbonIQ provides all four by merging DCGM+Slurm data, training a Random Forest energy predictor, calculating Scope 2 emissions, and serving everything through a web application.")
story += qa("What are the three team members' contributions?",
    "Member 1 preprocesses raw DCGM and Slurm data into a clean 96,893-row dataset with engineered features and train/val/test splits. Member 2 trains a Random Forest model (PROC HPFOREST, 200 trees) to predict GPU energy. Member 3 calculates carbon emissions, trains carbon intensity forecasting models, and implements optimization scenarios.")
story += qa("What technologies does the project use?",
    "SAS Viya (PROC HPFOREST, PROC GRADBOOST, PROC ARIMA, PROC FOREST), Python (FastAPI, Pandas, NumPy, Uvicorn), React 18 (TypeScript, Vite, Tailwind CSS, Recharts, Three.js / @react-three/fiber), and standard CSV files as the data interchange format.")
story += qa("How many rows are in the main dataset?",
    "96,893 rows in master_dataset_integrated.csv (one per GPU device per job). This aggregates to 74,849 unique jobs after deduplication in the integration program.")
story += qa("What is the role of id_job?",
    "id_job is the Slurm job ID — the unique join key that connects Member 1's telemetry data to Member 2's predictions. The integration program merges by id_job to compare predicted vs actual energy and detect anomalies.")
story += qa("What is DCGM?",
    "DCGM (Data Center GPU Manager) is NVIDIA's tool for monitoring GPU health and performance in data centres. It collects per-GPU metrics like energy consumption (Joules), power draw (Watts), SM utilization (%), memory utilization, PCIe bandwidth, and temperature.")
story += qa("What is Slurm?",
    "Slurm is an open-source HPC job scheduler. It manages job queues, allocates resources (CPUs, GPUs, memory), and records metadata like job ID, partition, priority, time limit, and job type.")
story += qa("What is the difference between recorded energy and predicted energy?",
    "Recorded energy (actual_energy_joules) is measured by DCGM after the job runs — it is ground truth. Predicted energy (P_target_energy) is the Random Forest model's estimate of what the energy should be, based on job metadata. The difference (residual) is used for anomaly detection.")
story += qa("What is the carbon intensity value used?",
    "615.1726506 gCO₂/kWh — the India national average power sector CO₂ intensity. This is a proxy figure from IEA data, not a real-time or location-specific measurement.")
story += qa("What are the total emissions calculated?",
    "1,634.73 kg CO₂ from 2,657.35 kWh of recorded energy across 91,899 valid non-zero-energy jobs. This equals approximately 1.635 tonnes.")
story += qa("Is the 10% optimization saving real?",
    "No. It is explicitly labelled as an illustrative scenario — a 10% algorithmic efficiency improvement applied to recorded energy measurements. No actual optimisation has been applied to the cluster. The saving of 163.47 kg CO₂ is hypothetical.")
story += qa("How many anomalies were detected?",
    "21,929 anomalous workloads out of 74,849 total (29.3%). At the device-instance level, 28,887 anomalies were detected out of 96,893 instances (29.8%).")
story += qa("What is the architecture of the application?",
    "Decoupled three-tier: SAS Viya produces CSV exports offline; FastAPI reads CSVs and serves 19 REST endpoints; React frontend consumes the API and visualises data. The frontend never connects directly to SAS Viya.")
story += qa("Why is the architecture decoupled?",
    "So the application works as a standalone local system without requiring a live SAS Viya connection. The SAS pipeline runs once (or periodically) and exports CSVs. The backend and frontend run independently using those CSVs.")

# ── Section B: Dataset Questions (16-25) ──────────────────────────────────
story += [SP(6), P("<b>Section B: Dataset Questions</b>", H3)]
story += qa("How many columns does master_dataset_integrated.csv have?",
    "47 columns covering GPU telemetry (energy, power, utilization, bandwidth, memory) and Slurm job metadata (id_job, partition, job_type, priority, cpus_req, gres_req, mem_req, timelimit, timestamps).")
story += qa("What is the data_split column in ML_MODEL_READY.csv?",
    "It labels each row as TRAIN, VALIDATION, or TEST. The split was done at the job level (not observation level) using a random uniform distribution with seed 20261114. 70% of jobs → TRAIN, 15% → VALIDATION, 15% → TEST.")
story += qa("Why split at the job level, not observation level?",
    "To prevent data leakage. If the same job's GPU instances appear in both training and test sets, the model could memorise that job's energy pattern and appear to perform well on test. Splitting by job ensures the model is tested on truly unseen jobs.")
story += qa("What missing values exist in the dataset?",
    "mem_req_kb is missing when the job didn't specify memory (flagged by mem_req_unspecified=1). clean_timelimit is missing when timelimit=4294967295 (the sentinel for 'unspecified'). Both are imputed with training-set medians in Program 6.sas.")
story += qa("What is the time range of the national carbon dataset?",
    "January 2019 to November 2025 — 83 monthly observations of India's national power sector CO₂ intensity in gCO₂/kWh. First value: 669.27. Last value: 613.65. The trend is slightly declining.")
story += qa("How many partitions exist in the data?",
    "Three: normal (74,129 jobs — the vast majority), gaia (716 jobs — likely a specialised GPU partition), and test (4 jobs — a testing partition).")
story += qa("What job types are present?",
    "Four: OTHER (48,720 jobs — uncategorised), LLSUB:BATCH (22,198 — batch submissions), LLSUB:INTERACTIVE (3,359 — interactive sessions), LLMAPREDUCE:MAP (572 — MapReduce map tasks).")
story += qa("Why do the timestamps show 1970?",
    "These are artefacts of the HPC export format. The Slurm timestamps were likely stored as epoch values that lost their proper conversion. The energy measurements themselves are valid and are not affected by this issue.")

# ── Section C: SAS Questions (26-35) ──────────────────────────────────────
story += [SP(6), P("<b>Section C: SAS Questions</b>", H3)]
story += qa("What is PROC HPFOREST?",
    "PROC HPFOREST is SAS Viya's high-performance Random Forest procedure. It trains an ensemble of decision trees on large datasets, using bootstrap sampling and random feature selection. It supports both interval (continuous) and nominal (categorical) targets and inputs.")
story += qa("What is PROC HP4SCORE?",
    "PROC HP4SCORE scores new data using a previously trained HPFOREST model binary. It loads the .bin model file and applies it to the input dataset, producing predicted values (P_target_energy for regression).")
story += qa("What is PROC GRADBOOST?",
    "PROC GRADBOOST is SAS Viya's Gradient Boosting procedure. It builds trees sequentially — each new tree corrects the errors of the previous ensemble. It typically uses shallow trees (maxdepth=3) as weak learners.")
story += qa("What is PROC FOREST?",
    "PROC FOREST is SAS's standard Random Forest procedure (not high-performance). Member 3 used it for carbon intensity forecasting with maxdepth=5 and ntree=200. It differs from PROC HPFOREST in that it runs on a single machine rather than distributed.")
story += qa("What is PROC ARIMA?",
    "PROC ARIMA fits an AutoRegressive Integrated Moving Average model to time-series data. Member 3 used ARIMA(1,1,1) — one autoregressive term, one order of differencing, one moving average term — to forecast 12 months ahead of carbon intensity.")
story += qa("What does 'identify var=value(1)' mean in PROC ARIMA?",
    "The '(1)' means first-order differencing: the model works on the difference between consecutive values (value_t - value_{t-1}) rather than the raw values. This makes the time series stationary (constant mean and variance).")
story += qa("What SAS libraries are defined in the integration program?",
    "Seven: mem1 (data/processed), mem2 (member_2_module_1_gpu_energy), mem3 (member_3_module_2_carbon_intelligence), carboniq (integration), out_m1 (outputs/module_1_gpu_energy), out_m2 (outputs/module_2_carbon_intelligence), out_root (outputs).")
story += qa("What does PROC SORT NODUPKEY do?",
    "It sorts the dataset by the specified BY variables and removes duplicate rows that have the same key values. In the integration program, it's used to deduplicate on workload_instance_id (the composite key of id_job + Node + gpu_id).")
story += qa("How does the integration program merge Member 1 and Member 2 data?",
    "Using a MERGE statement with BY id_job. Member 1's clean dataset (m1_dedup) and Member 2's predictions (m2_predictions_clean) are sorted by id_job and merged. The IN= flags track which dataset contributed each row.")

# ── Section D: Random Forest Questions (36-50) ───────────────────────────
story += [SP(6), P("<b>Section D: Random Forest and Machine Learning Questions</b>", H3)]
story += qa("Why did you select Random Forest for energy prediction?",
    "Random Forest handles mixed feature types (interval and nominal) without preprocessing, is robust to outliers, doesn't require feature scaling, provides natural feature importance, and works well with high-dimensional data. It's a standard choice for tabular regression in SAS Viya.")
story += qa("Why did you use 200 trees?",
    "More trees reduce prediction variance through averaging. 200 is a common default that balances accuracy with computation time. Beyond 200-500 trees, accuracy gains are typically marginal while computation cost grows linearly.")
story += qa("What is bootstrap sampling in Random Forest?",
    "Each tree is trained on a random sample of the training data drawn with replacement. Some observations appear multiple times in a tree's training set; others are left out (out-of-bag). This creates diversity among trees, making the ensemble more robust.")
story += qa("What is random feature selection?",
    "At each split point in each tree, only a random subset of features is considered for the split. This prevents all trees from always splitting on the same dominant feature, increasing diversity and reducing overfitting.")
story += qa("How does a regression tree make a prediction?",
    "The tree routes the input through a series of binary splits (e.g., 'Is cpus_req > 4?'). At each leaf node, the prediction is the average of all training observations that reached that leaf. The Random Forest averages the predictions of all 200 trees.")
story += qa("What is the difference between interval and nominal inputs in SAS?",
    "Interval = continuous numeric values (cpus_req, priority). Nominal = categorical values treated as categories (job_type, partition). SAS PROC HPFOREST handles both natively — nominal inputs are split using category subsets, interval inputs using threshold splits.")
story += qa("What is the target variable in the RF model?",
    "target_energy — set equal to energyconsumed_joules by Member 1's Program 2.sas. It is the DCGM-measured energy consumption for each GPU device instance during a job, in Joules.")
story += qa("What is P_target_energy?",
    "P_target_energy is the predicted value produced by PROC HP4SCORE. The 'P_' prefix is SAS's convention for predicted columns. It represents the Random Forest's estimate of the energy that a GPU device instance should have consumed given its job metadata.")
story += qa("What is the unit of P_target_energy?",
    "The target variable (target_energy) was set equal to energyconsumed_joules, which is in Joules. Therefore P_target_energy is also in Joules. However, this unit relationship has not been independently validated — we treat it as Joules based on the target definition, not on external verification.")
story += qa("What is _WARN_ in the prediction output?",
    "_WARN_ is a SAS scoring diagnostic column. It contains warning codes if the scoring process encountered issues (e.g., new category levels not seen during training). In our dataset, this column is empty for most rows, indicating clean scoring.")
story += qa("What is ensemble learning?",
    "Ensemble learning combines multiple models (in our case, 200 decision trees) to produce a better prediction than any single model. The idea is that individual trees make different errors, and averaging cancels out these errors.")
story += qa("What is the difference between Random Forest and Gradient Boosting?",
    "Random Forest builds trees independently and averages them (bagging). Gradient Boosting builds trees sequentially — each new tree corrects the errors of the previous ensemble (boosting). RF is better for high-variance data; GB is better for smooth patterns like time series.")
story += qa("Why does Gradient Boosting outperform Random Forest on carbon intensity forecasting?",
    "Carbon intensity is a smooth, low-variance time series. GB's sequential error correction handles trends and seasonality better. RF's independent-tree averaging works well for high-variance cross-sectional data like GPU energy but is less suited to sequential patterns.")
story += qa("What is overfitting and how does Random Forest prevent it?",
    "Overfitting is when a model memorises training data instead of learning general patterns. Random Forest prevents it through: (1) bootstrap sampling (each tree sees different data), (2) random feature selection (each split considers different features), (3) averaging (individual tree errors cancel out), and (4) maxdepth limiting tree complexity.")
story += qa("What is the leafsize parameter?",
    "leafsize=1 means each leaf node must contain at least 1 observation. This allows very fine-grained predictions but can lead to overfitting on individual cases. A larger leafsize (e.g., 5) would force the model to average more observations per leaf, reducing variance but potentially missing fine patterns.")

# ── Section E: Formula Questions (51-60) ──────────────────────────────────
story += [SP(6), P("<b>Section E: Formula Questions</b>", H3)]
story += qa("What is MAE and how is it calculated?",
    "MAE = (1/n) × Σ|y_i − ŷ_i|. It's the average absolute difference between actual and predicted values. Our test MAE = 84,599.87 J. On average, the model's prediction is off by ~84,600 Joules. MAE is easy to interpret because it's in the same units as the target.")
story += qa("What is RMSE and how is it calculated?",
    "RMSE = √[(1/n) × Σ(y_i − ŷ_i)²]. It's the square root of the average squared error. Our test RMSE = 135,612.20 J. RMSE penalises large errors more than MAE (squaring amplifies them). RMSE > MAE means there are some very large prediction errors.")
story += qa("What does R² mean?",
    "R² = 1 − (SS_res / SS_tot) where SS_res = Σ(y_i − ŷ_i)² and SS_tot = Σ(y_i − ȳ)². It measures the proportion of variance explained by the model. R²=1 is perfect, R²=0 means the model is no better than predicting the mean. Our test R² = 0.353 means the model explains 35.3% of energy variance.")
story += qa("Why is the R² value relatively low?",
    "GPU energy spans 4 orders of magnitude — from 0 J (failed jobs) to 528,000 J (large batch jobs). A single regression model struggles with this extreme range. The input features (CPUs, GPUs, memory, time limit) don't capture all factors affecting energy (code efficiency, workload intensity, GPU temperature, thermal throttling).")
story += qa("How do you convert joules to kWh?",
    "Energy(kWh) = Energy(J) / 3,600,000. This is because 1 kW = 1000 W and 1 hour = 3600 seconds, so 1 kWh = 1000 × 3600 = 3,600,000 J. Example: 157,521 J / 3,600,000 = 0.04376 kWh.")
story += qa("How do you calculate carbon emissions?",
    "Emissions(kg CO₂) = Energy(kWh) × Carbon_Intensity(gCO₂/kWh) / 1000. The division by 1000 converts grams to kilograms. Example: 0.04376 kWh × 615.17 / 1000 = 0.02692 kg CO₂.")
story += qa("Why divide by 1000 in the emissions formula?",
    "Carbon intensity is in grams per kWh (gCO₂/kWh), but we want emissions in kilograms. 1 kg = 1000 g, so we divide by 1000. Without this, the result would be in grams.")
story += qa("What is the formula for the optimization scenario?",
    "Optimized_Energy = Actual_Energy × 0.90 (10% reduction). Emissions_Saved = Baseline_Emissions − Optimized_Emissions. Example: 2,657.35 × 0.90 = 2,391.61 kWh; 1,634.73 − 1,471.25 = 163.47 kg CO₂ saved.")
story += qa("What is the formula for the green-shifting scenario?",
    "Shifted_Emissions = Energy(kWh) × Min_Intensity(518.52) / 1000. Savings_Pct = (Baseline − Shifted) / Baseline × 100. This uses the minimum observed carbon intensity as the target window, rather than the national average.")
story += qa("What is the anomaly threshold for PREDICTION_RESIDUAL_OUTLIER?",
    "If |actual − predicted| > 3 × RMSE = 3 × 135,612.20 = 406,836.6 J, the workload is flagged. The 3× multiplier is a common statistical convention for outlier detection (3-sigma rule).")

# ── Section F: Carbon Questions (61-70) ───────────────────────────────────
story += [SP(6), P("<b>Section F: Carbon Emissions Questions</b>", H3)]
story += qa("What is carbon intensity?",
    "Carbon intensity measures how much CO₂ is emitted per unit of electricity generated, in grams of CO₂ per kilowatt-hour (gCO₂/kWh). India's national average is 615.17 gCO₂/kWh, meaning each kWh of grid electricity produces ~615 grams of CO₂.")
story += qa("Why do you use a national-average carbon intensity?",
    "We don't have real-time, location-specific carbon intensity data matched to individual workloads. The national average is a proxy — it gives an approximate emissions figure. In a production system, we would use real-time grid intensity from the regional grid operator.")
story += qa("What are Scope 2 emissions?",
    "Scope 2 emissions are indirect emissions from the generation of purchased electricity consumed by the reporting entity. They are distinguished from Scope 1 (direct emissions from owned sources) and Scope 3 (other indirect emissions in the value chain).")
story += qa("Why are predicted-energy emissions not shown?",
    "Because the unit of the predicted energy (P_target_energy) has not been independently validated. The target was set equal to energyconsumed_joules, but we have not confirmed that the RF model's predictions are directly comparable to DCGM's recorded measurements in terms of what they represent (peak vs average vs total energy). Calculating emissions from unvalidated predictions could mislead users.")
story += qa("How many valid energy observations are there?",
    "91,899 valid observations (jobs with energyconsumed_joules > 0 and not missing). The remaining ~5,005 are zero or missing energy rows, which are filtered out by the 'if energyconsumed_joules > 0' condition in the SAS code.")
story += qa("What is the difference between energy, carbon intensity, and carbon emissions?",
    "Energy is the amount of electricity consumed (kWh). Carbon intensity is the CO₂ emitted per unit of electricity (gCO₂/kWh). Carbon emissions = energy × carbon intensity — the total CO₂ produced. Energy is measured by DCGM. Carbon intensity comes from the IEA. Emissions are calculated.")
story += qa("What is the green-shifting optimization?",
    "If flexible workloads are shifted to hours when grid carbon intensity is at its minimum (518.52 gCO₂/kWh instead of the average 615.17), additional emissions are avoided. The formula: shifted_emissions = energy × 518.52 / 1000. The savings percentage = (baseline − shifted) / baseline × 100.")
story += qa("What is the total energy saved in the 10% scenario?",
    "265.73 kWh — calculated as 2,657.35 × 0.10. This saves 163.47 kg CO₂ = 265.73 × 615.17 / 1000. The 10% figure is illustrative — it assumes algorithmic code optimisation can reduce energy consumption by 10%.")

# ── Section G: Backend Questions (71-80) ───────────────────────────────────
story += [SP(6), P("<b>Section G: FastAPI Backend Questions</b>", H3)]
story += qa("What is FastAPI and why was it chosen?",
    "FastAPI is a modern Python web framework for building APIs. It was chosen because it's fast (ASGI-based), has automatic OpenAPI documentation, supports type hints and validation via Pydantic, and is easy to use with Pandas for CSV data serving.")
story += qa("How does the backend read SAS-generated CSV files?",
    "Using pandas.read_csv(). The backend resolves file paths relative to the repository root (BASE_DIR = parent of backend/). Two large DataFrames are cached at startup; smaller CSVs are read on each request.")
story += qa("What is CORS and why is it configured?",
    "CORS (Cross-Origin Resource Sharing) is a browser security mechanism that blocks requests from one origin to another. The frontend (port 5173) and backend (port 8000) are different origins. CORS middleware with allow_origins=['*'] permits all cross-origin requests. The Vite proxy also handles this by making requests same-origin.")
story += qa("How does the /api/energy/distribution endpoint work?",
    "It takes the predicted_energy_joules column from the cached workload DataFrame, drops zeros (log scale requires positive values), computes log10 of each value, divides the log range into 10 equal-width bins, and counts how many values fall in each bin. Returns the bin labels, ranges, and counts.")
story += qa("How does pagination work in the workloads endpoint?",
    "The skip and limit query parameters control pagination. skip defaults to 0 (start from beginning), limit defaults to 50 (max 100). The endpoint returns {total, skip, limit, items} where total is the unfiltered count and items is the page slice: df.iloc[skip : skip+limit].")
story += qa("What error handling does the backend implement?",
    "Missing CSV files → HTTP 404 with JSON error body. Missing required columns → HTTP 500. Invalid query parameters → FastAPI automatic 422 via Pydantic. NaN/inf in response → _to_records() safety loop converts to None. Empty cached DataFrame → HTTP 404.")
story += qa("How does the PDF serving endpoint work?",
    "/api/reports/file/{filename} uses FastAPI's FileResponse to stream the PDF binary. It sets Content-Disposition: inline (not attachment) so the browser renders it, X-Frame-Options: SAMEORIGIN to allow iframe embedding, and Access-Control-Allow-Origin: * for cross-origin access. Path traversal is prevented by checking os.path.abspath starts with REPORTS_DIR.")
story += qa("Why was Content-Disposition: inline important?",
    "FileResponse with a filename parameter defaults to Content-Disposition: attachment, which triggers a download instead of displaying the PDF. Changing to inline tells the browser to render the PDF in the iframe. Without this fix, the PDF viewer was blank.")
story += qa("What is the /api/summary endpoint?",
    "It aggregates data from 5+ CSVs and the cached DataFrames into a single response covering all modules: workloads, energy (RF metrics + partition breakdown), emissions, optimization, anomalies, carbon models, and national trend first/last values. This avoids multiple round trips from the client.")
story += qa("How are NaN values handled in JSON responses?",
    "The _clean() function replaces inf/-inf with pd.NA and converts the DataFrame to object dtype, then replaces NA with None. The _to_records() function adds a safety loop that catches any remaining float NaN/inf and sets them to None, which JSON serialises as null.")

# ── Section H: React Questions (81-90) ─────────────────────────────────────
story += [SP(6), P("<b>Section H: React Frontend Questions</b>", H3)]
story += qa("How does the frontend fetch data from the backend?",
    "All API calls go through apiService.ts, which uses the native fetch API with a 20-second timeout (AbortSignal.timeout). Each method constructs a URL with buildUrl() (appends query params), calls apiFetch<T>() (typed generic), and returns a typed Promise.")
story += qa("How does tab navigation work?",
    "App.tsx holds a single activeTab state (string). The Navbar renders 8 buttons. Clicking a button calls onTabChange(id), which sets the state. The main content area uses conditional rendering: {activeTab === 'overview' && <OverviewDashboard />}. No React Router is used.")
story += qa("What state management approach is used?",
    "Each module manages its own state with React hooks (useState, useEffect, useCallback). There is no global state manager (no Redux, Zustand, or Context). The apiService object is a singleton with static methods — no state to manage.")
story += qa("How are loading and error states handled?",
    "Each module has loading (boolean), error (string | null), and data state. On mount, loading=true. The .then() sets data, .catch() sets error, .finally() sets loading=false. The render checks: if loading → spinner, if error → error box, if data → charts/table.")
story += qa("What chart library is used?",
    "Recharts 2.12 — a React-native charting library. We use BarChart, LineChart, PieChart, RadarChart, ResponsiveContainer, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ReferenceLine, Cell, and Pie components.")
story += qa("How does the Vite proxy work?",
    "In vite.config.ts, the proxy config maps /api/* to http://127.0.0.1:8000. When the browser requests http://localhost:5173/api/overview, Vite intercepts it and forwards it to http://127.0.0.1:8000/api/overview. This makes the request same-origin from the browser's perspective.")
story += qa("What is the iframe src for the PDF viewer?",
    "The iframe uses a relative URL: selectedReport.url (e.g., '/api/reports/file/GPU%20Energy...pdf'). This goes through the Vite proxy, making it same-origin. The download link uses the absolute URL: API_BASE + selectedReport.url (e.g., 'http://localhost:8000/api/reports/file/...').")
story += qa("How are filters implemented in the energy module?",
    "Three dropdown selects (partition, job type, anomaly flag) store their values in useState. A useCallback (fetchWorkloads) builds the API params from these states. A useEffect depends on fetchWorkloads, so it re-fetches whenever a filter changes.")
story += qa("What is React StrictMode and why does it matter?",
    "StrictMode intentionally double-mounts components in development to catch bugs. Effects run twice (mount → unmount → mount). Our code handles this with a mounted boolean flag: the cleanup sets mounted=false, preventing state updates after unmount.")
story += qa("Is there any remaining mock or dummy data?",
    "Yes — the 3D Digital Twin scene uses mockRacks from mockClusterData.ts (illustrative 8-rack, 64-GPU layout). This is clearly labelled in the UI with an amber disclaimer. All other modules use real API data. No mock data appears in KPI cards, charts, or tables.")

# ── Section I: 3D Questions (91-95) ────────────────────────────────────────
story += [SP(6), P("<b>Section I: 3D Visualization Questions</b>", H3)]
story += qa("What 3D libraries are used?",
    "Three.js 0.164 (core WebGL library), @react-three/fiber 8.16 (React renderer for Three.js — lets you write Three.js scenes as JSX components), and @react-three/drei 9.105 (helper components like OrbitControls, Text, Float).")
story += qa("How are the GPU racks modelled?",
    "Each rack is a Three.js group with: a main cabinet box (1.2×3.6×1.4 units, PBR material with metalness=0.85), 8 server blade faceplates (flat boxes), 8 ventilation grille planes, 8 blinking LED spheres (animated via useFrame sine wave on opacity), and a floating text label (rack ID + power/temp).")
story += qa("Is the 3D scene using real data?",
    "No — the rack layout, temperatures, power figures, and GPU node details are illustrative, generated by mockClusterData.ts. The KPI cards on the same page show real data from the API. This split is disclosed in the UI with an amber disclaimer.")
story += qa("What is thermal heatmap mode?",
    "When enabled, rack chassis colour maps to temperature: >78°C → red (#ef4444), >65°C → amber (#f59e0b), >50°C → cyan (#06b6d4), ≤50°C → green (#10b981). This gives a quick visual overview of thermal distribution across the data centre.")
story += qa("How do the LED lights animate?",
    "Each LED's opacity follows: 0.35 + sin(time × 4 + index + rackCharOffset) × 0.45. The useFrame hook from @react-three/fiber provides the clock. The rackCharOffset (from rack.id.charCodeAt(5)) desynchronises the blinking pattern across racks so they don't all blink in unison.")

# ── Section J: Integration & Difficult Questions (96-100+) ─────────────────
story += [SP(6), P("<b>Section J: Integration and Difficult Questions</b>", H3)]
story += qa("How do the three members' modules connect?",
    "Through the integration program (carboniq_full_integration.sas). It imports Member 1's master_dataset_integrated.csv, merges it with Member 2's energy_predictions by id_job, applies the five-rule anomaly detection engine, then applies Member 3's carbon intensity factor to compute emissions. The output is three CSVs that the FastAPI backend reads.")
story += qa("What is the difference between the device-instance level and workload level?",
    "Device-instance level = 96,893 rows (one per GPU per job). Workload level = 74,849 rows (one per unique job, aggregated via PROC SQL GROUP BY id_job). A job using 2 GPUs has 2 device instances but 1 workload. KPIs like total energy are summed at device level; anomaly flags are max-aggregated to workload level.")
story += qa("Why is the anomaly count different at the two levels?",
    "Executive summary reports 28,887 anomaly instances (device level, out of 96,893). The workload table shows 21,929 anomalous workloads (out of 74,849). A job with 2 GPUs where only 1 is anomalous counts as 1 at workload level (max(is_anomaly)=1) but 1 at device level. Multiple anomalous devices in the same job collapse to 1 workload.")
story += qa("What are the limitations of your project?",
    "(1) R²=0.35 is low — energy spans 4 orders of magnitude. (2) The 10% optimization is illustrative, not measured. (3) National carbon intensity is a static proxy, not real-time. (4) The 3D scene is illustrative, not from real topology. (5) Carbon forecasting outputs are not surfaced in the dashboard. (6) No authentication. (7) No real-time data ingestion. (8) Predicted-energy emissions are excluded pending unit validation.")
story += qa("What would you improve if you had more time?",
    "Log-transform the target to improve R². Train separate models per job type. Surface ARIMA carbon forecasts on the dashboard. Add real-time DCGM streaming. Implement user authentication. Connect to live SAS Viya for interactive reports.")
story += qa("How would you deploy this to production?",
    "Run the FastAPI backend behind Gunicorn/Uvicorn with multiple workers. Build the React frontend with npm run build and serve the dist/ folder via Nginx. Configure Nginx to proxy /api/* to the backend. Add HTTPS. Add authentication. Add a database for user sessions. Schedule periodic SAS pipeline runs to refresh CSVs.")
story += qa("What is the significance of seed=12345?",
    "The seed ensures reproducibility. With the same seed, PROC HPFOREST generates the same random bootstrap samples and feature subsets every time it runs. Without a fixed seed, each run would produce a slightly different model. The seed lets us reproduce exact results.")
story += qa("How does the Vite proxy help with PDF embedding?",
    "The iframe src is /api/reports/file/... (relative). Without the proxy, the browser would try to load this from localhost:5173, which doesn't serve PDFs. With the proxy, Vite forwards the request to localhost:8000, which serves the PDF. This makes the request same-origin, so X-Frame-Options: SAMEORIGIN doesn't block it.")
story += qa("What is the difference between PROC HPFOREST and PROC FOREST?",
    "PROC HPFOREST is the high-performance version designed for distributed SAS Viya environments — it can run on multiple nodes. PROC FOREST is the single-machine version. Member 2 used HPFOREST for the large GPU energy dataset; Member 3 used FOREST for the smaller carbon intensity dataset.")
story += qa("Why do you have both a Gradient Boosting and a Random Forest model for carbon intensity?",
    "To compare their performance. Gradient Boosting (RMSE=3.98) significantly outperformed Random Forest (RMSE=14.54) on the smooth carbon intensity time series. This demonstrates that different algorithms suit different data types: RF for high-variance cross-sectional data, GB for smooth sequential data.")

story += [SP(8), PageBreak()]

# ── Additional Viva Questions (continuing from 100+) ──────────────────────
story += [SP(6), P("<b>Section K: Additional Technical Questions</b>", H3)]
story += qa("What is the workload_instance_id and why is it needed?",
    "workload_instance_id = catx('_', id_job, Node, gpu_id). It uniquely identifies each GPU device instance within a job. A job using 2 GPUs on 1 node has 2 device instances with different gpu_id values. This key is used for deduplication in PROC SORT NODUPKEY.")
story += qa("What does the _WARN_ column in rf_test_predictions.csv contain?",
    "_WARN_ is a SAS scoring diagnostic. It's typically empty, indicating no warnings during scoring. If non-empty, it might contain codes for issues like new category levels in nominal inputs that weren't seen during training.")
story += qa("What is the role of month_sin and month_cos in the carbon intensity models?",
    "They are cyclical encodings of the month number: sin(2π×month/12) and cos(2π×month/12). This wraps months around a circle so that December (12) and January (1) are adjacent in feature space. Without this, the model would treat December and January as maximally distant, which is wrong for seasonal data.")
story += qa("How does the backend cache improve performance?",
    "Two large DataFrames (74,849 and 96,893 rows) are loaded once at startup into global variables. Subsequent requests filter/sort/group these in-memory DataFrames without re-reading CSVs. This reduces I/O latency from ~100ms (disk read) to ~5ms (memory filter).")
story += qa("What is the role of the Navbar health check?",
    "The Navbar polls /api/health every 15 seconds. If the backend is running, it shows 'API Connected' in green. If not, it shows 'API Offline' in red. This gives immediate visual feedback that the data shown on the page is live, not cached or stale.")
story += qa("What happens if the backend is down when the user opens a page?",
    "The API fetch fails, .catch() sets the error state, and the page shows an error box with the error message and instructions to start the backend. No data is displayed. This is intentional — there are no hardcoded fallback values.")
story += qa("What is the difference between the overview endpoint and the summary endpoint?",
    "/api/overview reads 3 CSVs (executive summary, RF performance, optimization) and returns a composite JSON with ~12 top-level fields. /api/summary is more comprehensive — it reads 5+ CSVs, runs partition/anomaly groupbys on the cached DataFrame, and returns a nested JSON with all module sections. The Executive Summary page uses /api/summary; the Overview page uses /api/overview.")
story += qa("Why doesn't the application use a SQL database?",
    "Because the data is static (produced by SAS and exported as CSVs). There are no real-time writes, no transactions, no relationships to enforce. A SQL database would add complexity without benefit. Pandas reads CSVs fast enough for this dataset size (96K rows).")
story += qa("What is the role of the Executive Summary page?",
    "It aggregates all modules into a single printable report with 7 sections: project KPIs, Member 1 preprocessing, Member 2 RF model, anomaly detection, Member 3 carbon intelligence, optimization scenario, and data sources/limitations. The print button calls window.print() for PDF export.")
story += qa("How would you validate the energy prediction unit?",
    "By comparing P_target_energy against DCGM energyconsumed_joules for a held-out set of known-good workloads (no anomalies, non-zero energy). If the mean ratio P_target_energy / energyconsumed_joules is close to 1.0 with low variance, the units are confirmed as Joules. If the ratio is far from 1.0, the model may be predicting a different quantity (e.g., average power rather than total energy).")
story += qa("What is the significance of the 518.52 gCO₂/kWh green-window value?",
    "It is the minimum observed monthly carbon intensity in the IEA dataset. If all flexible workloads could be shifted to months/hours with this intensity, emissions would be reduced by (615.17 − 518.52) / 615.17 = 15.7%. This is a theoretical maximum, not achievable in practice.")
story += qa("How does the anomaly severity priority work?",
    "Rules are evaluated in order: Rule 1 (ZERO_ENERGY) first, then Rule 2 (INTEGRAL_MISMATCH), etc. The first matching rule sets the anomaly type and severity. A workload can only have one primary anomaly type. If a workload matches multiple rules, the highest-priority rule wins.")
story += qa("What is the ZOMBIE_IDLE_WORKLOAD anomaly?",
    "It flags jobs where powerusage_watts_avg > 80W (GPU is drawing power), avgsmutilization_pct < 1% (GPU is doing almost no compute), and totalexecutiontime_sec > 300 (ran for more than 5 minutes). This means a GPU was allocated and consuming power but performing no useful work — a 'zombie' job wasting energy.")
story += qa("What is the SENSOR_INTEGRAL_MISMATCH anomaly?",
    "It flags jobs where |actual_energy_joules − expected_energy_joules| > 100,000 J, where expected_energy = powerusage_watts_avg × totalexecutiontime_sec (the physical integral of power over time). A large discrepancy means the energy counter doesn't match what the power readings imply — possible sensor drift or reporting inconsistency.")
story += qa("What is the ZERO_ENERGY_ACTIVE_POWER anomaly?",
    "It flags jobs where actual_energy_joules = 0 but powerusage_watts_avg > 0. This means the power sensor reported active power draw during the job, but the energy counter registered zero. This is likely a DCGM telemetry drop — the energy counter failed to accumulate during the job.")
story += qa("How many Critical anomalies were found?",
    "1,257 ZOMBIE_IDLE_WORKLOAD instances — the only CRITICAL-severity anomaly type. These represent GPUs that consumed power for over 5 minutes while doing almost no computation. At workload level, this represents jobs that should potentially be cancelled or rescheduled.")
story += qa("What is the role of the _TYPE_ and _FREQ_ columns in the emissions summary?",
    "They are PROC MEANS output columns. _TYPE_=0 means all observations were included (no BY-group splitting). _FREQ_=91,899 is the count of observations used in the summary. These are SAS internal columns, not meaningful project data — the frontend ignores them.")
story += qa("How does the backend handle the case where the visualizations/ directory is empty?",
    "The /api/reports endpoint returns {reports: [], total: 0, directory: 'visualizations/'}. The frontend SasViyaStudio component shows an empty-state message: 'No PDF reports found' with instructions to add PDFs to the visualizations/ directory.")
story += qa("What is the production build process?",
    "cd dashboard/frontend && npm run build. This runs tsc (TypeScript check) then vite build (bundling). Output goes to dist/. The build splits Three.js, Recharts, and Lucide into separate vendor chunks for better caching. The dist/ folder can be served by any static file server, with /api/ proxied to the backend.")
story += qa("How does the Tailwind configuration define the dark theme?",
    "tailwind.config.js extends the theme with custom colours: carbon.bg (#05070f — near-black background), cyber.cyan (#00f5ff — primary accent), cyber.neon (#00ff88 — secondary accent). Custom shadows (glow-cyan, glow-neon) create the futuristic glow effect. The cyber-grid background image creates the faint grid pattern. index.css defines .glass-panel with backdrop-filter: blur(16px) for the glassmorphism effect.")
story += qa("What is the air gap between the SAS layer and the web application?",
    "The SAS programs run on a remote SAS Viya server and export CSVs to the repository. The FastAPI backend reads those CSVs. There is no live connection between the web application and SAS Viya. This means the dashboard shows historical data (from the last SAS pipeline run), not real-time SAS computations. The gap is intentional — it makes the application fully functional without SAS Viya access.")

story += [SP(8), PageBreak()]

# ═══════════════════════════════════════════════════════════════════════════
# BUILD AND RUN
# ═══════════════════════════════════════════════════════════════════════════
# Flatten any accidentally nested lists in the story
flat = []
for item in story:
    if isinstance(item, list):
        flat.extend(item)
    else:
        flat.append(item)
story = flat

doc = SimpleDocTemplate(
    OUT,
    pagesize=A4,
    leftMargin=1.5*cm, rightMargin=1.5*cm,
    topMargin=2.0*cm, bottomMargin=1.8*cm,
    title="CarbonIQ Complete Project Explanation & Viva Preparation",
    author="CarbonIQ Team — VIT",
)

doc.build(story, onFirstPage=on_cover, onLaterPages=on_page)

print(f"PDF generated: {OUT}")
print(f"Size: {os.path.getsize(OUT) / 1024:.1f} KB")
