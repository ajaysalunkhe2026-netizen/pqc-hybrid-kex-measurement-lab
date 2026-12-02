# Reproducibility

## Validated environment for the committed run

- Docker container: Ubuntu 24.04
- OpenSSL: 3.5.9, built from the pinned source archive with SHA-256 verification and upstream test suite in the Docker build
- Protocol: TLS 1.3
- Client/server: OpenSSL `s_client` / `s_server`
- Capture and analysis: tcpdump and tshark
- Network: localhost loopback
- Trial design: 3 warm-ups and 30 measured trials for each configured group

Host details for the recorded run included Windows with Docker Desktop and WSL2. Container and tool versions should be rechecked on a new host; do not assume identical timing across hosts.

## Prerequisites

- Docker Desktop with Docker Compose
- A local matching test certificate and private key at:
  - `lab/certificates/lab-server.crt`
  - `lab/certificates/lab-server.key`

The public test certificate is tracked. The matching private key is intentionally not tracked. Generate or provision a matching local test key/certificate pair before running the live experiment. Never commit private keys.

## Build

From the repository root:

```bash
docker compose build
```

## Run experiments

```bash
docker compose run --rm lab python3 scripts/run_experiment.py --config configs/baseline-x25519.yaml
docker compose run --rm lab python3 scripts/run_experiment.py --config configs/hybrid-x25519mlkem768.yaml
```

Each command prints the timestamped output directory. Preserve that path for analysis.

## Analyze

Use the actual timestamped trial CSV paths printed by the runner:

```bash
python3 scripts/analyze_results.py \
  --baseline results/baseline-x25519/<run-id>/trials.csv \
  --hybrid results/hybrid-x25519mlkem768/<run-id>/trials.csv
```

The analyzer writes `analysis.json` and `comparison.csv` under `results/analysis` by default.

## Evidence retention

- Commit summaries, trial CSV/JSONL, analysis outputs, and the human-readable report when appropriate.
- Keep raw PCAPs, verbose logs, and private keys out of Git unless a deliberate, reviewed evidence-publication policy says otherwise.
- Record host OS, CPU architecture/resources, Docker version, image build, OpenSSL version, config files, and tool versions for each new published run.

## CI scope

GitHub Actions runs offline unit tests and Python syntax compilation. It does not run the privileged tcpdump/loopback experiment or validate the host's Docker environment. A green CI result therefore validates the offline code checks only, not a fresh end-to-end TLS measurement.
