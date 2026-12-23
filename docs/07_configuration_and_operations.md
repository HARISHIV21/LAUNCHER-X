# 7. Configuration and Operations

## 7.1 Environment

The project was developed using Python 3.12.16 on macOS. Python dependencies are listed in `requirements.txt` and project configuration is defined in `pyproject.toml`.

## 7.2 Python environment setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

## 7.3 Environment variables and credentials

Create a local `.env` file in the project root. Supply the following variables using private development values:

| Variable | Purpose |
|---|---|
| `INFLUXDB_PASSWORD` | Initial InfluxDB password |
| `INFLUXDB_TOKEN` | InfluxDB administrative token used by the local services |
| `GRAFANA_ADMIN_PASSWORD` | Grafana administrator password |

The Docker Compose configuration passes these values to the relevant containers. Grafana datasource provisioning reads the InfluxDB token through an environment-variable reference.

Never commit `.env`, passwords, or tokens. The `.gitignore` file excludes local environment and credential files.

## 7.4 Start infrastructure services

Start Docker Desktop before running:

```bash
docker compose up -d
docker compose ps
```

The Compose environment provides Mosquitto, InfluxDB, and Grafana.

## 7.5 Start the telemetry receiver

```bash
python -m launcher_x.telemetry.mqtt_receiver
```

The receiver subscribes to the telemetry topic and processes incoming messages.

## 7.6 Start the telemetry publisher

In a separate terminal:

```bash
python -m launcher_x.telemetry.mqtt_publisher --vehicle LX-001 --interval 1 --count 0
```

The publisher runs continuously until interrupted with Ctrl+C. A new publisher process starts a new simulator sequence.

## 7.7 Fault-injection operations

Stop the normal publisher before running an individual fault scenario. Keep the receiver and infrastructure running.

```bash
python -m launcher_x.telemetry.fault_injector --scenario delay --delay 6 --count 5
python -m launcher_x.telemetry.fault_injector --scenario duplicate --count 5
python -m launcher_x.telemetry.fault_injector --scenario out_of_order --count 5
python -m launcher_x.telemetry.fault_injector --scenario corrupt --count 5
python -m launcher_x.telemetry.fault_injector --scenario drop --count 20
python -m launcher_x.telemetry.fault_injector --scenario interruption --count 10
```

Run the scenarios individually to observe receiver classification and monitoring behaviour.

## 7.8 Grafana access

Open `http://localhost:3000` after the Grafana service has started. Sign in using the locally configured administrator credentials. The provisioned dashboard is titled `LAUNCHER-X | Ground Telemetry Monitoring`.

## 7.9 Start the RF dashboard

```bash
streamlit run applications/rf_dashboard.py
```

Open `http://localhost:8501` in a browser.

## 7.10 Run automated tests

```bash
python -m compileall -q src applications tests
pytest -q
```

## 7.11 Shutdown

Stop running Python processes with Ctrl+C. Stop the Docker Compose services using:

```bash
docker compose down
```

## 7.12 Operational notes

- Docker Desktop must be running before Compose commands can connect to the Docker daemon.
- Keep the MQTT receiver running while testing publisher and fault-injection scenarios.
- Stop the continuous publisher before running a fault injector in the same terminal.
- Grafana displays stored time-series data; the latest state may differ from earlier historical states.
- Keep credentials local and use environment variables rather than hardcoding secrets.
