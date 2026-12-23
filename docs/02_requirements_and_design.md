# 2. Requirements and Design

## 2.1 Purpose

This document records the functional requirements and principal design decisions implemented in LAUNCHER-X.

## 2.2 Telemetry monitoring requirements

| ID | Requirement | Design implementation |
|---|---|---|
| TEL-01 | Generate representative vehicle telemetry | Deterministic software simulator |
| TEL-02 | Transport telemetry messages | MQTT publisher and Mosquitto broker |
| TEL-03 | Validate packet structure and values | Pydantic TelemetryPacket model |
| TEL-04 | Identify duplicate packets | SequenceTracker |
| TEL-05 | Identify out-of-order packets | SequenceTracker |
| TEL-06 | Identify late packets | Packet timestamp and configured age threshold |
| TEL-07 | Detect missing sequence numbers | Sequence-gap tracking |
| TEL-08 | Monitor telemetry freshness | FreshnessMonitor using monotonic time |
| TEL-09 | Store telemetry measurements | InfluxDB time-series database |
| TEL-10 | Visualise telemetry and health | Grafana dashboard |

## 2.3 Telemetry packet design

Each packet contains:

- Vehicle identifier and sequence number.
- Timezone-aware timestamp.
- Altitude and velocity.
- Battery voltage and temperature.
- Latitude and longitude.
- Flight state: PAD, ASCENT, COAST, DESCENT, or LANDED.

The data model rejects additional fields, non-finite numeric values, invalid geographic coordinates, negative altitude or battery voltage, and timestamps without timezone information.

## 2.4 Data-quality design

Packet quality classification includes:

- VALID: packet passes the sequence and age checks.
- LATE: packet age exceeds the configured late threshold.
- DUPLICATE: sequence number has already been received.
- OUT_OF_ORDER: sequence number is older than the most recently accepted sequence.

Missing sequence numbers are identified through gaps between received sequence values. Duplicate packets are skipped by the receiver. Out-of-order packets are flagged and stored, preserving the received measurement while exposing its ordering issue.

Freshness is monitored separately from packet ordering. The current implementation uses a 3-second stale threshold and reports NO_DATA before a vehicle has recorded a valid reception time.

## 2.5 RF link-budget requirements

| ID | Requirement | Design implementation |
|---|---|---|
| RF-01 | Calculate wavelength | Speed of light divided by carrier frequency |
| RF-02 | Calculate free-space path loss | Friis free-space path-loss equation |
| RF-03 | Calculate EIRP | Transmitter power, antenna gain, and transmitter loss |
| RF-04 | Estimate received power | EIRP, receiver gain, receiver loss, and path loss |
| RF-05 | Estimate thermal noise | -174 dBm/Hz, bandwidth, and noise figure |
| RF-06 | Calculate SNR and link margin | Received power, noise power, and required SNR |

## 2.6 IQ channel-model requirements

The software channel model accepts a one-dimensional complex sample array and supports:

- Configurable attenuation.
- Additive white Gaussian noise.
- Doppler frequency shift.
- Phase offset.
- Optional delayed multipath reflection.
- Optional ADC clipping and quantisation.

The random noise generator uses a configurable seed to support repeatable tests. Input arrays and model parameters are validated before processing.

## 2.7 Design assumptions

- The telemetry source is a software simulator.
- MQTT provides message transport; it does not provide application-level flight safety.
- The link-budget calculation uses a free-space propagation model.
- IQ samples are complex baseband samples, not digitised measurements from a physical receiver.
- Channel impairments are configurable software approximations.

## 2.8 Non-functional considerations

The prototype emphasises modularity, deterministic testing, input validation, clear separation between subsystems, and configuration through environment variables. It is not designed or qualified for safety-critical or operational flight use.
