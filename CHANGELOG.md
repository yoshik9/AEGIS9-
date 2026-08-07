# Changelog
===========

All notable changes to the AEGIS project will be documented in this file.

## [0.1.0] - 2026-08-03
### Added
- Complete production-grade folder structure framework.
- Standalone `collector` daemon module with system metrics collectors (`psutil`) and normalization adapters.
- FastAPI backend application scaffold with `/health` and version routes.
- Modular `ml` folder layout for preprocessing, training, inference, explainability (XAI), models, and validation pipelines.
- Modular `analytics` engine stubs for trends, statistics, forecasting, and health metric indexes.
- Modular `decision` engine stubs for computing composite node health scores, severities, and action recommendations.
- Standard Pydantic schemas and corresponding TypeScript type contracts for telemetry data pipelines.
- Multi-component Docker Compose and configuration files.
- Walkthroughs, database designs, and architectural decision record (ADR) docs.
