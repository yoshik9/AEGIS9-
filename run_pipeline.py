#!/usr/bin/env python3
"""
AEGIS Telemetry Processing Pipeline — Demo Runner
===================================================
Executes the complete end-to-end telemetry pipeline from NASA dataset ingestion
to final prediction, health score, alert generation, and prediction history storage.

Prints a clean execution summary in the terminal.

Usage:
    python run_pipeline.py [--mission SMAP|MSL] [--records N] [--interval-ms MS] [--output-json PATH]
"""

import argparse
import json
import sys
import time
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
backend_dir = BASE_DIR / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from pipeline.history import PredictionHistoryStore
from pipeline.logger_config import get_pipeline_logger
from pipeline.nasa_adapter import NASATelemetryAdapter
from pipeline.nasa_collector import NASATelemetryCollector
from pipeline.orchestrator import PipelineOrchestrator


def print_banner():
    """Prints a styled terminal banner for AEGIS."""
    print("=" * 80)
    print("      AEGIS — AUTOMATED SPACECRAFT TELEMETRY INTELLIGENCE PIPELINE")
    print("=" * 80)
    print("  Ingestion -> Validation -> Scaling -> Feature Eng. -> Random Forest ML")
    print("  -> Decision Engine -> Health Score -> Alert Service -> Operational Intelligence -> History Store")
    print("-" * 80)


def print_summary(summary: dict, records_sample: list, json_output_path: Path):
    """Prints a clean, formatted terminal summary report."""
    print("\n" + "=" * 80)
    print("                   PIPELINE EXECUTION SUMMARY REPORT")
    print("=" * 80)

    print(f"  • Total Telemetry Records Processed : {summary.get('total_records', 0)}")
    print(f"  • Anomalies Flagged by Model        : {summary.get('anomalies_detected', 0)} ({summary.get('anomaly_rate_pct', 0.0)}%)")
    print(f"  • Ground Truth Model Accuracy        : {summary.get('accuracy_pct', 0.0)}%")
    print(f"  • Automated Alerts Generated        : {summary.get('alerts_generated', 0)}")
    print(f"  • Average Spacecraft Health Score   : {summary.get('avg_health_score', 0.0)} / 100.0")
    print(f"  • Average Model Prediction Conf.    : {summary.get('avg_confidence', 0.0):.4f}")
    print(f"  • Average Model Inference Speed     : {summary.get('avg_inference_time_ms', 0.0):.3f} ms / record")
    print(f"  • Total Pipeline Execution Time     : {summary.get('pipeline_runtime_sec', 0.0):.3f} s ({summary.get('throughput_rps', 0.0)} rec/s)")

    print("\n" + "-" * 40 + " Severity Distribution " + "-" * 17)
    severity_counts = summary.get("severity_counts", {})
    for sev in ["critical", "high", "medium", "low"]:
        cnt = severity_counts.get(sev, 0)
        print(f"    - {sev.upper():<10}: {cnt:3d} records")

    if records_sample:
        print("\n" + "-" * 30 + " Sample Operational Intelligence Summaries " + "-" * 8)
        print(f"{'INDEX':<6} | {'STATUS':<8} | {'PRED':<6} | {'HEALTH':<7} | {'ROOT CAUSE (RCA)':<32} | {'RECOMMENDED ACTION'}")
        print("-" * 105)
        for rec in records_sample[:5]:
            op_sum = rec.get("operational_summary") or {}
            pred_str = "ANOM" if rec["prediction"] == 1 else "NORM"
            status = op_sum.get("system_status", "Normal").upper()
            rca = op_sum.get("root_cause", "Nominal operations")
            if len(rca) > 30:
                rca = rca[:27] + "..."
            rec_action = op_sum.get("recommended_action", "Monitor subsystem")
            if len(rec_action) > 35:
                rec_action = rec_action[:32] + "..."

            print(
                f"#{rec['record_index']:<5} | {status:<8} | {pred_str:<6} | "
                f"{rec['health_score']:<7.1f} | {rca:<32} | {rec_action}"
            )

        print("\n" + "-" * 40 + " Sample Operational Recommendations " + "-" * 4)
        sample_rec = next((r for r in records_sample if r.get("operational_summary")), None)
        if sample_rec and sample_rec.get("operational_summary"):
            op = sample_rec["operational_summary"]
            print(f"  [STATUS: {op.get('system_status')}] Component: {op.get('affected_component')}")
            print(f"  • Root Cause   : {op.get('root_cause')}")
            print(f"  • Action Plan  : {op.get('recommended_action')}")
            print(f"  • Alert Status : {op.get('alert_status')}")
        else:
            print("  [INFO] MONITOR_TRENDS: Telemetry metrics remain within normal nominal parameters.")

    print("\n" + "=" * 80)
    print(f"  ✓ Full prediction history persisted to: {json_output_path}")
    print(f"  ✓ Structured pipeline log written to : reports/pipeline_run.log")
    print("=" * 80 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="AEGIS Telemetry Processing Pipeline — End-to-End Demo Runner"
    )
    parser.add_argument(
        "--mission",
        choices=["SMAP", "MSL"],
        default="SMAP",
        help="NASA spacecraft telemetry dataset to process (default: SMAP)",
    )
    parser.add_argument(
        "--records",
        type=int,
        default=50,
        help="Number of telemetry records to process (default: 50)",
    )
    parser.add_argument(
        "--interval-ms",
        type=float,
        default=0.0,
        help="Streaming interval delay in milliseconds between records (default: 0.0)",
    )
    parser.add_argument(
        "--output-json",
        type=str,
        default="reports/prediction_history.json",
        help="Destination JSON file for prediction history output",
    )
    args = parser.parse_args()

    print_banner()

    output_path = BASE_DIR / args.output_json

    # Initialize Logger, Storage, Collector, Adapter & Orchestrator
    logger = get_pipeline_logger()
    history_store = PredictionHistoryStore(persistence_file=output_path)
    collector = NASATelemetryCollector(mission=args.mission, interval_ms=args.interval_ms)
    adapter = NASATelemetryAdapter()

    orchestrator = PipelineOrchestrator(
        collector=collector,
        adapter=adapter,
        history_store=history_store,
        logger=logger,
    )

    print(f"[+] Initialized Pipeline Orchestrator for mission '{args.mission.upper()}'")
    print(f"[+] Streaming {args.records} telemetry records (interval: {args.interval_ms} ms)...")

    # Run complete end-to-end pipeline
    summary = orchestrator.run(
        max_records=args.records,
        mission=args.mission,
        interval_ms=args.interval_ms,
    )

    # Persist JSON prediction history
    saved_path = history_store.save_json(output_path)

    # Get sample records for display
    records_sample = [r.to_dict() for r in history_store.get_all()]

    # Print clean summary report
    print_summary(summary, records_sample, saved_path)


if __name__ == "__main__":
    main()
