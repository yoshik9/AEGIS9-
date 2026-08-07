# AEGIS — AI-driven Explainable General Intelligence for System Observability
=============================================================================

AEGIS is a production-grade software engineering foundation for real-time system telemetry aggregation, anomaly detection, explainable AI diagnostics, and decision support.

## Project Structure Overview

```
AEGIS-Yos/
├── backend/            # FastAPI web server and routing gateway
├── collector/          # Standalone client collector process
├── analytics/          # Trends, forecasting, and descriptive statistics
├── ml/                 # Machine learning models, pipelines, and SHAP explainability
├── decision/           # Node health scoring and operational recommender engine
├── frontend/           # React + TypeScript client dashboard
├── datasets/           # Local repositories for training data (raw, processed, synthetic)
├── saved_models/       # Serialized models (.pkl, .xgb) repository
├── reports/            # Output metrics summaries and templating
├── tests/              # Unified test suites (backend, collector, ML, frontend)
├── docs/               # System documentation, design decisions, and workflows
└── scripts/            # Automations and startup launchers
```

## Quick Start

### Automated Setup
To install dependencies for both the backend and frontend:
```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

### Launching the Stack Concurrently
You can launch the FastAPI Backend, standalone Collector daemon, and Vite React frontend concurrently using:
```bash
chmod +x scripts/run_all.sh
./scripts/run_all.sh
```

### Running with Docker Compose
```bash
docker-compose up --build
```

For detailed guides, please refer to:
- [Setup Guide](docs/setup.md)
- [Workflow Guide](docs/workflow.md)
- [Architecture & Design Decisions](docs/decisions.md)
- [API Contract Specs](docs/api-spec.md)
- [Telemetry Schema Contract](docs/telemetry-schema.md)
