# 3. Telemetry Pipeline

## 3.1 Overview

The telemetry pipeline transfers simulated vehicle measurements through MQTT to a Python receiver, which validates and classifies packets before storing measurements in InfluxDB for visualisation in Grafana.

## 3.2 Message generation

The simulator generates telemetry for vehicle `LX-001`. Its flight-state timeline is:

| State | Approximate elapsed time |
|---|---:|
| PAD | 0–5 seconds |
| ASCENT | 5–35 seconds |
| COAST | 35–50 seconds |
| DESCENT | 50–75 seconds |
| LANDED | 75 seconds onwards |

The publisher serialises each packet as JSON and publishes it to `launcher/telemetry` using MQTT QoS 1. Messages are not retained by the broker.

## 3.3 Reception and validation

The Python receiver subscribes to the telemetry topic and processes incoming messages in the following order:

1. Decode the incoming JSON payload.
2. Validate the packet against the Pydantic telemetry model.
3. Classify packet sequence and age.
4. Refresh reception time only when the packet quality is VALID.
5. Skip duplicate packets.
6. Store accepted, late, and out-of-order measurements with their quality classification.
7. Update telemetry-health measurements.

Malformed JSON and structurally invalid packets are rejected before database storage.

## 3.4 Packet quality monitoring

The sequence tracker maintains the latest sequence number independently for each vehicle. It identifies duplicate and out-of-order packets and detects missing sequence numbers through gaps in the sequence.

An optional initial sequence baseline can be configured when the expected starting sequence is known. In this case, the tracker can detect missing packets before the first received packet. When the baseline is unknown (the default configuration used by the MQTT receiver), the first received packet establishes the tracking reference and is not treated as evidence of earlier packet loss.

Late-packet classification uses packet age with a configured threshold of 5 seconds. A late packet is still stored, but its quality is marked as LATE.

Out-of-order packets are also stored with an OUT_OF_ORDER classification. This preserves the measurement while making the ordering problem visible.

## 3.5 Telemetry freshness

Freshness is calculated using the receiver local monotonic clock rather than comparing wall-clock timestamps. The configured stale threshold is 3 seconds.

| Status | Meaning |
|---|---|
| NO_DATA | No reception has yet been recorded for the vehicle |
| HEALTHY | A recent packet has been received |
| STALE | No packet has been received within the freshness threshold |

The receiver periodically checks freshness and writes health status to InfluxDB. When a new packet arrives after a stale period, the vehicle can return to HEALTHY.

## 3.6 Fault handling

| Fault condition | Expected receiver behaviour |
|---|---|
| Malformed JSON | Reject and log the payload |
| Invalid packet fields | Reject through schema validation |
| Duplicate sequence | Classify and skip duplicate storage |
| Out-of-order sequence | Flag and store the packet |
| Late packet | Flag and store the packet |
| Missing sequence | Record a sequence gap |
| Publisher interruption | Report stale telemetry after threshold |
| Broker disconnection | MQTT client reconnects and subscribes again |
| Database write failure | Log the failure and keep receiver process running |

## 3.7 Storage and visualisation

InfluxDB stores telemetry measurements and a separate telemetry-health measurement. Grafana queries these time-series to display vehicle parameters, flight-state history, packet quality, and freshness.

The latest displayed flight state represents the most recently stored state. Historical graphs can therefore show earlier flight phases while the latest state is LANDED.

## 3.8 Operational boundary

The pipeline demonstrates software message handling and monitoring using generated data. It does not establish the performance, timing, reliability, or safety of a real launcher telemetry ground segment.
