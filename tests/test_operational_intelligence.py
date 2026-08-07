"""
Unit tests for AEGIS Operational Intelligence Engine
=====================================================
Validates:
- Structured OperationalSummary output schema
- Deterministic RootCauseAnalyzer rules (CPU, Memory, Temp, Voltage, Cascading, Nominal)
- OperationalRecommender actions
- OperationalIntelligenceEngine integration
- System Status classification (Normal / Warning / Critical)
"""

import pytest
from pipeline.operational_intelligence import (
    OperationalIntelligenceEngine,
    OperationalRecommender,
    OperationalSummary,
    RootCauseAnalyzer,
)


def test_operational_summary_schema():
    summary = OperationalSummary(
        timestamp="2026-08-07T08:00:00Z",
        mission="SMAP",
        telemetry_id="TEL-SMAP-001",
        system_status="Normal",
        health_score=95.0,
        predicted_fault="Nominal Operations (No fault detected)",
        severity_level="LOW",
        confidence_score=0.98,
        affected_component="All Systems Nominal",
        root_cause="Nominal operations",
        recommended_action="Monitor the subsystem",
        alert_status="NO_ALERT",
    )
    s_dict = summary.to_dict()
    assert s_dict["mission"] == "SMAP"
    assert s_dict["system_status"] == "Normal"
    assert s_dict["health_score"] == 95.0
    assert s_dict["alert_status"] == "NO_ALERT"


def test_root_cause_analyzer_cpu_overload():
    analyzer = RootCauseAnalyzer()
    metrics = {"cpu_percent": 92.5, "memory_percent": 30.0, "temperature": 45.0, "voltage": 12.0}
    cause, comp = analyzer.analyze(prediction=1, health_score=65.0, severity="high", metrics=metrics)
    assert "CPU overload" in cause
    assert comp == "CPU Subsystem"


def test_root_cause_analyzer_memory_pressure():
    analyzer = RootCauseAnalyzer()
    metrics = {"cpu_percent": 20.0, "memory_percent": 90.0, "temperature": 50.0, "voltage": 12.0}
    cause, comp = analyzer.analyze(prediction=1, health_score=60.0, severity="high", metrics=metrics)
    assert "Memory pressure" in cause
    assert comp == "Memory Subsystem"


def test_root_cause_analyzer_thermal_issue():
    analyzer = RootCauseAnalyzer()
    metrics = {"cpu_percent": 25.0, "memory_percent": 40.0, "temperature": 85.0, "voltage": 12.0}
    cause, comp = analyzer.analyze(prediction=1, health_score=55.0, severity="high", metrics=metrics)
    assert "Thermal issue" in cause
    assert comp == "Thermal Control Subsystem"


def test_root_cause_analyzer_power_instability():
    analyzer = RootCauseAnalyzer()
    metrics = {"cpu_percent": 15.0, "memory_percent": 35.0, "temperature": 40.0, "voltage": 10.2}
    cause, comp = analyzer.analyze(prediction=1, health_score=58.0, severity="high", metrics=metrics)
    assert "Power instability" in cause
    assert comp == "Power Subsystem"


def test_root_cause_analyzer_cascading_fault():
    analyzer = RootCauseAnalyzer()
    metrics = {"cpu_percent": 88.0, "memory_percent": 92.0, "temperature": 82.0, "voltage": 12.0}
    cause, comp = analyzer.analyze(prediction=1, health_score=40.0, severity="critical", metrics=metrics)
    assert "cascading fault" in cause.lower()
    assert comp == "Multi-Subsystem Core"


def test_operational_recommender():
    recommender = OperationalRecommender()
    action_critical = recommender.recommend("Critical", "CRITICAL", "Cascading fault", "Core")
    assert "Escalate for manual inspection" in action_critical

    action_cpu = recommender.recommend("Warning", "HIGH", "CPU overload", "CPU Subsystem")
    assert "Restart the affected service" in action_cpu

    action_sensor = recommender.recommend("Warning", "MEDIUM", "Telemetry channel signal deviation", "Telemetry Sensor Array")
    assert "Check sensor calibration" in action_sensor

    action_nominal = recommender.recommend("Normal", "LOW", "Nominal operations", "All Systems Nominal")
    assert "Monitor the subsystem" in action_nominal


def test_operational_intelligence_engine_full():
    engine = OperationalIntelligenceEngine()
    metrics = {
        "telemetry_id": "TEL-SMAP-00042",
        "mission": "SMAP",
        "record_index": 42,
        "cpu_percent": 88.0,
        "memory_percent": 95.0,
        "anomaly_score": 0.91,
    }
    alert = {"severity": "critical", "metric_name": "cpu_percent", "hostname": "smap-node-1"}
    
    summary = engine.analyze(
        prediction=1,
        confidence=0.96,
        health_score=35.0,
        severity="critical",
        generated_alert=alert,
        telemetry_metrics=metrics,
    )

    assert summary.system_status == "Critical"
    assert summary.telemetry_id == "TEL-SMAP-00042"
    assert summary.mission == "SMAP"
    assert "cascading fault" in summary.root_cause.lower()
    assert "Escalate for manual inspection" in summary.recommended_action
    assert summary.alert_status == "TRIGGERED (CRITICAL - cpu_percent)"
