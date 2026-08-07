# AEGIS Architectural Decisions (ADR)
=====================================

This document outlines the rationale behind key architecture choices made in the AEGIS foundation.

## 1. Decoupled Standalone Collector
- **Decision**: Separate telemetry collection (`collector/` folder) from the main FastAPI server application (`backend/` folder).
- **Rationale**:
  - *Modularity*: The backend shouldn't depend on how we pull platform hardware statistics.
  - *Scalability*: In production systems, the collection daemon runs locally on monitored host nodes, while a centralized backend consolidates events from multiple nodes.
  - *Robustness*: If the backend goes down (e.g. for maintenance or database migrations), local collectors continue running and can retry metrics delivery.

## 2. Pydantic-Backed Telemetry Schemas as the Canonical Data Contract
- **Decision**: Define strict Pydantic schemas for the `TelemetryPayload` and keep the frontend TypeScript definitions (`frontend/src/types/telemetry.ts`) strictly mapped to them.
- **Rationale**:
  - *Maintainability*: Prevents inconsistencies. Changing a field name requires updating only the schemas and adapters, leaving backend query logic untouched.
  - *Self-Documentation*: Auto-generates type definitions in our OpenAPI specification.

## 3. Dedicated Decision-Support Layer
- **Decision**: Create a distinct `decision/` top-level directory containing `health_score.py`, `correlation.py`, `recommender.py`, and `severity.py`.
- **Rationale**:
  - *Modularity*: Keeps machine learning pipelines (which output raw probability anomaly values) decoupled from business logic alerting policies (which raise notifications and recommend recovery operations).
  - *Student Implementability*: Simplifies development by separating AI model construction (statistical models, feature scales) from rule-based operations suggestions.

## 4. Structured JSON Logging Format
- **Decision**: Dual-mode logging (`app.core.logging`) allowing human-readable stdout logging in local development mode and flat JSON output in production/staging environments.
- **Rationale**:
  - *Extensibility*: Easily connects with Loki or ElasticSearch agents.
  - *Tracing*: Attaching UUID request headers (`X-Request-ID`) correlates backend request execution with telemetry ingestion pipelines.
