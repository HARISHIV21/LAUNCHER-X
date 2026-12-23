# LAUNCHER-X
### Telemetry Monitoring & RF Link Simulation Platform

A Python-based engineering prototype for simulated launcher telemetry acquisition, packet-quality monitoring, time-series visualisation, RF link-budget analysis and complex baseband IQ channel modelling.

---

## 1. Project Overview

LAUNCHER-X explores two complementary engineering domains relevant to aerospace telemetry systems:

- **Telemetry Monitoring:** A software-defined telemetry pipeline for generating, transmitting, validating, monitoring and storing simulated vehicle data.
- **RF Link Simulation:** A software-based RF analysis environment implementing link-budget calculations and complex baseband IQ channel impairment modelling.

The project focuses on telemetry data integrity, communication monitoring, RF performance analysis and engineering visualisation.

## 2. System Architecture

LAUNCHER-X consists of two independent software workflows.

### Telemetry Monitoring Pipeline

```text
Vehicle Telemetry Simulator
          |
          v
      MQTT Publisher
          |
          v
    Mosquitto Broker
          |
          v
    Python MQTT Receiver
          |
          v
   Packet Validation
          |
          v
 Sequence & Freshness Monitoring
          |
          v
   Alarm Management
          |
          v
       InfluxDB
          |
          v
       Grafana
```

### RF Link Simulation Pipeline

```text
   RF Configuration Parameters
              |
              v
       Link Budget Model
              |
              v
     Complex Baseband IQ
              |
              v
       Channel Impairments
              |
              v
      Streamlit Dashboard
```

The RF simulation and telemetry monitoring pipelines are currently independent. There is no integrated RF-to-telemetry communication chain.

## 3. Technical Capabilities

### 3.1 Telemetry Monitoring

- Developed a Python telemetry simulator with configurable vehicle parameters and flight-state transitions.
- Implemented MQTT-based telemetry publishing and reception using Mosquitto.
- Integrated Pydantic-based packet validation.
- Implemented sequence tracking for duplicate, out-of-order and missing packet detection.
- Developed packet-age classification and telemetry freshness monitoring.
- Implemented telemetry alarm management and recovery-state handling.
- Integrated InfluxDB for time-series telemetry storage.
- Developed Grafana dashboards for telemetry parameters, packet quality and vehicle health monitoring.

### 3.2 RF Link Budget & Channel Simulation

- Implemented theoretical RF link-budget calculations.
- Modelled transmission and propagation parameters, including free-space path loss and received signal power.
- Developed complex baseband IQ signal-processing functionality.
- Implemented software channel impairments for evaluating signal behaviour.
- Developed a Streamlit interface for interactive RF parameter configuration and simulation visualisation.
- Implemented separate BPSK and Gray-coded QPSK symbol-mapping utilities.

## 4. Technology Stack

| Domain | Technologies |
|---|---|
| Programming | Python 3.12 |
| Messaging | MQTT, Mosquitto |
| Telemetry validation | Pydantic |
| Data storage | InfluxDB |
| Monitoring | Grafana |
| RF modelling | NumPy, complex IQ processing |
| Dashboard | Streamlit |
| Containerisation | Docker, Docker Compose |
| Testing | pytest |
| Version control | Git, GitHub |

## 5. Testing & Validation

The project includes automated tests covering the main telemetry and RF software components.

**Latest verified automated test execution:**

```text
100 passed in 0.27s
```

Validation coverage includes:

- Telemetry packet schema validation.
- MQTT receiver behaviour.
- Sequence tracking and packet-quality classification.
- Duplicate, out-of-order and sequence-gap detection.
- Configured and unknown initial sequence baselines.
- Telemetry freshness monitoring.
- Alarm activation and recovery.
- RF link-budget calculations.
- IQ channel impairment processing.
- BPSK and QPSK modulation utilities.
- Telemetry simulator behaviour.

Additional software checks:

```bash
python -m compileall -q src applications tests
git diff --check
```

The telemetry data path was also exercised using simulated MQTT packets, receiver processing and InfluxDB storage. Grafana was used for telemetry visualisation.

## 6. Installation & Execution

### Prerequisites

- macOS or Linux
- Python 3.12
- Docker Desktop or Docker Engine with Docker Compose

### Environment Setup

Clone the repository:

```bash
git clone https://github.com/HARISHIV21/LAUNCHER-X.git
cd LAUNCHER-X
```

Create and activate a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure environment variables:

```bash
cp .env.example .env
```

Update the local configuration values in `.env` as required by the Docker and application configuration. Keep credentials private and do not commit `.env`.

### Start Telemetry Infrastructure

```bash
docker compose up -d
docker compose ps
```

Start the MQTT receiver:

```bash
python -m launcher_x.telemetry.mqtt_receiver
```

In a separate terminal, publish simulated telemetry:

```bash
python -m launcher_x.telemetry.mqtt_publisher \
  --vehicle LX-001 \
  --interval 1 \
  --count 0
```

Open Grafana:

```text
http://localhost:3000
```

### Launch the RF Dashboard

```bash
streamlit run applications/rf_dashboard.py
```

Open:

```text
http://localhost:8501
```

### Execute Automated Tests

```bash
pytest -q
```

## 7. Repository Structure

```text
LAUNCHER-X/
│
├── applications/
│   └── rf_dashboard.py
│
├── docs/
│   ├── 01_system_architecture.md
│   ├── 02_requirements_and_design.md
│   ├── 03_telemetry_pipeline.md
│   ├── 04_rf_link_budget_and_iq_model.md
│   ├── 05_testing_and_validation.md
│   ├── 06_limitations_and_future_work.md
│   └── 07_configuration_and_operations.md
│
├── grafana/
│   └── dashboards/
│
├── src/
│   └── launcher_x/
│       ├── telemetry/
│       └── ...
│
├── tests/
│   └── unit/
│
├── .env.example
├── docker-compose.yml
├── pyproject.toml
└── requirements.txt
```

## 8. Engineering Scope & Limitations

LAUNCHER-X is a software engineering prototype. Its current scope is limited to the following:

- Telemetry measurements are generated by a software simulator, not acquired from a real launcher or flight vehicle.
- RF link-budget and IQ channel results are based on software models, not physical RF measurements.
- The RF simulation is not integrated with the MQTT telemetry transport pipeline.
- BPSK/QPSK modulation utilities are separate from the current dashboard channel-simulation workflow.
- No physical SDR, RF front-end, hardware-in-the-loop equipment or operational flight hardware is connected.
- The prototype has not undergone flight-system qualification or safety certification.

## 9. Future Engineering Development

Potential development directions include:

- Integration of modulation, channel simulation, demodulation and packet validation.
- Software-in-the-loop telemetry communication testing.
- Hardware-in-the-loop interface development.
- Real-time RF and telemetry performance evaluation.
- Extended fault-injection and communication-reliability testing.

## 10. Technical Documentation

Detailed engineering documentation is available in the `docs/` directory:

| Document | Description |
|---|---|
| 01 | System architecture |
| 02 | Requirements and design |
| 03 | Telemetry pipeline |
| 04 | RF link budget and IQ model |
| 05 | Testing and validation |
| 06 | Limitations and future work |
| 07 | Configuration and operations |

---

**Repository:** [github.com/HARISHIV21/LAUNCHER-X](https://github.com/HARISHIV21/LAUNCHER-X)

**Project:** LAUNCHER-X — Telemetry Monitoring & RF Link Simulation Prototype
