# TLS 1.3 Classical vs Hybrid Key Exchange
## Reproducible Local Measurement Report

**Project:** PQC Hybrid Key Exchange Measurement Lab  
**Experiment date:** 1 December 2026  
**Protocol:** TLS 1.3  
**Status:** Completed — controlled local experiment  
**Researcher:** Independent lab

## 1. Research objective

Compare a classical TLS 1.3 key-exchange configuration (X25519) with a hybrid configuration (X25519MLKEM768) using a controlled local client/server setup.

The experiment records TLS connection success, negotiated group, captured connection-level TCP payload, packet counts, packet-capture status, and OpenSSL client-process elapsed time. It is not an internet-wide or production benchmark.

## 2. Experimental environment

| Component | Configuration |
|---|---|
| Container OS | Ubuntu 24.04 |
| OpenSSL | 3.5.9, source build |
| Protocol | TLS 1.3 |
| Packet capture | tcpdump |
| Packet analysis | tshark |
| Experiment language | Python 3 |
| Server / client | OpenSSL `s_server` / `s_client` |
| Network | Localhost loopback |
| Certificate | Local self-signed test certificate |

The Dockerfile pins the OpenSSL source version and verifies the source archive SHA-256 before building. The local test certificate is not a publicly trusted production certificate.

## 3. Experimental configurations

| Parameter | Classical | Hybrid |
|---|---|---|
| Experiment ID | baseline-x25519 | hybrid-x25519mlkem768 |
| Configured group | X25519 | X25519MLKEM768 |
| Warm-up trials | 3 | 3 |
| Measured trials | 30 | 30 |

Warm-up trials were excluded from aggregate analysis.

## 4. Trial execution results

| Metric | Classical | Hybrid |
|---|---:|---:|
| Requested measured trials | 30 | 30 |
| Successful TLS trials | 30 | 30 |
| Failed TLS trials | 0 | 0 |
| TLS success rate | 100% | 100% |
| Successful PCAP measurements | 30 | 30 |
| PCAP measurement errors | 0 | 0 |
| TCP dump packets dropped | 0 | 0 |

Both configurations completed all measured trials successfully in this local environment.

## 5. Captured TCP payload

Mean captured TCP payload per measured connection:

| Metric | X25519 | X25519MLKEM768 |
|---|---:|---:|
| Client → Server | 346 B | 1,522 B |
| Server → Client | 1,899 B | 2,987 B |
| **Total TCP payload** | **2,245 B** | **4,509 B** |
| Client → Server payload packets | 3 | 3 |
| Server → Client payload packets | 4 | 4 |
| Mean PCAP frames | 16.00 | 15.97 |
| Mean reported dropped packets | 0 | 0 |

### 5.1 Total payload difference

- Absolute difference: 4,509 − 2,245 = **2,264 bytes**
- Relative difference: (2,264 / 2,245) × 100 = **100.85%**
- Ratio: 4,509 / 2,245 = **2.008×**

In this experiment, the hybrid configuration generated approximately 2.008 times the captured TCP payload of the classical configuration.

### 5.2 Directional difference

**Client → Server**

- Classical: 346 B
- Hybrid: 1,522 B
- Difference: 1,176 B (+339.88%)

**Server → Client**

- Classical: 1,899 B
- Hybrid: 2,987 B
- Difference: 1,088 B (+57.29%)

These are directional TCP payload measurements for the captured connections, not isolated TLS handshake-message sizes.

## 6. Client-process elapsed time

The measured elapsed time is the duration of the `s_client` process.

| Metric | Classical | Hybrid |
|---|---:|---:|
| Mean | 59.56 ms | 59.20 ms |
| Median | 57.50 ms | 55.35 ms |
| Sample standard deviation | 21.87 ms | 22.43 ms |
| Minimum | 23.27 ms | 22.71 ms |
| Maximum | 139.47 ms | 136.22 ms |
| p90 | 83.48 ms | 81.22 ms |
| p95 | 88.77 ms | 97.56 ms |

The observed mean difference is approximately −0.36 ms for the hybrid configuration. This is not TLS-only handshake latency and must not be interpreted as evidence that either key exchange is faster.

## 7. Measurement procedure

For each trial, the runner:

1. Starts a local OpenSSL TLS server restricted to TLS 1.3 and the configured group.
2. Waits for server readiness.
3. Starts tcpdump on loopback for the trial-specific TCP port.
4. Starts an OpenSSL TLS 1.3 client with certificate verification enabled.
5. Records client output, exit status, negotiated-group evidence, and process elapsed time.
6. Stops capture and server processes.
7. Uses tshark to count frames and directional TCP payload bytes and packets.
8. Records tcpdump drop information when available.
9. Writes per-trial JSONL and CSV records and a run summary.

TLS success and PCAP measurement success are evaluated separately. The analyzer excludes warm-ups, uses successful TLS trials for timing, and uses PCAP-pass trials for packet-derived metrics. Missing or invalid values are excluded and counted rather than converted to zero.

## 8. Repeatability observations

The captured directional and total TCP payload values were identical across all 30 measured trials within each configuration. This demonstrates repeatability within this particular controlled setup only. It does not establish repeatability across operating systems, networks, TLS implementations, or production environments.

## 9. Limitations

1. TCP payload counts cover the captured connection, not isolated TLS handshake bytes.
2. The experiment does not independently isolate ClientHello, ServerHello, certificate, or CertificateVerify byte contributions.
3. Elapsed time measures `s_client` process duration, not TLS-only handshake latency.
4. The experiment uses localhost loopback rather than a real network path.
5. A local self-signed test certificate is used.
6. Results are specific to the tested OpenSSL version, build, configuration, and capture tools.
7. No internet-wide adoption or production workload conclusion can be derived.
8. A 30-trial sample does not establish universal performance characteristics.
9. Packet counts and capture observations depend on the capture point and local networking stack.

## 10. Reproducibility artifacts

**Classical**
- `results/baseline-x25519/20261201-124340/summary.json`
- `results/baseline-x25519/20261201-124340/trials.csv`
- `results/baseline-x25519/20261201-124340/trials.jsonl`

**Hybrid**
- `results/hybrid-x25519mlkem768/20261201-124906/summary.json`
- `results/hybrid-x25519mlkem768/20261201-124906/trials.csv`
- `results/hybrid-x25519mlkem768/20261201-124906/trials.jsonl`

**Analysis**
- `results/analysis/analysis.json`
- `results/analysis/comparison.csv`

Raw PCAP files and verbose logs are retained locally and excluded from Git tracking.

## 11. Conclusion

In this controlled local TLS 1.3 experiment, both X25519 and X25519MLKEM768 completed 30 of 30 measured connections successfully, with 30 of 30 successful PCAP measurements per configuration.

The hybrid configuration produced 4,509 bytes of mean captured TCP payload per connection, compared with 2,245 bytes for the classical configuration: an observed increase of 100.85%, or 2.008×, under the tested conditions.

This result is a connection-level TCP payload observation. It does not establish exact TLS handshake byte overhead, production network impact, or universal latency characteristics of hybrid post-quantum key exchange.

**Lab view. The label is not the measurement. The measurement is limited to the evidence collected.**

**Report classification:** Local experimental measurement  
**Evidence status:** Trial summaries and comparison outputs committed  
**Publication caution:** Interpret all results within the stated methodology and limitations.
