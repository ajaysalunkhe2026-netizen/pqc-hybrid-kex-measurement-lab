# Methodology

## Research question

Compare TLS 1.3 connections configured with classical X25519 and hybrid X25519MLKEM768 in a controlled local environment. The experiment evaluates connection success, negotiated group, captured connection-level TCP payload, packet counts, packet-capture status, and client-process elapsed time.

## Environment

- Docker container based on Ubuntu 24.04
- OpenSSL 3.5.9 built from source; source archive SHA-256 is verified in the Dockerfile
- Local OpenSSL `s_server` and `s_client`
- TLS protocol fixed to TLS 1.3
- Explicit group configured independently for each run
- Loopback interface capture with tcpdump; tshark parses the completed PCAP
- Local self-signed test certificate

## Configurations and trial design

| Parameter | Classical | Hybrid |
|---|---|---|
| Experiment ID | `baseline-x25519` | `hybrid-x25519mlkem768` |
| Configured group | X25519 | X25519MLKEM768 |
| Warm-up trials | 3 | 3 |
| Measured trials | 30 | 30 |

Warm-up trials are retained in trial records but excluded from aggregate analysis.

## Per-trial procedure

1. Start a local OpenSSL TLS server on a trial-specific port, restricted to the configured group and TLS 1.3.
2. Probe server readiness.
3. Start tcpdump on loopback for TCP traffic on that port.
4. Start the OpenSSL TLS 1.3 client with the same configured group and certificate verification enabled.
5. Record client output, return status, elapsed process time, and negotiated-group evidence.
6. Stop capture and server processes.
7. Analyze the PCAP with tshark for frame count, directional TCP payload bytes, and directional payload-packet counts.
8. Record capture-drop information when present in tcpdump output.
9. Write per-trial JSONL and CSV records and a run summary.

TLS connection success and PCAP measurement success are tracked separately. A successful TLS trial is not automatically treated as a successful PCAP measurement.

## Analysis population and statistics

- Warm-ups are excluded.
- Timing statistics include successful TLS trials with valid elapsed-time values.
- PCAP statistics include trials whose PCAP measurement status is `PASS`.
- Missing or invalid values are excluded and counted, not converted to zero.
- The analysis reports count, mean, median, sample standard deviation, min, max, p50, p90, p95, and total where applicable.
- Percentiles use linear interpolation over sorted observations.

## Evidence and interpretation

The committed run contains 30/30 successful TLS trials and 30/30 successful PCAP measurements for each group. The measured mean total captured TCP payload was 2,245 bytes for X25519 and 4,509 bytes for X25519MLKEM768.

These are connection-level TCP payload measurements from this capture setup. They do not isolate TLS handshake messages or attribute bytes to ClientHello, ServerHello, certificate, or CertificateVerify messages. The elapsed value is `s_client` process duration, not TLS-only handshake latency.

## Reproducibility artifacts

Committed trial CSV/JSONL, summaries, analysis JSON/CSV, and the report are under `results/`. Raw PCAPs and verbose logs remain local and are excluded from Git. Reproduction instructions and prerequisites are in [reproducibility.md](reproducibility.md).
