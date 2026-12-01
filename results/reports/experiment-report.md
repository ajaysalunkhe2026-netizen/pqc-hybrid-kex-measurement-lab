\# TLS 1.3 Classical vs Hybrid Key Exchange

\## Reproducible Local Measurement Report



\*\*Project:\*\* PQC Hybrid Key Exchange Measurement Lab  

\*\*Experiment date:\*\* 1 December 2026  

\*\*Protocol:\*\* TLS 1.3  

\*\*Status:\*\* Completed — Local Controlled Experiment  

\*\*Researcher:\*\* Independent Lab



\---



\## 1. Research Objective



The objective of this experiment is to compare a classical TLS 1.3 key exchange configuration with a hybrid post-quantum key exchange configuration.



Two configurations were evaluated:



\- Classical baseline: X25519

\- Hybrid candidate: X25519MLKEM768



The experiment measures TLS connection success, negotiated key exchange group, captured TCP payload bytes, packet counts, packet capture status, and client process elapsed time.



The purpose is to produce reproducible measurements under a controlled local environment, not to make generalized claims about internet-wide TLS performance.



\## 2. Experimental Environment



| Component | Configuration |

|---|---|

| Operating environment | Docker |

| Container OS | Ubuntu 24.04 |

| OpenSSL | 3.5.9 |

| Protocol | TLS 1.3 |

| Packet capture | tcpdump |

| Packet analysis | tshark |

| Experiment language | Python 3 |

| Server | OpenSSL s\_server |

| Client | OpenSSL s\_client |

| Network | Localhost / loopback |

| Certificate | Local self-signed test certificate |



The local test certificate was used for controlled testing. It is not a publicly trusted production certificate.



\## 3. Experimental Configurations



\### Configuration A — Classical



\- Experiment ID: baseline-x25519

\- Configured group: X25519

\- Protocol: TLS 1.3

\- Warm-up trials: 3

\- Measured trials: 30



\### Configuration B — Hybrid



\- Experiment ID: hybrid-x25519mlkem768

\- Configured group: X25519MLKEM768

\- Protocol: TLS 1.3

\- Warm-up trials: 3

\- Measured trials: 30



Warm-up trials were excluded from aggregate statistics.



\## 4. Trial Execution Results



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



\## 5. TCP Payload Measurements



The following values represent the mean captured TCP payload per measured connection.



| Metric | X25519 | X25519MLKEM768 |

|---|---:|---:|

| Client → Server | 346 bytes | 1,522 bytes |

| Server → Client | 1,899 bytes | 2,987 bytes |

| Total TCP payload | 2,245 bytes | 4,509 bytes |

| Client → Server payload packets | 3 | 3 |

| Server → Client payload packets | 4 | 4 |

| Mean PCAP frames | 16.00 | 15.97 |

| Mean dropped packets | 0 | 0 |



\### 5.1 Payload Difference



Total TCP payload difference:



4,509 − 2,245 = 2,264 bytes



Percentage difference:



(2,264 / 2,245) × 100 = 100.85%



Observed ratio:



4,509 / 2,245 = 2.008×



In this experiment, the hybrid configuration generated approximately 2.008 times the captured TCP payload of the classical configuration.



\### 5.2 Directional Difference



Client to Server:



\- Classical: 346 bytes

\- Hybrid: 1,522 bytes

\- Difference: 1,176 bytes

\- Increase: 339.88%



Server to Client:



\- Classical: 1,899 bytes

\- Hybrid: 2,987 bytes

\- Difference: 1,088 bytes

\- Increase: 57.29%



These are directional TCP payload measurements for the captured connections.



\## 6. Process Elapsed Time



The measured elapsed time represents the duration of the s\_client process.



| Metric | Classical | Hybrid |

|---|---:|---:|

| Mean elapsed time | 59.56 ms | 59.20 ms |

| Minimum | 23.27 ms | 22.71 ms |

| Maximum | 139.47 ms | 136.22 ms |



The observed mean difference was approximately -0.36 ms for the hybrid configuration.



This metric is not TLS-only handshake latency. It includes s\_client process execution time and should not be interpreted as proof that either key exchange is faster.



No performance superiority conclusion is drawn from this measurement.



\## 7. Measurement Methodology



The experiment runner performed the following operations:



1\. Started a local OpenSSL TLS server.

2\. Waited for server readiness.

3\. Started a TLS 1.3 client connection.

4\. Captured the connection using tcpdump.

5\. Recorded client and server logs.

6\. Collected negotiated group and connection status.

7\. Processed packet captures using tshark.

8\. Recorded directional TCP payload bytes and packet counts.

9\. Stored per-trial records in CSV and JSONL.

10\. Generated aggregate experiment summaries.

11\. Compared the classical and hybrid datasets.



The analysis excluded warm-up trials.



PCAP aggregate statistics included only trials with successful PCAP measurement.



\## 8. Statistical Observations



The captured TCP payload measurements were consistent across all 30 measured trials within each configuration.



For total TCP payload:



\- X25519: 2,245 bytes per trial.

\- X25519MLKEM768: 4,509 bytes per trial.



The directional payload byte counts were also identical across the measured trials within each configuration.



This demonstrates repeatability under the specific controlled setup. It does not establish repeatability across different operating systems, networks, TLS implementations, or production environments.



\## 9. Measurement Limitations



The following limitations are important when interpreting the results:



1\. TCP payload byte counts cover the captured connection, not isolated TLS handshake bytes.

2\. The experiment does not independently isolate ClientHello, ServerHello, certificate, or CertificateVerify byte contributions.

3\. Elapsed time measures s\_client process duration, not TLS-only handshake latency.

4\. The experiment uses localhost loopback rather than a real network path.

5\. The experiment uses a local test certificate.

6\. Results are specific to the tested OpenSSL version and configuration.

7\. No internet-wide adoption or production workload conclusion can be derived from these results.

8\. A 30-trial sample is not sufficient to establish universal performance characteristics.



\## 10. Reproducibility Artifacts



Primary experiment outputs:



\*\*Classical\*\*

\- `results/baseline-x25519/20261201-124340/summary.json`

\- `results/baseline-x25519/20261201-124340/trials.csv`

\- `results/baseline-x25519/20261201-124340/trials.jsonl`



\*\*Hybrid\*\*

\- `results/hybrid-x25519mlkem768/20261201-124906/summary.json`

\- `results/hybrid-x25519mlkem768/20261201-124906/trials.csv`

\- `results/hybrid-x25519mlkem768/20261201-124906/trials.jsonl`



\*\*Analysis\*\*

\- `results/analysis/analysis.json`

\- `results/analysis/comparison.csv`



Raw PCAP files and verbose logs are retained locally and excluded from Git tracking.



\## 11. Conclusion



In this controlled local TLS 1.3 experiment, both X25519 and X25519MLKEM768 completed 30 out of 30 measured connections successfully.



The hybrid configuration produced 4,509 bytes of mean captured TCP payload per connection, compared with 2,245 bytes for the classical configuration.



This represents an observed increase of approximately 100.85%, or a 2.008× ratio, in captured TCP payload.



The experiment demonstrates a measurable difference in connection-level TCP payload under the tested conditions.



It does not establish the exact TLS handshake byte overhead, production network impact, or universal latency characteristics of hybrid post-quantum key exchange.



\*\*Lab view. The label is not the measurement. The measurement is limited to the evidence collected.\*\*



\---



\*\*Report classification:\*\* Local experimental measurement  

\*\*Evidence status:\*\* Experiment summaries and comparison outputs generated  

\*\*Publication caution:\*\* Interpret all results within the stated methodology and limitations.

