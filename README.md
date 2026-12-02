# PQC TLS Hybrid Key Exchange Measurement Lab

[![CI](https://github.com/ajaysalunkhe2026-netizen/pqc-hybrid-kex-measurement-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/ajaysalunkhe2026-netizen/pqc-hybrid-kex-measurement-lab/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Protocol](https://img.shields.io/badge/protocol-TLS%201.3-informational)](#scope)

A reproducible, controlled local lab for comparing classical **X25519** and hybrid **X25519MLKEM768** key exchange in TLS 1.3.

> **Lab view. The label is not the measurement.** This repository reports only what the captured evidence supports.

## Research question

Under a controlled localhost setup, how do the two configured TLS 1.3 key-exchange groups compare in connection success, captured TCP payload, packet counts, and client-process elapsed time?

## Experiment snapshot

<sub>Completed 1 December 2026 · 30 measured trials per configuration · 3 warm-ups per configuration</sub>

| Measurement | X25519 | X25519MLKEM768 |
|---|---:|---:|
| Successful TLS trials | 30/30 | 30/30 |
| Successful PCAP measurements | 30/30 | 30/30 |
| Mean client → server TCP payload | 346 B | 1,522 B |
| Mean server → client TCP payload | 1,899 B | 2,987 B |
| **Mean total captured TCP payload** | **2,245 B** | **4,509 B** |
| Mean PCAP frames | 16.00 | 15.97 |
| Mean s_client process elapsed time | 59.56 ms | 59.20 ms |

The hybrid configuration produced **2,264 bytes (+100.85%, 2.008×)** more mean captured TCP payload per connection in this experiment.

**Interpretation boundary:** these byte counts cover the captured TCP connection, not isolated TLS handshake messages. The elapsed-time metric is the complete `openssl s_client` process duration, not TLS-only handshake latency. The small observed timing difference is not evidence that either group is faster.

## Scope and environment

- TLS 1.3, local client and server over loopback
- Docker container based on Ubuntu 24.04
- OpenSSL 3.5.9, built from source with a pinned SHA-256 check
- `openssl s_server` and `openssl s_client`
- `tcpdump` for capture and `tshark` for packet analysis
- Local self-signed test certificate; not a publicly trusted production certificate

This is a controlled engineering measurement, not an internet-wide scan or production benchmark.

## Repository map

- `configs/` — baseline, hybrid, and smoke-test configurations
- `scripts/run_experiment.py` — trial runner and evidence collection
- `scripts/analyze_results.py` — CSV analysis and comparison
- `docs/methodology.md` — execution methodology
- `docs/measurement-model.md` — metric definitions and measurement layers
- `docs/limitations.md` — interpretation constraints
- `docs/reproducibility.md` — environment and reproduction steps
- `results/` — committed summaries, trial records, analysis, and report
- `tests/` — offline unit tests

Raw PCAPs, verbose logs, and the private lab key are intentionally excluded from Git.

## Reproduce

Requirements: Docker Desktop with Compose, and a terminal in the repository root.

Build the pinned lab image:

```bash
docker compose build
```

Run the baseline and hybrid experiments separately:

```bash
docker compose run --rm lab python3 scripts/run_experiment.py --config configs/baseline-x25519.yaml
docker compose run --rm lab python3 scripts/run_experiment.py --config configs/hybrid-x25519mlkem768.yaml
```

The runner requires the local certificate and private key at:
`lab/certificates/lab-server.crt` and `lab/certificates/lab-server.key`.
The public test certificate is tracked; generate or provision a matching local test key on your machine. Never commit private keys.

Analyze the resulting `trials.csv` files (replace the paths with the timestamped directories printed by each run):

```bash
python3 scripts/analyze_results.py \
  --baseline results/baseline-x25519/<run-id>/trials.csv \
  --hybrid results/hybrid-x25519mlkem768/<run-id>/trials.csv
```

See [reproducibility](docs/reproducibility.md) for details and [the experiment report](results/reports/experiment-report.md) for the published run.

## Evidence classification

- **Measured** — directly captured or calculated from recorded trial data.
- **Specification-derived** — derived from a protocol specification, not directly measured.
- **Hypothesis** — not yet experimentally verified.
- **Example** — illustrative only; not experimental evidence.

## Continuous integration

GitHub Actions runs offline unit tests and Python syntax compilation on pushes and pull requests. The CI job does not run the privileged packet-capture experiment; live lab execution remains a separate reproducibility activity.

## License and citation

Released under the MIT License. See [LICENSE](LICENSE) and [CITATION.cff](CITATION.cff).
