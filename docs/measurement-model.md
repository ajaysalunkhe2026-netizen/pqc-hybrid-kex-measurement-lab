# Measurement Model

This document distinguishes the protocol layer being discussed from the value actually collected.

## Metrics collected in the current experiment

| Metric | Source / method | Interpretation |
|---|---|---|
| Configured group | Experiment YAML | Requested key-exchange group |
| Negotiated group | OpenSSL client output | Group reported by the client; checked against configuration |
| TLS success | Client exit status, connection output, certificate verification, negotiated-group check | Trial-level connection validation |
| TCP payload bytes, client → server | tshark `tcp.len`, destination port equals server port | Sum of TCP payload lengths in that direction for the captured connection |
| TCP payload bytes, server → client | tshark `tcp.len`, source port equals server port | Sum of TCP payload lengths in that direction for the captured connection |
| Payload packet counts | Matching tshark TCP packets with `tcp.len > 0` | Count of packets carrying TCP payload in each direction |
| PCAP frame count | tshark frame-number field | Frames present in the trial capture |
| Capture drops | tcpdump completion output, when reported | Packets tcpdump reports dropped by kernel |
| Elapsed seconds | Python monotonic clock around `openssl s_client` process | Client-process duration, not TLS-only handshake latency |

## Protocol-layer distinctions

These quantities are not interchangeable:

1. **TLS handshake message bytes** — bytes belonging to parsed TLS handshake messages.
2. **TLS record bytes** — TLS records, including record framing and potentially encrypted content.
3. **TCP payload bytes** — TCP segment payload observed in the capture; may include TLS records and other application data.
4. **IP / link-layer bytes** — include lower-layer headers and are not measured by the current TCP-payload counters.

The current experiment reports connection-level TCP payload. It does not independently parse and total ClientHello, ServerHello, certificate, CertificateVerify, or other individual TLS handshake messages.

## Not currently measured

The current committed run does not claim direct measurement of client/server key-share encoded sizes, isolated handshake-message sizes, certificate-chain DER size, CertificateVerify signature size, retransmission causality, or TLS-only handshake latency. Such metrics require dedicated parsing or instrumentation and should be added as separate, validated measurements rather than inferred from aggregate TCP payload.
