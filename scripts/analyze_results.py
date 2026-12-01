#!/usr/bin/env python3
"""Analyze measured TLS/PQ hybrid experiment CSVs. No synthetic data."""
import argparse
import csv
import json
import math
import statistics
from pathlib import Path
from typing import Any, Dict, List, Optional

NUMERIC_METRICS = [
    "elapsed_seconds",
    "pcap_frame_count",
    "client_to_server_payload_bytes",
    "server_to_client_payload_bytes",
    "total_tcp_payload_bytes",
    "client_to_server_payload_packets",
    "server_to_client_payload_packets",
    "tcpdump_packets_dropped",
]

BYTE_METRICS = [
    "client_to_server_payload_bytes",
    "server_to_client_payload_bytes",
    "total_tcp_payload_bytes",
]

TIMING_LIMITATION = (
    "elapsed_seconds measures s_client process elapsed time, not TLS-only "
    "handshake latency."
)
BYTE_LIMITATION = (
    "TCP payload byte metrics represent the captured TCP connection, "
    "not isolated TLS handshake bytes."
)


def parse_bool(value: Any) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes"}


def parse_number(value: Any) -> Optional[float]:
    if value is None or str(value).strip() == "":
        return None
    try:
        number = float(value)
        if math.isfinite(number):
            return number
    except (TypeError, ValueError):
        pass
    return None


def load_csv(path: Path) -> List[Dict[str, Any]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def numeric_stats(values: List[float]) -> Dict[str, Any]:
    if not values:
        return {
            "count": 0, "mean": None, "median": None, "stddev": None,
            "min": None, "max": None, "p50": None, "p90": None, "p95": None,
            "total": None,
        }

    ordered = sorted(values)

    def percentile(p: float) -> float:
        # Linear interpolation, matching common inclusive percentile behavior.
        if len(ordered) == 1:
            return ordered[0]
        position = (len(ordered) - 1) * p
        lower = int(position)
        upper = min(lower + 1, len(ordered) - 1)
        fraction = position - lower
        return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction

    return {
        "count": len(values),
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "stddev": statistics.stdev(values) if len(values) > 1 else 0.0,
        "min": min(values),
        "max": max(values),
        "p50": percentile(0.50),
        "p90": percentile(0.90),
        "p95": percentile(0.95),
        "total": sum(values),
    }


def analyze_config(path: Path) -> Dict[str, Any]:
    rows = load_csv(path)
    if not rows:
        raise ValueError(f"No rows found in CSV: {path}")

    measured = [row for row in rows if not parse_bool(row.get("warmup", ""))]
    warmups = [row for row in rows if parse_bool(row.get("warmup", ""))]

    tls_successes = [row for row in measured if parse_bool(row.get("success", ""))]
    tls_failures = [row for row in measured if not parse_bool(row.get("success", ""))]
    pcap_pass = [row for row in measured if row.get("pcap_measurement_status", "").strip().upper() == "PASS"]
    pcap_errors = [row for row in measured if row.get("pcap_measurement_status", "").strip().upper() != "PASS"]

    metric_rows: Dict[str, List[float]] = {metric: [] for metric in NUMERIC_METRICS}
    missing_counts: Dict[str, int] = {metric: 0 for metric in NUMERIC_METRICS}

    # Timing is analyzed only for successful TLS trials.
    # PCAP-derived metrics are analyzed only when PCAP measurement passed.
    for row in tls_successes:
        value = parse_number(row.get("elapsed_seconds"))
        if value is None:
            missing_counts["elapsed_seconds"] += 1
        else:
            metric_rows["elapsed_seconds"].append(value)

    for row in pcap_pass:
        for metric in NUMERIC_METRICS:
            if metric == "elapsed_seconds":
                continue
            value = parse_number(row.get(metric))
            if value is None:
                missing_counts[metric] += 1
            else:
                metric_rows[metric].append(value)

    stats = {metric: numeric_stats(values) for metric, values in metric_rows.items()}

    groups = sorted({
        row.get("configured_group", "")
        for row in measured
        if row.get("configured_group", "")
    })
    experiments = sorted({
        row.get("experiment_id", "")
        for row in measured
        if row.get("experiment_id", "")
    })

    return {
        "input_file": str(path),
        "experiment_ids": experiments,
        "configured_groups": groups,
        "trial_counts": {
            "total_rows": len(rows),
            "warmup_excluded": len(warmups),
            "measured_trials": len(measured),
            "tls_success": len(tls_successes),
            "tls_failure": len(tls_failures),
            "pcap_pass": len(pcap_pass),
            "pcap_error_or_nonpass": len(pcap_errors),
        },
        "failure_details": {
            "tls_failures": [
                {
                    "trial_number": row.get("trial_number"),
                    "error": row.get("error"),
                } for row in tls_failures
            ],
            "pcap_errors": [
                {
                    "trial_number": row.get("trial_number"),
                    "error": row.get("pcap_measurement_error"),
                    "status": row.get("pcap_measurement_status"),
                } for row in pcap_errors
            ],
        },
        "metrics": stats,
        "missing_or_invalid_values": missing_counts,
        "limitations": [TIMING_LIMITATION, BYTE_LIMITATION],
    }


def compare_metric(baseline: Dict[str, Any], hybrid: Dict[str, Any], metric: str) -> Dict[str, Any]:
    base_mean = baseline["metrics"][metric]["mean"]
    hybrid_mean = hybrid["metrics"][metric]["mean"]

    if base_mean is None or hybrid_mean is None:
        return {
            "metric": metric,
            "baseline_mean": base_mean,
            "hybrid_mean": hybrid_mean,
            "absolute_difference": None,
            "percentage_change": None,
            "ratio": None,
            "status": "INSUFFICIENT_DATA",
        }

    difference = hybrid_mean - base_mean
    percentage = (difference / base_mean * 100.0) if base_mean != 0 else None
    ratio = (hybrid_mean / base_mean) if base_mean != 0 else None

    return {
        "metric": metric,
        "baseline_mean": base_mean,
        "hybrid_mean": hybrid_mean,
        "absolute_difference": difference,
        "percentage_change": percentage,
        "ratio": ratio,
        "status": "OK",
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze classical vs hybrid TLS experiment CSV results."
    )
    parser.add_argument("--baseline", required=True, type=Path, help="Baseline trials.csv")
    parser.add_argument("--hybrid", required=True, type=Path, help="Hybrid trials.csv")
    parser.add_argument("--output-dir", default=Path("results/analysis"), type=Path)
    args = parser.parse_args()

    if not args.baseline.exists():
        raise SystemExit(f"Baseline CSV not found: {args.baseline}")
    if not args.hybrid.exists():
        raise SystemExit(f"Hybrid CSV not found: {args.hybrid}")

    baseline = analyze_config(args.baseline)
    hybrid = analyze_config(args.hybrid)

    comparison = [
        compare_metric(baseline, hybrid, metric)
        for metric in NUMERIC_METRICS
    ]

    report = {
        "analysis_version": "1.0",
        "analysis_method": {
            "warmups": "Excluded using warmup=True",
            "timing_population": "Successful TLS trials with valid elapsed_seconds",
            "pcap_population": "Trials with pcap_measurement_status=PASS",
            "stddev": "Sample standard deviation (n-1); 0 for a single observation",
            "percentiles": "Linear interpolation over sorted observations",
            "missing_values": "Missing/invalid values excluded and counted; never converted to zero",
        },
        "baseline": baseline,
        "hybrid": hybrid,
        "comparison": comparison,
        "interpretation_guardrails": [
            TIMING_LIMITATION,
            BYTE_LIMITATION,
            "Do not infer hybrid performance superiority from process elapsed time.",
            "These results describe this controlled local test environment and configuration.",
        ],
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.output_dir / "analysis.json"
    csv_path = args.output_dir / "comparison.csv"

    with json_path.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, allow_nan=False)

    columns = [
        "metric", "baseline_mean", "hybrid_mean", "absolute_difference",
        "percentage_change", "ratio", "status",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(comparison)

    print("Analysis complete.")
    print(f"Baseline: {baseline['trial_counts']['tls_success']}/{baseline['trial_counts']['measured_trials']} TLS trials passed")
    print(f"Hybrid:   {hybrid['trial_counts']['tls_success']}/{hybrid['trial_counts']['measured_trials']} TLS trials passed")
    print(f"JSON: {json_path}")
    print(f"CSV:  {csv_path}")


if __name__ == "__main__":
    main()
