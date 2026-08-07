# AEGIS System Architecture Reference
======================================

This document explains the high-level architecture of AEGIS, outlining how modules connect to construct a production-ready observability platform.

## Architecture Diagram

```
+--------------------------------------------------------+
|                      Host Node                         |
|  +--------------------+      +----------------------+  |
|  |  psutil Collection | ---> | Standalone Collector |  |
|  +--------------------+      +----------------------+  |
+-----------------------------------------|--------------+
                                          | HTTP POST
                                          v
+--------------------------------------------------------+
|                    Central Backend                     |
|  +--------------------------------------------------+  |
|  |                FastAPI Gateway                   |  |
|  +--------------------------------------------------+  |
|         |                     |                   |    |
|         v                     v                   v    |
|  +------------+       +---------------+   +---------+  |
|  | ML Engine  |       | Analytics/XAI |   | DB (Pg) |  |
|  +------------+       +---------------+   +---------+  |
|         |                     |                        |
|         +----------+----------+                        |
|                    v                                   |
|       +-------------------------+                      |
|       | Decision-Support Engine |                      |
|       +-------------------------+                      |
+--------------------|-----------------------------------+
                     | HTTP API / WebSockets
                     v
+--------------------------------------------------------+
|                     React Client                       |
|           +-------------------------------+            |
|           |       Zustand State Store     |            |
|           +-------------------------------+            |
|           |     Component Dashboard UI    |            |
|           +-------------------------------+            |
+--------------------------------------------------------+
```

## System Submodules

### 1. Standalone Collector
Responsible for polling physical host platform states (CPU, RAM, Hard Disk, Net I/O, process tables), adapting metrics representation formats, and transmitting payloads to the backend API endpoint.

### 2. Core Backend Gateway
The web gateway exposing REST API controllers. Handles ingest requests, serves time-series data views, registers system alerts, and triggers analytical tasks.

### 3. Machine Learning Engine
Houses preprocessing pipes, offline training runs, online scoring, SHAP local explanation, and validation tracking.

### 4. Decision Support Engine
Ingests metric anomalies and calculates composite node health indices. Suggests remediation actions and prioritizes incidents by severity categories.

### 5. Frontend Client
Visualizes time-series graphs, tracks active notifications, lists remediation strategies, and highlights ML diagnostic explanations.
