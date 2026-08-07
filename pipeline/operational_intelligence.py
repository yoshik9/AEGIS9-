"""
AEGIS Operational Intelligence Engine
======================================
Final AEGIS backend capability that consumes outputs from the Telemetry Processing Pipeline:
- Prediction
- Confidence Score
- Health Score
- Severity Level
- Alert Service Output
- Telemetry Metrics

Generates rule-based Root Cause Analysis (RCA), deterministic Operational Recommendations,
system status classification (Normal / Warning / Critical), and concise operational summaries.
"""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("aegis.pipeline.operational_intelligence")


@dataclass
class OperationalSummary:
    """
    Structured Operational Summary output for a single processed telemetry record.
    """
    timestamp: str
    mission: str
    telemetry_id: str
    system_status: str          # "Normal" | "Warning" | "Critical"
    health_score: float         # [0.0 - 100.0]
    predicted_fault: str        # e.g., "Nominal Operations" | "Anomaly Detected (Fault)"
    severity_level: str         # "LOW" | "MEDIUM" | "HIGH" | "CRITICAL"
    confidence_score: float     # [0.0 - 1.0]
    affected_component: str     # e.g., "CPU Subsystem" | "Telemetry Sensor Array"
    root_cause: str             # Inferred via rule-based RCA
    recommended_action: str     # Deterministic operational recommendation
    alert_status: str           # "NO_ALERT" | "TRIGGERED (<SEVERITY> - <METRIC>)"

    def to_dict(self) -> Dict[str, Any]:
        """Converts OperationalSummary instance to a serializable dictionary."""
        return asdict(self)


class RootCauseAnalyzer:
    """
    Rule-Based Root Cause Analysis (RCA) Engine.
    Uses deterministic heuristic rules (no extra ML models) to infer the most likely
    root cause and affected spacecraft subsystem from telemetry metrics and prediction outputs.
    """

    def analyze(
        self,
        prediction: int,
        health_score: float,
        severity: str,
        metrics: Dict[str, Any],
        anomaly_score: float = 0.0,
    ) -> Tuple[str, str]:
        """
        Infers likely (root_cause, affected_component) based on metrics and anomaly signatures.

        Returns:
            Tuple of (root_cause: str, affected_component: str)
        """
        # Extract raw/simulated telemetry metrics if provided
        cpu = metrics.get("cpu_percent", 0.0)
        mem = metrics.get("memory_percent", 0.0)
        temp = metrics.get("temperature", metrics.get("temp", 0.0))
        voltage = metrics.get("voltage", metrics.get("power", 0.0))

        # Count abnormal metrics
        abnormal_count = 0
        if cpu > 80.0:
            abnormal_count += 1
        if mem > 85.0:
            abnormal_count += 1
        if temp > 80.0:
            abnormal_count += 1
        if 0.0 < voltage < 11.5:
            abnormal_count += 1

        # 1. Multiple abnormal metrics or high severity cascading fault
        if abnormal_count >= 2 or (prediction == 1 and anomaly_score > 0.85 and health_score < 50.0):
            return (
                "Possible cascading fault (Multiple telemetry anomalies detected across channels)",
                "Multi-Subsystem Core"
            )

        # 2. Specific metric thresholds
        if cpu > 80.0:
            return "CPU overload (Excessive compute process utilization)", "CPU Subsystem"
        if mem > 85.0:
            return "Memory pressure (Elevated RAM consumption near capacity)", "Memory Subsystem"
        if temp > 80.0:
            return "Thermal issue (Temperature spike exceeding thermal operating limits)", "Thermal Control Subsystem"
        if 0.0 < voltage < 11.5:
            return "Power instability (Sub-nominal bus voltage reading)", "Power Subsystem"

        # 3. Single telemetry channel / NASA dataset signal anomaly
        if prediction == 1 or severity.upper() in ["HIGH", "CRITICAL"]:
            return (
                f"Telemetry channel signal deviation (Anomaly Score: {anomaly_score:.3f})",
                "Telemetry Sensor Array"
            )

        # 4. Mild warning / trend deviation
        if severity.upper() in ["MEDIUM", "LOW"] and health_score < 85.0:
            return "Subtle telemetry trend variance", "Payload Instrument Bus"

        # 5. Nominal operations
        return "Nominal operations (All telemetry parameters within normal bounds)", "All Systems Nominal"


class OperationalRecommender:
    """
    Deterministic Operational Recommendation Engine.
    Generates actionable operational guidance based on root cause, system status, and severity.
    """

    def recommend(
        self,
        system_status: str,
        severity: str,
        root_cause: str,
        affected_component: str,
    ) -> str:
        """
        Determines the primary recommended operational action.
        """
        sev_upper = severity.upper()
        cause_lower = root_cause.lower()

        # Rule 1: Critical escalation
        if system_status == "Critical" or sev_upper == "CRITICAL" or "cascading fault" in cause_lower:
            return "Escalate for manual inspection (Critical) — Initiate immediate subsystem diagnostic protocol."

        # Rule 2: Service/compute issues
        if "cpu overload" in cause_lower or "memory pressure" in cause_lower:
            return "Restart the affected service — Throttle high-utilization workloads and reclaim memory."

        # Rule 3: Power issues
        if "power instability" in cause_lower or "voltage" in cause_lower:
            return "Verify power subsystem — Cross-check solar array / battery bus voltage telemetry."

        # Rule 4: Sensor calibration / signal deviation
        if "sensor" in cause_lower or "signal deviation" in cause_lower or "telemetry channel" in cause_lower:
            return "Check sensor calibration — Inspect raw channel readings and verify transducer calibration."

        # Rule 5: Thermal issues
        if "thermal issue" in cause_lower or "temperature" in cause_lower:
            return "Inspect thermal cooling loop — Adjust radiator angle and activate secondary heat dissipation."

        # Rule 6: Warning / trend anomalies
        if system_status == "Warning" or sev_upper in ["HIGH", "MEDIUM"]:
            return "Inspect abnormal telemetry trend — Monitor telemetry graphs for escalating variance."

        # Rule 7: Nominal state
        return "Monitor the subsystem — Continue standard telemetry monitoring and nominal operations."


class OperationalIntelligenceEngine:
    """
    Operational Intelligence Engine for AEGIS.
    Consumes outputs from ML inference, Decision Support Engine, and Alert Service to produce
    comprehensive operational summaries, RCA, system status, and actionable recommendations.
    """

    def __init__(
        self,
        rca_analyzer: Optional[RootCauseAnalyzer] = None,
        recommender: Optional[OperationalRecommender] = None,
    ) -> None:
        self.rca_analyzer = rca_analyzer or RootCauseAnalyzer()
        self.recommender = recommender or OperationalRecommender()
        logger.info("OperationalIntelligenceEngine initialized successfully.")

    def classify_system_status(self, prediction: int, health_score: float, severity: str) -> str:
        """
        Classifies current overall system status as Normal, Warning, or Critical.
        """
        sev_upper = severity.upper()
        if health_score < 50.0 or sev_upper == "CRITICAL" or (prediction == 1 and health_score < 60.0):
            return "Critical"
        elif health_score < 80.0 or prediction == 1 or sev_upper in ["HIGH", "MEDIUM"]:
            return "Warning"
        else:
            return "Normal"

    def analyze(
        self,
        prediction: int,
        confidence: float,
        health_score: float,
        severity: str,
        generated_alert: Optional[Dict[str, Any]],
        telemetry_metrics: Dict[str, Any],
    ) -> OperationalSummary:
        """
        Executes operational intelligence analysis over pipeline stage outputs.

        Args:
            prediction: 0 (Normal) or 1 (Anomaly/Fault)
            confidence: Model confidence score [0.0 - 1.0]
            health_score: Spacecraft Health Score [0.0 - 100.0]
            severity: Overall severity string ("low", "medium", "high", "critical")
            generated_alert: Dict returned from AlertService (or None)
            telemetry_metrics: Contextual dictionary containing telemetry metadata & metrics

        Returns:
            Structured OperationalSummary dataclass.
        """
        timestamp = datetime.now(timezone.utc).isoformat()
        mission = str(telemetry_metrics.get("mission", "SMAP")).upper()
        telemetry_id = str(telemetry_metrics.get("telemetry_id", "TEL-UNKNOWN"))
        anomaly_score = float(telemetry_metrics.get("anomaly_score", 0.0))

        # 1. System Status
        system_status = self.classify_system_status(prediction, health_score, severity)

        # 2. Predicted Fault description
        if prediction == 1:
            predicted_fault = f"Anomaly Detected ({severity.upper()} severity)"
        else:
            predicted_fault = "Nominal Operations (No fault detected)"

        # 3. Rule-based Root Cause Analysis
        root_cause, affected_component = self.rca_analyzer.analyze(
            prediction=prediction,
            health_score=health_score,
            severity=severity,
            metrics=telemetry_metrics,
            anomaly_score=anomaly_score,
        )

        # 4. Deterministic Operational Recommendation
        recommended_action = self.recommender.recommend(
            system_status=system_status,
            severity=severity,
            root_cause=root_cause,
            affected_component=affected_component,
        )

        # 5. Alert Status string
        if generated_alert and isinstance(generated_alert, dict):
            alert_sev = generated_alert.get("severity", severity).upper()
            alert_channel = generated_alert.get("metric_name", "channel")
            alert_status = f"TRIGGERED ({alert_sev} - {alert_channel})"
        else:
            alert_status = "NO_ALERT"

        summary = OperationalSummary(
            timestamp=timestamp,
            mission=mission,
            telemetry_id=telemetry_id,
            system_status=system_status,
            health_score=round(health_score, 2),
            predicted_fault=predicted_fault,
            severity_level=severity.upper(),
            confidence_score=round(confidence, 4),
            affected_component=affected_component,
            root_cause=root_cause,
            recommended_action=recommended_action,
            alert_status=alert_status,
        )

        logger.debug(
            f"Generated OperationalSummary for {telemetry_id}: Status={system_status}, RCA='{root_cause}'"
        )
        return summary


class OperationalSummaryPrinter:
    """
    Terminal output renderer for printing clean, professional operational summaries.
    """

    @staticmethod
    def print_summary(summary: OperationalSummary, record_index: Optional[int] = None) -> None:
        """
        Prints a professional operational summary card to the terminal.
        """
        idx_str = f"Record #{record_index} | " if record_index is not None else ""
        print("\n" + "=" * 80)
        print(f"  [OPERATIONAL INTELLIGENCE SUMMARY]  {idx_str}ID: {summary.telemetry_id} | Mission: {summary.mission}")
        print("=" * 80)
        print(f"  • System Status      : {summary.system_status.upper()}")
        print(f"  • Health Score       : {summary.health_score:.2f} / 100.0")
        print(f"  • Prediction         : {summary.predicted_fault}")
        print(f"  • Severity Level     : {summary.severity_level}")
        print(f"  • Model Confidence   : {summary.confidence_score:.4f} ({summary.confidence_score * 100:.1f}%)")
        print(f"  • Affected Component : {summary.affected_component}")
        print(f"  • Root Cause (RCA)   : {summary.root_cause}")
        print(f"  • Recommended Action : {summary.recommended_action}")
        print(f"  • Alert Status       : {summary.alert_status}")
        print("=" * 80)
