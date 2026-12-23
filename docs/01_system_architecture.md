# 1. System Architecture

## 1.1 Purpose

This document describes the architecture of LAUNCHER-X, a software prototype for telemetry monitoring and RF link simulation. The two workflows are implemented as separate subsystems.

## 1.2 System overview

LAUNCHER-X contains two main workflows:

1. Telemetry monitoring: generates simulated vehicle data, transports it through MQTT, validates incoming packets, monitors data quality and freshness, stores measurements in InfluxDB, and presents them in Grafana.
2. RF link simulation: calculates a theoretical link budget and applies configurable impairments to complex baseband IQ samples. A Streamlit application exposes the model inputs and results.

## 1.3 Telemetry architecture

```text
+--------------------+
| Vehicle simulator  |
+---------+----------+
          | JSON telemetry
          v
+--------------------+
| MQTT publisher     |
+---------+----------+
          | MQTT / QoS 1
          v
+--------------------+
| Mosquitto broker   |
+---------+----------+
          | launcher/telemetry
          v
+------------------------------+
| Python MQTT receiver         |
| - JSON decoding              |
| - Pydantic schema validation |
| - sequence quality checks    |
| - freshness monitoring       |
+---------------+--------------+
                |
                v
+--------------------+      +--------------------+
| InfluxDB           |----->| Grafana            |
| telemetry storage  |      | dashboards         |
+--------------------+      +--------------------+
```

### Components

- **Simulator:** produces deterministic telemetry values and flight-state transitions.
- **Publisher:** serialises telemetry packets as JSON and publishes them to the MQTT topic `launcher/telemetry`.
- **Mosquitto:** provides MQTT message transport.
- **Receiver:** decodes and validates packets, classifies sequence quality, tracks data freshness, and writes accepted measurements and health information to InfluxDB.
- **InfluxDB:** stores time-series telemetry and health measurements.
- **Grafana:** queries stored measurements and displays telemetry trends and monitoring indicators.

## 1.4 RF simulation architecture

```text
+-------------------------+
| Streamlit user inputs   |
+------------+------------+
             |
             v
+-------------------------+
| Link-budget calculation |
+------------+------------+
             |
             v
+-------------------------+
| RF channel integration  |
+------------+------------+
             |
             v
+-------------------------+
| IQ channel model        |
| - attenuation           |
| - Doppler and phase     |
| - AWGN                  |
| - optional multipath    |
| - optional ADC effects  |
+------------+------------+
             |
             v
+-------------------------+
| Results and plots       |
+-------------------------+
```

The link-budget module calculates theoretical RF power and signal-to-noise quantities. The channel model applies corresponding attenuation and configurable baseband impairments to an input complex sample array.

## 1.5 Module boundaries

The telemetry and RF workflows are independent. The RF dashboard does not consume live telemetry from MQTT or InfluxDB. The modulation utilities provide BPSK and Gray-coded QPSK symbol mapping but are not integrated into the dashboard channel-simulation path.

## 1.6 Deployment model

Docker Compose is used to run Mosquitto, InfluxDB, and Grafana. The Python publisher, receiver, and Streamlit dashboard run as local application processes in the development environment.

## 1.7 Data flow and failure boundaries

Telemetry packet validation occurs before database storage. Invalid JSON and structurally invalid packets are rejected. Duplicate packets are not stored again. Out-of-order and late packets are classified and recorded according to the receiver implementation. Database write failures are logged without terminating the receiver process.

Freshness monitoring uses receiver-side monotonic time to distinguish healthy, stale, and no-data conditions.

## 1.8 Architectural scope

The architecture is a software prototype. It does not include a physical RF front end, real launcher telemetry, flight-qualified infrastructure, or a connected hardware-in-the-loop bench.
