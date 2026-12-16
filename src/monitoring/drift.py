import os

import pandas as pd
from evidently import Report
from evidently.presets import DataDriftPreset
from prometheus_client import CollectorRegistry, Gauge, push_to_gateway

PUSHGATEWAY_URL = os.environ.get("PUSHGATEWAY_URL", "http://pushgateway:9091")


def run_drift_report(
    reference_path: str = "data/processed/train.csv",
    current_path: str = "data/processed/test.csv",
    output_html: str = "monitoring/reports/drift_report.html",
) -> None:
    reference_data = pd.read_csv(reference_path)
    current_data = pd.read_csv(current_path)

    report = Report([DataDriftPreset()])
    snapshot = report.run(reference_data=reference_data, current_data=current_data)

    os.makedirs(os.path.dirname(output_html), exist_ok=True)
    snapshot.save_html(output_html)
    print(f"Drift report saved to {output_html}")

    # Экспорт метрик дрифта в Pushgateway (для Grafana)
    metrics = snapshot.dict()
    share = None
    for item in metrics.get("metrics", []):
        name = item.get("metric_name", "")
        if "DriftedColumnsCount" in name:
            value = item.get("value") or {}
            share = value.get("share")
            break

    registry = CollectorRegistry()
    if share is not None:
        g = Gauge(
            "data_drift_share",
            "Share of drifted columns",
            registry=registry,
        )
        g.set(float(share))
        push_to_gateway(PUSHGATEWAY_URL, job="drift", registry=registry)
        print(f"Pushed data_drift_share={share:.4f} to {PUSHGATEWAY_URL}")
    else:
        print("DriftedColumnsCount not found in snapshot; skip push")


if __name__ == "__main__":
    run_drift_report()
