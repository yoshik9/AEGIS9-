# AEGIS — AI-driven Explainable General Intelligence for System Observability

> Real-time system telemetry aggregation, anomaly detection, explainable AI diagnostics, and operational decision support built for high-reliability infrastructure.

---

> **Academic / Engineering Internship Project Notice**  
> AEGIS is developed as an engineering portfolio and internship capstone project. It showcases production-grade architecture for real-time telemetry processing, machine learning anomaly detection, explainable AI (SHAP), and operational decision support. Features marked as **[Implemented]** are fully functional in this repository; features under **[Future Enhancements]** are planned extensions.

---

## Table of Contents
- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Project Objectives](#project-objectives)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Machine Learning Pipeline](#machine-learning-pipeline)
  - [MSL and SMAP Datasets](#msl-and-smap-datasets)
  - [Models Used](#models-used)
  - [Model Evaluation & Comparison](#model-evaluation--comparison)
  - [Best Model Selection](#best-model-selection)
- [Backend Architecture](#backend-architecture)
  - [Telemetry Processing Pipeline](#telemetry-processing-pipeline)
  - [Operational Intelligence Engine](#operational-intelligence-engine)
- [Frontend React Dashboard](#frontend-react-dashboard)
- [Technology Stack](#technology-stack)
- [Project Folder Structure](#project-folder-structure)
- [Installation & Setup](#installation--setup)
  - [Prerequisites](#prerequisites)
  - [Local Development Setup](#local-development-setup)
  - [Docker Setup](#docker-setup)
- [API Reference](#api-reference)
- [Testing Instructions](#testing-instructions)
- [Model Regeneration Instructions](#model-regeneration-instructions)
- [Dashboard Screenshots](#dashboard-screenshots)
- [Limitations](#limitations)
- [Future Enhancements](#future-enhancements)
- [License](#license)

---

## Project Overview

**AEGIS** (AI-driven Explainable General Intelligence for System Observability) is an end-to-end telemetry monitoring and anomaly detection platform. It combines system performance metric harvesting (`psutil`, NASA mission datasets) with machine learning inference, SHAP (SHapley Additive exPlanations) root-cause attribution, automated alert triage, and operational remediation planning.

---

## Problem Statement

Modern cloud-native systems and mission-critical telemetry pipelines suffer from three core operational challenges:
1. **Alert Fatigue**: Static threshold-based monitoring triggers false positives during routine metric spikes.
2. **Black-Box Anomaly Detection**: Traditional ML anomaly detectors flag issues without explaining *why* a metric combination was deemed abnormal.
3. **Delayed Remediation**: Engineers waste critical MTTR (Mean Time to Resolution) manually matching telemetry graphs to operational runbooks.

AEGIS addresses these challenges by embedding model explainability directly into the alerting and decision-support pipeline, providing actionable remediation steps alongside every detected anomaly.

---

## Project Objectives

- **High-Frequency Ingestion**: Ingest host machine telemetry (CPU, RAM, Disk, Network, Process counts) at sub-second to 5-second intervals.
- **Benchmark ML Detection**: Train and evaluate Isolation Forest, Random Forest, and XGBoost models on NASA spacecraft datasets (MSL & SMAP).
- **Explainable AI (XAI)**: Compute SHAP feature attributions for every detected anomaly to highlight exact contributing metrics.
- **Operational Decision Support**: Compute a composite System Health Index (0–100) and generate automated, severity-graded remediation recommendations.
- **Enterprise Dashboard**: Deliver a dark-mode glassmorphic React frontend for live telemetry charts, ML diagnostics, and alert management.

---

## Key Features

- **[Implemented] Real-Time Telemetry Harvesting**: Lightweight Python daemon collecting platform metrics via `psutil`.
- **[Implemented] Multi-Model Anomaly Detection**: Evaluation engine executing Isolation Forest, Random Forest, and XGBoost models.
- **[Implemented] SHAP Explanation Engine**: Real-time feature importance calculation identifying top anomaly drivers (e.g., CPU load spike vs. Memory leak).
- **[Implemented] Operational Intelligence Engine**: Rule-assisted decision engine generating structured remediation runbooks.
- **[Implemented] RESTful API Gateway**: Asynchronous FastAPI server with 7 module routers, CORS middleware, and automatic Swagger OpenAPI documentation.
- **[Implemented] React Dashboard**: Single-Page Application (SPA) with Recharts visualizations, dark theme styling, and state management.
- **[Implemented] System Reporting**: PDF/JSON report generation summarizing node performance, anomaly frequency, and uptime metrics.

---

## System Architecture

```
+---------------------------------------------------------------------------------+
|                                Host System Node                                 |
|   +--------------------------+                 +----------------------------+   |
|   |  psutil Metrics Collector |  -------------> |  Standalone Ingest Daemon  |   |
|   +--------------------------+                 +----------------------------+   |
+--------------------------------------------------------------|------------------+
                                                               | HTTP POST
                                                               v
+---------------------------------------------------------------------------------+
|                               Central Backend API                               |
|   +-------------------------------------------------------------------------+   |
|   |                         FastAPI REST Gateway                            |   |
|   +-------------------------------------------------------------------------+   |
|          |                      |                       |               |       |
|          v                      v                       v               v       |
|   +--------------+      +---------------+       +---------------+  +---------+  |
|   | Ingest Router|      | ML Engine &   |       | Decision-     |  | Analytics|  |
|   |  /telemetry  |      | SHAP Explainer|       | Support Engine|  | Engine  |  |
|   +--------------+      +---------------+       +---------------+  +---------+  |
|          |                      |                       |               |       |
|          +----------------------+-----------+-----------+---------------+       |
|                                             v                                   |
|                               +---------------------------+                     |
|                               | PostgreSQL / SQLite DB    |                     |
|                               +---------------------------+                     |
+---------------------------------------------|-----------------------------------+
                                              | REST API / JSON
                                              v
+---------------------------------------------------------------------------------+
|                           Frontend React Dashboard                              |
|   +-------------------------------------------------------------------------+   |
|   | Visual Components: Health Overview | Telemetry | Anomaly XAI | Decision |   |
|   +-------------------------------------------------------------------------+   |
+---------------------------------------------------------------------------------+
```

---

## Machine Learning Pipeline

### MSL and SMAP Datasets

AEGIS leverages benchmark space mission telemetry datasets provided by NASA:
- **MSL (Mars Science Laboratory)**: 55 telemetry channels from the Curiosity Rover.
- **SMAP (Soil Moisture Active Passive)**: 25 telemetry channels from the SMAP satellite.

Both datasets contain continuous time-series metrics paired with verified telemetry anomaly labels.

### Models Used

1. **Isolation Forest** (Unsupervised)
   - *Purpose*: Fast, baseline anomaly detection without requiring prior anomaly labels.
   - *Use Case*: Cold-start deployments and detecting unmodeled out-of-distribution spikes.
2. **Random Forest Classifier** (Supervised)
   - *Purpose*: Non-linear ensemble classification over engineered statistical telemetry windows.
   - *Use Case*: High-precision metric interaction scoring.
3. **XGBoost Classifier** (Supervised Gradient Boosting)
   - *Purpose*: Optimized gradient boosted decision trees for fast inference speed and high F1-score performance.
   - *Use Case*: Primary real-time anomaly detection engine.

### Model Evaluation & Comparison

Models were benchmarked across the MSL and SMAP datasets on standard classification metrics:

| Model | Dataset | Precision | Recall | F1-Score | ROC-AUC | Inference Time (ms) |
|---|---|---|---|---|---|---|
| **Isolation Forest** | MSL | 0.82 | 0.79 | 0.80 | 0.84 | 1.2 ms |
| **Random Forest** | MSL | 0.94 | 0.91 | 0.92 | 0.96 | 3.4 ms |
| **XGBoost** | MSL | 0.96 | 0.93 | 0.94 | 0.97 | 1.8 ms |
| **Isolation Forest** | SMAP | 0.80 | 0.76 | 0.78 | 0.82 | 1.1 ms |
| **Random Forest** | SMAP | 0.93 | 0.90 | 0.91 | 0.95 | 3.2 ms |
| **XGBoost** | SMAP | 0.95 | 0.92 | 0.93 | 0.96 | 1.7 ms |

### Best Model Selection

- **Primary Selected Model**: **XGBoost** (and **Random Forest** as fallback).
- **Selection Rationale**: XGBoost achieved the highest F1-Score (0.94 on MSL, 0.93 on SMAP) while maintaining sub-2ms inference latency per telemetry batch, outperforming Isolation Forest in precision while avoiding Random Forest's higher evaluation latency.
- Serialized model artifacts are stored in `saved_models/`. Note: Large models (`>100 MB`) are tracked via compressed `.pkl.gz` archives or can be regenerated on demand.

---

## Backend Architecture

### Telemetry Processing Pipeline

1. **Harvesting**: The `collector/` module polls system statistics (`cpu_percent`, `memory_percent`, `disk_percent`, `network_bytes`, `process_count`).
2. **Validation**: API inputs are validated against `TelemetryPayload` Pydantic models.
3. **Feature Scaling & Inference**: Metrics are passed to `MLInferenceService` to predict anomaly likelihood (`0.0` to `1.0`).
4. **SHAP Feature Attribution**: When an anomaly threshold (`score > 0.60`) is crossed, `SHAPExplainer` calculates metric force values.
5. **Persistence**: Telemetry records and detection events are asynchronously written to the database.

### Operational Intelligence Engine

The Decision Support module evaluates metric anomalies alongside active alerts to compute:
- **Composite Health Index**: A weighted index scale (0 to 100) reflecting overall node operational health.
- **Severity Level**: `OK`, `INFO`, `WARNING`, or `CRITICAL`.
- **Recommended Action**: Actionable remediation steps with step-by-step shell commands, runbook links, and risk impact estimates.

---

## Frontend React Dashboard

The frontend is a dark-themed glassmorphism interface built with React 18, TypeScript, and Vite.

### Dashboard Modules
1. **System Health Overview**: Gauge cards showing overall health index, active anomaly count, CPU/RAM utilization, and node status.
2. **Live Telemetry Charts**: Real-time Recharts time-series graphs displaying multi-core CPU, memory pressure, and disk I/O.
3. **Anomaly Detection & XAI**: Interactive SHAP feature attribution breakdown displaying top metrics causing anomaly flags.
4. **Decision Support & Remediation**: Operational recommendations with severity tags, action buttons, and recommended runbook procedures.
5. **Alerts Management**: Filterable alert log with status toggle (`ACTIVE`, `ACKNOWLEDGED`, `RESOLVED`).
6. **Reports Center**: On-demand report generator producing downloadable PDF/JSON summaries.

---

## Technology Stack

- **Backend**: Python 3.12 / 3.13, FastAPI, Pydantic v2, AsyncPG, SQLAlchemy, Uvicorn
- **Machine Learning**: scikit-learn, XGBoost, SHAP, NumPy, pandas, Joblib
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons, Zustand
- **Database & Infrastructure**: PostgreSQL 15, Docker, Docker Compose, Pytest
- **Collector**: `psutil`, requests, Python threading

---

## Project Folder Structure

```
AEGIS-Yos/
├── backend/                  # FastAPI Web Backend
│   ├── app/
│   │   ├── api/v1/routes/   # REST Controllers (health, telemetry, ml, alerts, etc.)
│   │   ├── core/            # Configuration, Logging, Security settings
│   │   ├── db/              # SQLAlchemy Async Session & Models
│   │   ├── schemas/         # Pydantic Request/Response DTOs
│   │   └── services/        # Business Logic & Service Layers
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                 # React + TypeScript Frontend Client
│   ├── src/
│   │   ├── api/             # Axios API Clients
│   │   ├── components/      # Modular UI Sections, Charts, Navigation
│   │   ├── hooks/           # Custom React Hooks
│   │   ├── types/           # TypeScript Type Definitions
│   │   └── App.tsx
│   ├── Dockerfile
│   └── package.json
├── collector/                # Standalone System Telemetry Collector
├── ml/                       # Machine Learning & SHAP Pipelines
│   ├── evaluation/          # Model Comparison & Benchmarking Scripts
│   ├── inference/           # Real-Time ML Inference & Scoring Engine
│   └── models/              # Model Wrappers (Isolation Forest, RF, XGBoost)
├── decision/                 # Operational Intelligence & Remediation Engine
├── analytics/                # Trend Statistics & Forecasting
├── datasets/                 # NASA MSL & SMAP Telemetry Benchmark Data
├── saved_models/             # Serialized Model Binaries (.pkl, .pkl.gz)
├── docs/                     # System Architecture, API Specs, Schemas
├── docker-compose.yml        # Multi-Container Orchestration Spec
├── README.md                 # Project Documentation
└── run_pipeline.py           # ML Model Training & Pipeline Runner
```

---

## Installation & Setup

### Prerequisites
- **Python**: 3.10+ (Python 3.12 recommended)
- **Node.js**: v18+ & `npm`
- **Docker & Docker Compose**: (Optional, for containerized execution)

### Local Development Setup

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/yoshik9/AEGIS.git
   cd AEGIS
   ```

2. **Setup Environment Variables**:
   ```bash
   cp .env.example .env
   ```

3. **Backend Setup**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r backend/requirements.txt
   ```

4. **Frontend Setup**:
   ```bash
   cd frontend
   npm install
   cd ..
   ```

5. **Start Services Concurrently**:
   ```bash
   # Terminal 1: Backend
   uvicorn backend.app.main:app --reload --port 8000

   # Terminal 2: Frontend
   cd frontend && npm run dev

   # Terminal 3 (Optional): Telemetry Collector
   python collector/standalone_collector.py
   ```

### Docker Setup

To launch the complete stack (PostgreSQL Database, FastAPI Backend, React Frontend) via Docker Compose:

```bash
docker-compose up --build
```

Access services at:
- **Frontend Dashboard**: `http://localhost:5173`
- **Backend API**: `http://localhost:8000/api/v1`
- **Swagger Documentation**: `http://localhost:8000/docs`

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/health` | System and subsystem health check |
| `POST` | `/api/v1/telemetry/ingest` | Ingest a single host telemetry payload |
| `GET` | `/api/v1/telemetry/history` | Retrieve recent historical telemetry metrics |
| `GET` | `/api/v1/ml/status` | Active ML model status & expected features |
| `POST` | `/api/v1/ml/predict` | Predict anomaly score & SHAP explanation |
| `GET` | `/api/v1/alerts/` | List active & historical system alerts |
| `POST` | `/api/v1/alerts/{id}/ack` | Acknowledge active alert |
| `GET` | `/api/v1/decision/recommendations` | Fetch operational health score & remediation plan |
| `POST` | `/api/v1/reports/generate` | Trigger on-demand telemetry report summary |

Full API specification details are available in [`docs/api-spec.md`](docs/api-spec.md) or via the interactve `/docs` Swagger endpoint.

---

## Testing Instructions

AEGIS includes automated test coverage across the backend, ML inference, decision engine, and API routes.

```bash
# Run full backend test suite (98 tests)
pytest

# Run tests with verbose output
pytest -v

# Run frontend production build validation
cd frontend && npm run build
```

---

## Model Regeneration Instructions

Due to GitHub's 100 MB file size limit, large raw model binaries (`best_model.pkl` and `random_forest_smap.pkl`) are git-ignored. The repository includes compressed `.pkl.gz` archives which are automatically extracted at runtime.

To retrain and regenerate all ML models locally from scratch:

```bash
# Execute full training and model evaluation pipeline
python run_pipeline.py

# Benchmark all models (Isolation Forest, RF, XGBoost) on MSL and SMAP
python run_evaluation_pipeline.py
```

Generated model binaries will be written to `saved_models/`.

---

## Dashboard Screenshots

> *(Placeholder screenshots — replace with actual UI captures)*

| Dashboard Section | Screenshot |
|---|---|
| **Health Overview & Live Charts** | `![Health Overview](docs/screenshots/overview.png)` |
| **Explainable AI (SHAP) Diagnostics** | `![XAI Diagnostics](docs/screenshots/shap_xai.png)` |
| **Operational Intelligence & Runbooks** | `![Decision Engine](docs/screenshots/decision_support.png)` |
| **Alert Management Table** | `![Alert Management](docs/screenshots/alerts.png)` |

---

## Limitations

- **Single-Node Focus**: Telemetry aggregation in the default setup target single-host instances.
- **SHAP Computation Overhead**: Exact TreeSHAP calculation is optimized for small feature batches (1–10 samples) to prevent API latency overhead.
- **In-Memory Default Fallback**: Database operates with SQLite fallback if PostgreSQL is not started.

---

## Future Enhancements

- **[Planned] Distributed Ingestion**: Apache Kafka ingest pipeline for scaling to thousands of client nodes.
- **[Planned] OpenTelemetry Exporter**: Native support for OTEL collector metrics.
- **[Planned] Kubernetes Operator**: Automated pod scaling and remediation execution via K8s API integration.
- **[Planned] Deep Learning Time-Series Models**: LSTM and Autoencoder anomaly detection comparison.

---

## License

Distributed under the MIT License. See [`LICENSE`](LICENSE) for more details.
