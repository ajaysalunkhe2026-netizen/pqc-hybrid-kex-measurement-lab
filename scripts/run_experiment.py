#!/usr/bin/env python3
"""Configuration-driven TLS 1.3 X25519 / X25519MLKEM768 trial runner.

This version records connection-process elapsed time, negotiated-group evidence,
verification status, raw client/server logs, and per-trial JSONL records.
It does NOT claim to measure TLS-only handshake latency or parse TLS/PCAP bytes.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import socket
import subprocess
import signal
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CERT = ROOT / "lab" / "certificates" / "lab-server.crt"
KEY = ROOT / "lab" / "certificates" / "lab-server.key"


def read_config(path: Path) -> dict:
    """Read the project's simple experiment YAML without external dependencies."""
    values = {}
    in_experiment = False

    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue

        if raw_line.strip() == "experiment:":
            in_experiment = True
            continue

        if not in_experiment:
            continue

        match = re.match(r"^\s+([A-Za-z0-9_]+):\s*(.*?)\s*$", raw_line)
        if not match:
            continue

        key, value = match.groups()
        value = value.strip().strip('"').strip("'")

        if key in {"trials", "warmup_trials"}:
            values[key] = int(value)
        else:
            values[key] = value

    required = {"id", "protocol", "group", "trials", "warmup_trials"}
    missing = required - values.keys()
    if missing:
        raise ValueError(f"Missing config fields: {sorted(missing)}")

    return values


def wait_for_server(port: int, process: subprocess.Popen, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False

        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                return True
        except OSError:
            time.sleep(0.05)

    return False




def measure_pcap(pcap_path: Path, capture_log_path: Path, server_port: int) -> dict:
    """Extract frame and directional TCP payload metrics from a trial PCAP."""
    metrics = {
        "pcap_measurement_status": "ERROR",
        "pcap_frame_count": None,
        "client_to_server_payload_bytes": None,
        "server_to_client_payload_bytes": None,
        "total_tcp_payload_bytes": None,
        "client_to_server_payload_packets": None,
        "server_to_client_payload_packets": None,
        "tcpdump_packets_dropped": None,
        "pcap_measurement_error": None,
    }

    try:
        if not pcap_path.exists() or pcap_path.stat().st_size == 0:
            raise RuntimeError("PCAP missing or empty")

        frame_result = subprocess.run(
            ["tshark", "-r", str(pcap_path), "-T", "fields", "-e", "frame.number"],
            capture_output=True, text=True, timeout=30, check=True,
        )
        frame_numbers = [
            line.strip() for line in frame_result.stdout.splitlines() if line.strip()
        ]
        metrics["pcap_frame_count"] = len(frame_numbers)

        payload_result = subprocess.run(
            [
                "tshark", "-r", str(pcap_path),
                "-Y", f"tcp.port == {server_port} && tcp.len > 0",
                "-T", "fields",
                "-e", "tcp.srcport", "-e", "tcp.dstport", "-e", "tcp.len",
            ],
            capture_output=True, text=True, timeout=30, check=True,
        )

        c2s_bytes = 0
        s2c_bytes = 0
        c2s_packets = 0
        s2c_packets = 0

        for line in payload_result.stdout.splitlines():
            fields = line.split("\t")
            if len(fields) < 3:
                continue
            src, dst, length_text = fields[:3]
            try:
                length = int(length_text)
            except ValueError:
                continue

            if dst == str(server_port):
                c2s_bytes += length
                c2s_packets += 1
            elif src == str(server_port):
                s2c_bytes += length
                s2c_packets += 1

        metrics["client_to_server_payload_bytes"] = c2s_bytes
        metrics["server_to_client_payload_bytes"] = s2c_bytes
        metrics["total_tcp_payload_bytes"] = c2s_bytes + s2c_bytes
        metrics["client_to_server_payload_packets"] = c2s_packets
        metrics["server_to_client_payload_packets"] = s2c_packets

        if capture_log_path.exists():
            capture_log = capture_log_path.read_text(errors="replace")
            dropped_match = re.search(
                r"(\d+) packets dropped by kernel", capture_log
            )
            if dropped_match:
                metrics["tcpdump_packets_dropped"] = int(dropped_match.group(1))

        metrics["pcap_measurement_status"] = "PASS"

    except Exception as exc:
        metrics["pcap_measurement_error"] = f"{type(exc).__name__}: {exc}"

    return metrics


def run_trial(config: dict, trial_number: int, warmup: bool, output_dir: Path) -> dict:
    port = 20000 + trial_number
    trial_label = f"{'warmup' if warmup else 'trial'}-{trial_number:03d}"
    trial_dir = output_dir / "raw" / trial_label
    trial_dir.mkdir(parents=True, exist_ok=True)

    server_log_path = trial_dir / "server.log"
    client_log_path = trial_dir / "client.log"
    pcap_path = trial_dir / "capture.pcap"
    capture_log_path = trial_dir / "tcpdump.log"

    server_command = [
        "openssl", "s_server",
        "-accept", str(port),
        "-cert", str(CERT),
        "-key", str(KEY),
        "-tls1_3",
        "-groups", config["group"],
        "-quiet",
    ]

    record = {
        "experiment_id": config["id"],
        "trial_number": trial_number,
        "warmup": warmup,
        "configured_group": config["group"],
        "protocol": config["protocol"],
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "success": False,
        "elapsed_seconds": None,
        "negotiated_group": None,
        "verification_ok": False,
        "error": None,
        "pcap_measurement_status": "NOT_RUN",
        "pcap_frame_count": None,
        "client_to_server_payload_bytes": None,
        "server_to_client_payload_bytes": None,
        "total_tcp_payload_bytes": None,
        "client_to_server_payload_packets": None,
        "server_to_client_payload_packets": None,
        "tcpdump_packets_dropped": None,
        "pcap_measurement_error": None,
    }

    server = None
    capture = None
    try:
        with server_log_path.open("w", encoding="utf-8") as server_file:
            server = subprocess.Popen(
                server_command,
                stdout=server_file,
                stderr=subprocess.STDOUT,
            )

            if not wait_for_server(port, server):
                raise RuntimeError("TLS server failed to start or become ready")

            # Start packet capture after readiness probing, before the measured client.
            with capture_log_path.open("w", encoding="utf-8") as capture_log:
                capture = subprocess.Popen(
                    [
                        "tcpdump",
                        "-i", "lo",
                        
                        "-w", str(pcap_path),
                        "tcp", "port", str(port),
                    ],
                    stdout=capture_log,
                    stderr=subprocess.STDOUT,
                )

            time.sleep(1.0)
            if capture.poll() is not None:
                raise RuntimeError("tcpdump exited before the measured trial")

            client_command = [
                "openssl", "s_client",
                "-connect", f"127.0.0.1:{port}",
                "-servername", "localhost",
                "-tls1_3",
                "-groups", config["group"],
                "-CAfile", str(CERT),
                "-verify_return_error",
            ]

            started = time.perf_counter()
            client_result = subprocess.run(
                client_command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=15,
                check=False,
            )
            elapsed = time.perf_counter() - started

        client_log_path.write_text(client_result.stdout, encoding="utf-8")

        output = client_result.stdout

        negotiated_match = re.search(
            r"Negotiated TLS1\.3 group:\s*([A-Za-z0-9_-]+)", output
        )
        peer_match = re.search(
            r"Peer Temp Key:\s*([^,\n]+)", output
        )

        negotiated_group = (
            negotiated_match.group(1)
            if negotiated_match
            else peer_match.group(1).strip() if peer_match else None
        )

        record["elapsed_seconds"] = elapsed
        record["negotiated_group"] = negotiated_group
        record["verification_ok"] = (
            "Verification: OK" in output
            or "Verify return code: 0 (ok)" in output
        )
        record["success"] = (
            client_result.returncode == 0
            and (
                "CONNECTION ESTABLISHED" in output
                or "CONNECTED(" in output
            )
            and record["verification_ok"]
            and record["negotiated_group"] == config["group"]
        )

        if not record["success"]:
            record["error"] = (
                f"Client exit={client_result.returncode}; "
                "connection/verification/group validation failed"
            )

    except Exception as exc:
        record["error"] = f"{type(exc).__name__}: {exc}"
        if not client_log_path.exists():
            client_log_path.write_text(record["error"], encoding="utf-8")

    finally:
        if capture is not None:
            # Allow count-based tcpdump to finish naturally first.
            try:
                capture.wait(timeout=3)
            except subprocess.TimeoutExpired:
                capture.send_signal(signal.SIGINT)
                try:
                    capture.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    capture.kill()
                    capture.wait()

        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=3)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()

    # Analyze the completed capture separately from TLS trial success.
    pcap_metrics = measure_pcap(pcap_path, capture_log_path, port)
    record.update(pcap_metrics)

    record["finished_utc"] = datetime.now(timezone.utc).isoformat()
    return record


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run TLS 1.3 classical or hybrid KEX trials"
    )
    parser.add_argument("--config", required=True, help="Experiment YAML configuration")
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = ROOT / config_path

    config = read_config(config_path)

    if config["protocol"] != "TLSv1.3":
        raise SystemExit("This runner currently supports TLSv1.3 only.")

    if not CERT.is_file() or not KEY.is_file():
        raise SystemExit("Lab certificate/key missing.")

    output_dir = ROOT / "results" / config["id"] / datetime.now().strftime("%Y%m%d-%H%M%S")
    output_dir.mkdir(parents=True, exist_ok=True)

    all_records = []
    total = config["warmup_trials"] + config["trials"]

    print(f"Experiment: {config['id']}")
    print(f"Protocol: {config['protocol']}")
    print(f"Group: {config['group']}")
    print(f"Warm-ups: {config['warmup_trials']}")
    print(f"Measured trials: {config['trials']}")
    print(f"Output: {output_dir}")
    print()

    for index in range(1, total + 1):
        warmup = index <= config["warmup_trials"]
        record = run_trial(config, index, warmup, output_dir)
        all_records.append(record)

        label = "WARM-UP" if warmup else "MEASURED"
        status = "PASS" if record["success"] else "FAIL"
        elapsed = record["elapsed_seconds"]
        elapsed_text = f"{elapsed:.4f}s" if elapsed is not None else "N/A"

        print(
            f"[{index}/{total}] {label} {status} "
            f"group={record['negotiated_group']} elapsed={elapsed_text}"
        )

    jsonl_path = output_dir / "trials.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as f:
        for record in all_records:
            f.write(json.dumps(record, sort_keys=True) + "\n")

    csv_path = output_dir / "trials.csv"
    fields = list(all_records[0].keys()) if all_records else []
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(all_records)

    measured = [r for r in all_records if not r["warmup"]]
    successful = [r for r in measured if r["success"]]
    durations = [r["elapsed_seconds"] for r in successful if r["elapsed_seconds"] is not None]

    pcap_pass = [r for r in measured if r.get("pcap_measurement_status") == "PASS"]
    pcap_error = [r for r in measured if r.get("pcap_measurement_status") != "PASS"]

    def numeric_stats(records, field):
        values = [
            r[field] for r in records
            if r.get(field) is not None
        ]
        return {
            "count": len(values),
            "mean": sum(values) / len(values) if values else None,
            "min": min(values) if values else None,
            "max": max(values) if values else None,
            "total": sum(values) if values else None,
        }

    summary = {
        "experiment_id": config["id"],
        "protocol": config["protocol"],
        "configured_group": config["group"],
        "warmup_trials": config["warmup_trials"],
        "requested_trials": config["trials"],
        "measured_trials": len(measured),
        "successful_trials": len(successful),
        "failed_trials": len(measured) - len(successful),
        "success_rate": len(successful) / len(measured) if measured else 0,
        "pcap_measurement_pass_trials": len(pcap_pass),
        "pcap_measurement_error_trials": len(pcap_error),
        "pcap_metrics": {
            "frame_count": numeric_stats(pcap_pass, "pcap_frame_count"),
            "client_to_server_payload_bytes": numeric_stats(pcap_pass, "client_to_server_payload_bytes"),
            "server_to_client_payload_bytes": numeric_stats(pcap_pass, "server_to_client_payload_bytes"),
            "total_tcp_payload_bytes": numeric_stats(pcap_pass, "total_tcp_payload_bytes"),
            "client_to_server_payload_packets": numeric_stats(pcap_pass, "client_to_server_payload_packets"),
            "server_to_client_payload_packets": numeric_stats(pcap_pass, "server_to_client_payload_packets"),
            "tcpdump_packets_dropped": numeric_stats(pcap_pass, "tcpdump_packets_dropped"),
        },
        "elapsed_metric": "s_client process elapsed time; not TLS-only handshake latency",
        "mean_elapsed_seconds": sum(durations) / len(durations) if durations else None,
        "min_elapsed_seconds": min(durations) if durations else None,
        "max_elapsed_seconds": max(durations) if durations else None,
        "measurement_limitations": [
            "TCP payload byte counts cover the captured connection, not isolated TLS handshake bytes.",
            "Elapsed time measures s_client process duration, not TLS-only handshake latency.",
            "PCAP aggregate statistics include only trials with successful PCAP measurement.",
            "Warm-up trials are excluded from aggregate statistics.",
        ],
        "created_utc": datetime.now(timezone.utc).isoformat(),
    }

    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    print("\n=== SUMMARY ===")
    print(json.dumps(summary, indent=2))
    print("\nSTATUS: trials executed; see raw logs and result files.")
    print("IMPORTANT: elapsed time includes s_client process overhead and is not TLS-only latency.")


if __name__ == "__main__":
    main()


