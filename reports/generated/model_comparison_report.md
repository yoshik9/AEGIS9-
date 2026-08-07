# AEGIS Telemetry Anomaly Detection — Model Comparison & Evaluation Report

**Generated At:** `2026-08-03 15:03:00`  
**Evaluated Models:** `6`

## 1. Overall Model Rankings

| Rank | Mission | Model | F1-Score | ROC-AUC | Precision | Recall | Accuracy | Inference Time (s) | Throughput (samples/s) | Composite Score |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **#1** | SMAP | **RandomForest** | `0.7622` | `0.9422` | `0.7269` | `0.8011` | `0.9361` | `1.96358` | `108,887.1` | **`0.8227`** |
| **#2** | SMAP | **XGBoost** | `0.5987` | `0.9098` | `0.4894` | `0.7709` | `0.8678` | `0.17306` | `1,235,471.5` | **`0.7511`** |
| **#3** | MSL | **RandomForest** | `0.4903` | `0.8508` | `0.3956` | `0.6446` | `0.8588` | `0.13857` | `266,036.7` | **`0.6527`** |
| **#4** | MSL | **XGBoost** | `0.4157` | `0.8232` | `0.2978` | `0.6879` | `0.7963` | `0.02438` | `1,511,968.3` | **`0.6304`** |
| **#5** | MSL | **IsolationForest** | `0.0813` | `0.6077` | `0.1346` | `0.0582` | `0.8614` | `0.27611` | `267,023.8` | **`0.2906`** |
| **#6** | SMAP | **IsolationForest** | `0.0821` | `0.4516` | `0.0798` | `0.0846` | `0.7581` | `6.52222` | `65,563.1` | **`0.2471`** |

## 2. Mission Performance Breakdown: MSL

| Model | F1-Score | Precision | Recall | ROC-AUC | Training Time (s) | Inference Time (s) | Composite Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **RandomForest** | `0.4903` | `0.3956` | `0.6446` | `0.8508` | `0.000` | `0.13857` | `0.6527` |
| **XGBoost** | `0.4157` | `0.2978` | `0.6879` | `0.8232` | `0.293` | `0.02438` | `0.6304` |
| **IsolationForest** | `0.0813` | `0.1346` | `0.0582` | `0.6077` | `0.000` | `0.27611` | `0.2906` |

## 2. Mission Performance Breakdown: SMAP

| Model | F1-Score | Precision | Recall | ROC-AUC | Training Time (s) | Inference Time (s) | Composite Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **RandomForest** | `0.7622` | `0.7269` | `0.8011` | `0.9422` | `0.000` | `1.96358` | `0.8227` |
| **XGBoost** | `0.5987` | `0.4894` | `0.7709` | `0.9098` | `4.510` | `0.17306` | `0.7511` |
| **IsolationForest** | `0.0821` | `0.0798` | `0.0846` | `0.4516` | `0.000` | `6.52222` | `0.2471` |

## 3. Telemetry Anomaly Detection Selection Methodology

The best model for AEGIS telemetry monitoring is selected using a weighted composite score:
- **F1-Score (45%)**: Ensures optimal harmonic balance between false alarms and missed anomalies under severe label imbalance.
- **ROC-AUC (25%)**: Measures threshold-agnostic anomaly score separation capability.
- **Recall (20%)**: Emphasizes safety by penalizing undetected spacecraft anomalies.
- **Inference Efficiency (10%)**: Rewards real-time streaming capability on mission control infrastructure.

**Best Overall Selected Model:** `RandomForest` on `SMAP` dataset with Composite Score **`0.8227`**.