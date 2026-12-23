"""Tests for transition-based telemetry alarms."""

from launcher_x.telemetry.alarms import TelemetryAlarmManager


def test_low_battery_alarm_activates():
    manager = TelemetryAlarmManager()

    events = manager.evaluate(
        vehicle_id="LX-001",
        telemetry_status="HEALTHY",
        battery_voltage_v=20.0,
        temperature_c=25.0,
    )

    assert len(events) == 1
    assert events[0]["alarm"] == "LOW_BATTERY"
    assert events[0]["state"] == "ACTIVE"


def test_repeated_low_battery_does_not_create_duplicate_event():
    manager = TelemetryAlarmManager()

    manager.evaluate("LX-001", "HEALTHY", battery_voltage_v=20.0)
    events = manager.evaluate("LX-001", "HEALTHY", battery_voltage_v=19.5)

    assert events == []


def test_low_battery_alarm_clears_after_recovery():
    manager = TelemetryAlarmManager()

    manager.evaluate("LX-001", "HEALTHY", battery_voltage_v=20.0)
    events = manager.evaluate("LX-001", "HEALTHY", battery_voltage_v=23.0)

    assert len(events) == 1
    assert events[0]["alarm"] == "LOW_BATTERY"
    assert events[0]["state"] == "CLEARED"


def test_high_temperature_alarm_activates():
    manager = TelemetryAlarmManager()

    events = manager.evaluate(
        "LX-001",
        "HEALTHY",
        battery_voltage_v=24.0,
        temperature_c=75.0,
    )

    assert len(events) == 1
    assert events[0]["alarm"] == "HIGH_TEMPERATURE"
    assert events[0]["state"] == "ACTIVE"


def test_stale_telemetry_alarm_activates_and_clears():
    manager = TelemetryAlarmManager()

    active = manager.evaluate("LX-001", "STALE")
    cleared = manager.evaluate("LX-001", "HEALTHY")

    assert active[0]["alarm"] == "STALE_TELEMETRY"
    assert active[0]["state"] == "ACTIVE"
    assert cleared[0]["alarm"] == "STALE_TELEMETRY"
    assert cleared[0]["state"] == "CLEARED"


def test_no_data_does_not_trigger_stale_alarm():
    manager = TelemetryAlarmManager()

    events = manager.evaluate("LX-001", "NO_DATA")

    assert events == []


def test_sensor_alarms_are_not_evaluated_when_telemetry_is_stale():
    manager = TelemetryAlarmManager()

    events = manager.evaluate(
        "LX-001",
        "STALE",
        battery_voltage_v=10.0,
        temperature_c=100.0,
    )

    assert len(events) == 1
    assert events[0]["alarm"] == "STALE_TELEMETRY"


def test_alarm_states_are_independent_between_vehicles():
    manager = TelemetryAlarmManager()

    manager.evaluate("LX-001", "HEALTHY", battery_voltage_v=20.0)
    events = manager.evaluate("LX-002", "HEALTHY", battery_voltage_v=20.0)

    assert len(events) == 1
    assert events[0]["vehicle_id"] == "LX-002"
    assert events[0]["state"] == "ACTIVE"
