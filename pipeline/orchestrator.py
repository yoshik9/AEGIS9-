"""
Pipeline Orchestrator
=====================
Main workflow coordinator that connects all AEGIS modules end-to-end:
Telemetry Collector → Telemetry Adapter → Data Validation → Preprocessing
→ Feature Engineering → Random Forest Inference → Decision Support Engine
→ Health Score → Alert Generation → Store Prediction History.

Uses Dependency Injection for loose coupling and clean architecture.
"""

from datetime import datetime, timezone
import logging
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np

# Ensure backend and project root are on sys.path
_BASE_DIR = Path(__file__).resolve().parents[1]
if str(_BASE_DIR) not in sys.path:
    sys.path.insert(0, str(_BASE_DIR))
_BACKEND_DIR = _BASE_DIR / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

# Ingesting existing AEGIS modules cleanly without modifying them
from app.services.alert_service import AlertService, get_alert_service
from collector.adapters.base_adapter import BaseAdapter
from collector.collectors.base_collector import BaseCollector
from decision.decision_engine import DecisionSupportEngine
from ml.inference.service import MLInferenceService, PredictionResult
from ml.preprocessing.feature_engineering import TelemetryFeatureEngineer
from ml.preprocessing.preprocessing import TelemetryPreprocessor
from pipeline.history import PredictionHistoryStore, PredictionRecord
from pipeline.logger_config import get_pipeline_logger
from pipeline.nasa_adapter import NASATelemetryAdapter
from pipeline.nasa_collector import NASATelemetryCollector
from pipeline.operational_intelligence import OperationalIntelligenceEngine, OperationalSummaryPrinter


class PipelineOrchestrator:
    """
    AEGIS Telemetry Processing Pipeline Orchestrator.
    Manages end-to-end telemetry lifecycle from ingestion to alert, operational intelligence & history store.
    """

    def __init__(
        self,
        collector: Optional[BaseCollector] = None,
        adapter: Optional[BaseAdapter] = None,
        preprocessor: Optional[TelemetryPreprocessor] = None,
        feature_engineer: Optional[TelemetryFeatureEngineer] = None,
        inference_service: Optional[MLInferenceService] = None,
        decision_engine: Optional[DecisionSupportEngine] = None,
        alert_service: Optional[AlertService] = None,
        operational_intelligence_engine: Optional[OperationalIntelligenceEngine] = None,
        history_store: Optional[PredictionHistoryStore] = None,
        logger: Optional[logging.Logger] = None,
        buffer_window_size: int = 10,
    ) -> None:
        """
        Constructs Orchestrator with Dependency Injection of AEGIS modules.
        Defaults to primary implementation classes if not provided.
        """
        self.logger = logger or get_pipeline_logger()
        
        # Injected or default modules
        self.collector = collector or NASATelemetryCollector(mission="SMAP")
        self.adapter = adapter or NASATelemetryAdapter()
        self.preprocessor = preprocessor or TelemetryPreprocessor(method="standard")
        self.feature_engineer = feature_engineer or TelemetryFeatureEngineer()
        self.inference_service = inference_service or MLInferenceService.get_instance()
        self.decision_engine = decision_engine or DecisionSupportEngine()
        self.alert_service = alert_service or AlertService()
        self.operational_intelligence_engine = (
            operational_intelligence_engine or OperationalIntelligenceEngine()
        )
        self.history_store = history_store or PredictionHistoryStore()

        self.buffer_window_size = buffer_window_size
        self._raw_buffer: List[np.ndarray] = []
        self._scaler_fitted = False

        self.logger.info(
            "PipelineOrchestrator initialized successfully with all AEGIS sub-modules.",
            extra={"stage": "INIT", "telemetry_id": "-", "record_index": "-"}
        )

    def _warmup_scaler(self, sample_records: List[np.ndarray]) -> None:
        """Fits scaler on warm-up sample data to prevent data leakage during stream processing."""
        if not sample_records:
            return
        X_sample = np.vstack(sample_records)
        X_clean = self.preprocessor.handle_missing_values(X_sample)
        self.preprocessor.scaler.fit(X_clean)
        self._scaler_fitted = True
        self.logger.info(
            f"Pre-fitted StandardScaler on warm-up telemetry array shape {X_sample.shape}",
            extra={"stage": "PREPROCESSING", "telemetry_id": "-", "record_index": "-"}
        )

    def process_record(self, raw_payload: Dict[str, Any]) -> PredictionRecord:
        """
        Executes a single telemetry record through the entire AEGIS pipeline order:
        Collector Payload → Adapter/Validation → Preprocessing → Feature Engineering
        → Random Forest Inference → Decision Support & Health Score → Alert Service
        → Prediction History Store.

        Args:
            raw_payload: Dict emitted from TelemetryCollector.

        Returns:
            PredictionRecord saved in PredictionHistory.
        """
        telemetry_id = raw_payload.get("telemetry_id", "TEL-UNKNOWN")
        rec_idx = raw_payload.get("record_index", 0)

        # ── Stage 1 & 2: Telemetry Ingestion, Validation & Normalization ─────────
        self.logger.info(
            f"Stage 1 & 2: Ingested & validating record #{rec_idx}",
            extra={"stage": "INGEST_ADAPT", "telemetry_id": telemetry_id, "record_index": rec_idx}
        )
        normalized = self.adapter.adapt(raw_payload)
        raw_feat = normalized["features"]

        # Maintain buffer for stream feature engineering
        self._raw_buffer.append(raw_feat)
        if len(self._raw_buffer) > self.buffer_window_size:
            self._raw_buffer.pop(0)

        # ── Stage 3: Data Preprocessing & Scaling ──────────────────────────────
        self.logger.info(
            "Stage 3: Preprocessing telemetry features (missing check & scaling)",
            extra={"stage": "PREPROCESSING", "telemetry_id": telemetry_id, "record_index": rec_idx}
        )
        
        # Fit scaler on initial records if not yet fitted
        if not self._scaler_fitted:
            self._warmup_scaler(self._raw_buffer)

        buffer_arr = np.vstack(self._raw_buffer)
        buffer_clean = self.preprocessor.handle_missing_values(buffer_arr)
        
        if self._scaler_fitted:
            buffer_scaled = self.preprocessor.scaler.transform(buffer_clean)
        else:
            buffer_scaled = buffer_clean

        # Current record scaled vector
        current_scaled = buffer_scaled[-1:]

        # ── Stage 4: Feature Engineering (Derivatives & Rolling Stats) ──────────
        self.logger.info(
            "Stage 4: Extracting temporal derivatives and rolling statistical features",
            extra={"stage": "FEATURE_ENG", "telemetry_id": telemetry_id, "record_index": rec_idx}
        )
        
        if len(buffer_scaled) > 1:
            der_buf = self.feature_engineer.add_temporal_derivatives(buffer_scaled)
            fe_buf = self.feature_engineer.add_rolling_features(der_buf, window_size=min(5, len(buffer_scaled)))
            engineered_vector = fe_buf[-1:]
        else:
            # First record fallback
            der_feat = np.hstack([current_scaled, np.zeros_like(current_scaled), np.zeros_like(current_scaled)])
            fe_feat = np.hstack([der_feat, der_feat, np.zeros_like(der_feat)])
            engineered_vector = fe_feat

        # ── Stage 5: Random Forest Inference ──────────────────────────────────
        self.logger.info(
            "Stage 5: Executing Random Forest Anomaly Model Inference",
            extra={"stage": "INFERENCE", "telemetry_id": telemetry_id, "record_index": rec_idx}
        )
        
        pred_result: PredictionResult = self.inference_service.predict(engineered_vector)

        # ── Stage 6: Decision Support Engine & Health Score ─────────────────────
        self.logger.info(
            "Stage 6: Computing Health Score and evaluating Decision Support rules",
            extra={"stage": "DECISION_ENGINE", "telemetry_id": telemetry_id, "record_index": rec_idx}
        )
        
        # Map prediction result to system metrics format expected by DecisionSupportEngine
        simulated_cpu = min(100.0, max(5.0, pred_result.anomaly_score * 100.0))
        simulated_mem = min(100.0, max(10.0, (pred_result.anomaly_score ** 0.8) * 90.0))
        metrics = {
            "cpu_percent": simulated_cpu,
            "memory_percent": simulated_mem,
            "disk_percent": 15.0,
        }

        active_anomalies = []
        if pred_result.is_anomaly:
            active_anomalies.append({
                "metric_name": "cpu_percent",
                "anomaly_score": pred_result.anomaly_score,
            })

        decision_output = self.decision_engine.evaluate_node_state(metrics, active_anomalies)
        health_score = round(decision_output["health_score"], 2)
        overall_severity = decision_output["overall_severity"]
        remediations = decision_output["remediation_actions"]

        # ── Stage 7: Alert Generation ─────────────────────────────────────────
        self.logger.info(
            "Stage 7: Evaluating Alert Service triggers",
            extra={"stage": "ALERT_SERVICE", "telemetry_id": telemetry_id, "record_index": rec_idx}
        )
        
        alert_resp = self.alert_service.generate_alert_from_prediction(
            hostname=normalized["hostname"],
            anomaly_score=pred_result.anomaly_score,
            severity=overall_severity,
            metric_name="telemetry_channel",
            extra={
                "telemetry_id": telemetry_id,
                "mission": normalized["mission"],
                "record_index": rec_idx,
                "health_score": health_score,
            },
        )
        alert_dict = alert_resp.model_dump() if alert_resp else None

        # ── Stage 8: Operational Intelligence Engine ───────────────────────────
        self.logger.info(
            "Stage 8: Executing Operational Intelligence Engine (RCA & Recommendation)",
            extra={"stage": "OPERATIONAL_INTEL", "telemetry_id": telemetry_id, "record_index": rec_idx}
        )

        context_metrics = {
            **metrics,
            "telemetry_id": telemetry_id,
            "mission": normalized["mission"],
            "record_index": rec_idx,
            "anomaly_score": pred_result.anomaly_score,
            "raw_features": raw_feat,
            "active_anomalies": active_anomalies,
        }

        op_summary = self.operational_intelligence_engine.analyze(
            prediction=pred_result.prediction,
            confidence=pred_result.confidence,
            health_score=health_score,
            severity=overall_severity,
            generated_alert=alert_dict,
            telemetry_metrics=context_metrics,
        )

        # Print per-record terminal operational summary
        OperationalSummaryPrinter.print_summary(op_summary, record_index=rec_idx)

        # ── Stage 9: Store Prediction History ──────────────────────────────────
        self.logger.info(
            f"Stage 9: Persisting prediction record into History Store (Prediction={pred_result.prediction}, Health={health_score})",
            extra={"stage": "HISTORY_STORE", "telemetry_id": telemetry_id, "record_index": rec_idx}
        )

        history_record = PredictionRecord(
            timestamp=datetime.now(timezone.utc).isoformat(),
            telemetry_id=telemetry_id,
            prediction=pred_result.prediction,
            confidence=pred_result.confidence,
            health_score=health_score,
            severity=overall_severity,
            generated_alert=alert_dict,
            recommendation=remediations,
            mission=normalized["mission"],
            record_index=rec_idx,
            anomaly_score=pred_result.anomaly_score,
            true_label=normalized["true_label"],
            inference_time_ms=pred_result.inference_time_ms,
            operational_summary=op_summary.to_dict(),
        )

        self.history_store.append(history_record)
        return history_record

    def run(
        self,
        max_records: Optional[int] = 50,
        mission: str = "SMAP",
        interval_ms: float = 0.0,
    ) -> Dict[str, Any]:
        """
        Executes end-to-end pipeline run over a stream of telemetry records.

        Args:
            max_records: Max number of records to process.
            mission: "SMAP" or "MSL"
            interval_ms: Milliseconds delay between streaming records.

        Returns:
            Dict containing pipeline execution summary.
        """
        self.logger.info(
            f"=== Launching Telemetry Processing Pipeline (Mission: {mission}, Limit: {max_records}) ===",
            extra={"stage": "START", "telemetry_id": "-", "record_index": "-"}
        )
        start_time = time.perf_counter()

        # Update collector mission if changed
        if isinstance(self.collector, NASATelemetryCollector) and self.collector.mission != mission.upper():
            self.collector = NASATelemetryCollector(mission=mission, interval_ms=interval_ms)
        
        # Warmup buffer initialization from dataset
        if isinstance(self.collector, NASATelemetryCollector) and self.collector.dataset:
            warmup_samples = [row for row in self.collector.dataset.X_test[:50]]
            self._warmup_scaler(warmup_samples)

        processed_count = 0
        for raw_payload in self.collector.stream(max_records=max_records):
            try:
                self.process_record(raw_payload)
                processed_count += 1
            except Exception as err:
                self.logger.error(
                    f"Pipeline processing error on record #{raw_payload.get('record_index')}: {err}",
                    exc_info=True,
                    extra={"stage": "ERROR", "telemetry_id": raw_payload.get("telemetry_id", "-"), "record_index": raw_payload.get("record_index", "-")}
                )

        duration = round(time.perf_counter() - start_time, 3)
        summary = self.history_store.summary()
        summary["pipeline_runtime_sec"] = duration
        summary["throughput_rps"] = round(processed_count / duration, 2) if duration > 0 else 0.0

        self.logger.info(
            f"=== Pipeline Run Completed! Processed {processed_count} records in {duration}s ===",
            extra={"stage": "COMPLETE", "telemetry_id": "-", "record_index": "-"}
        )

        return summary
