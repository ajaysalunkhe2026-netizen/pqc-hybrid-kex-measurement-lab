# Limitations

The findings in this repository apply only to the recorded local experiment and its configuration.

## Measurement limitations

- TCP payload byte counts cover the captured TCP connection, not isolated TLS handshake bytes.
- The current analyzer does not independently attribute bytes to ClientHello, ServerHello, certificate, CertificateVerify, or individual handshake messages.
- The elapsed-time metric measures the `openssl s_client` process duration, not TLS-only handshake latency.
- Packet counts and frame counts depend on the capture point and local stack behavior.
- The runner records tcpdump drop information when it is present in the capture log; absence of a parsed value should not be interpreted as proof of zero drops.

## Environment limitations

- The experiment uses localhost loopback in a Docker/virtualized environment, not a real network path.
- CPU scheduling, host load, virtualization, and container networking can affect timing and packet behavior.
- A local self-signed test certificate is used; this does not represent a publicly trusted production certificate or a production PKI chain.
- Results are specific to the tested OpenSSL 3.5.9 build, configuration, operating environment, and capture tooling.

## Statistical and external-validity limitations

- Each configuration has 30 measured trials after 3 warm-ups.
- Identical observed byte totals across these trials show repeatability within this particular setup, not across systems or networks.
- The sample does not establish universal performance characteristics or production impact.
- No internet-wide adoption, deployment readiness, security-strength equivalence, or cost conclusion can be inferred.

## Interpretation guardrails

- The observed 100.85% increase is an increase in captured connection-level TCP payload in this experiment, not a claim of 100.85% TLS handshake overhead.
- The small difference in mean `s_client` process duration is not evidence that either group is faster.
- Keep measured values separate from specification-derived values, hypotheses, and illustrative examples.

**Lab view. The label is not the measurement. Conclusions must remain within the evidence collected.**
