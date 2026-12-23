# 5. Testing and Validation

## 5.1 Purpose

This document describes the software tests and observed prototype validation activities.

## 5.2 Automated test suite

The project uses pytest for automated unit testing. The latest recorded execution completed with 100 passing tests.

```text
100 passed in 0.27s
```

The tested modules include:

- `test_alarms.py` — telemetry alarm activation, recovery, and state independence.
- `test_channel_model.py` — RF link and channel integration.
- `test_freshness.py` — telemetry freshness monitoring.
- `test_iq_channel.py` — IQ impairment processing.
- `test_link_budget.py` — link-budget calculations.
- `test_modulation.py` — BPSK and Gray-coded QPSK symbol mapping.
- `test_mqtt_receiver.py` — receiver behaviour.
- `test_simulator.py` — simulated telemetry generation.
- `test_telemetry_models.py` — packet schema validation.
- `test_telemetry_quality.py` — sequence and packet quality classification, including configured and unknown initial baselines.

## 5.3 Static compilation check

The following command completed successfully:

```bash
python -m compileall -q src applications tests
```

## 5.4 Telemetry scenario validation

The publisher was run with a one-second interval. The observed simulator sequence covered all five configured flight states:

| Flight state | Observed sequence range |
|---|---:|
| PAD | 0–4 |
| ASCENT | 5–34 |
| COAST | 35–49 |
| DESCENT | 50–74 |
| LANDED | 75 onwards |

The out-of-order fault injector was also executed. It published sequence 0, sequence 1, future sequence 3, then out-of-order sequence 2, followed by sequences 4 and 5.

## 5.5 Dashboard startup validation

The Streamlit RF dashboard started successfully and was accessible at `http://localhost:8501` during the recorded validation session.

## 5.6 Validation interpretation

The automated test results provide evidence that the tested software functions behaved as expected for their defined test cases. The publisher logs demonstrate the configured simulator state transitions, and the dashboard startup confirms that the application can launch.

These checks do not constitute a complete end-to-end integration qualification, hardware validation, RF measurement campaign, or flight-readiness assessment.

## 5.7 Reproduction commands

Run the automated checks from the project root:

```bash
python -m compileall -q src applications tests
pytest -q
```

Start the RF dashboard:

```bash
streamlit run applications/rf_dashboard.py
```

For telemetry validation, start the Docker services and MQTT receiver before running the publisher and fault-injection scenarios. Refer to the configuration and operations document for the commands.
