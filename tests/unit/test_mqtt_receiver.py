"""Tests for telemetry receiver validation and quality handling."""

import json
from datetime import datetime, timezone

from launcher_x.telemetry.mqtt_receiver import TelemetryReceiver


class FakeStore:
    def __init__(self):
        self.records = []

    def write(self, packet, quality):
        self.records.append((packet, quality))


def valid_payload(sequence=0):
    return json.dumps({
        "vehicle_id": "LX-001",
        "sequence": sequence,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "altitude_m": 100.0,
        "velocity_mps": 50.0,
        "battery_voltage_v": 24.0,
        "temperature_c": 25.0,
        "latitude_deg": 48.8566,
        "longitude_deg": 2.3522,
        "flight_state": "ASCENT",
    }).encode("utf-8")


def test_valid_packet_is_stored():
    store = FakeStore()
    receiver = TelemetryReceiver(store)

    receiver.process_payload(valid_payload())

    assert receiver.received == 1
    assert receiver.stored == 1
    assert len(store.records) == 1


def test_invalid_json_is_rejected():
    store = FakeStore()
    receiver = TelemetryReceiver(store)

    receiver.process_payload(b"{not-json")

    assert receiver.invalid == 1
    assert receiver.stored == 0


def test_invalid_packet_is_rejected():
    store = FakeStore()
    receiver = TelemetryReceiver(store)

    payload = json.loads(valid_payload())
    payload["latitude_deg"] = 200

    receiver.process_payload(json.dumps(payload).encode())

    assert receiver.invalid == 1
    assert receiver.stored == 0


def test_duplicate_packet_is_not_stored_twice():
    store = FakeStore()
    receiver = TelemetryReceiver(store)

    receiver.process_payload(valid_payload(sequence=5))
    receiver.process_payload(valid_payload(sequence=5))

    assert receiver.stored == 1
    assert receiver.duplicates == 1


def test_out_of_order_packet_is_flagged_and_stored():
    store = FakeStore()
    receiver = TelemetryReceiver(store)

    receiver.process_payload(valid_payload(sequence=10))
    receiver.process_payload(valid_payload(sequence=8))

    assert receiver.out_of_order == 1
    assert receiver.stored == 2

def test_invalid_utf8_payload_is_rejected():
    store = FakeStore()
    receiver = TelemetryReceiver(store)

    receiver.process_payload(b"\\xff\\xfe")

    assert receiver.invalid == 1
    assert receiver.stored == 0


def test_missing_required_field_is_rejected():
    store = FakeStore()
    receiver = TelemetryReceiver(store)

    payload = json.loads(valid_payload())
    del payload["battery_voltage_v"]

    receiver.process_payload(json.dumps(payload).encode())

    assert receiver.invalid == 1
    assert receiver.stored == 0


def test_sequence_gap_is_detected_by_receiver():
    store = FakeStore()
    receiver = TelemetryReceiver(store)

    receiver.process_payload(valid_payload(sequence=10))
    receiver.process_payload(valid_payload(sequence=13))

    assert receiver.stored == 2
    assert receiver.tracker.total_missing == 2


def test_database_write_failure_does_not_crash_receiver():
    class FailingStore:
        def write(self, packet, quality):
            raise RuntimeError("Simulated database failure")

    receiver = TelemetryReceiver(FailingStore())

    receiver.process_payload(valid_payload(sequence=0))

    assert receiver.received == 1
    assert receiver.stored == 0
    assert receiver.invalid == 0


def test_duplicate_packet_does_not_refresh_freshness():
    store = FakeStore()
    receiver = TelemetryReceiver(store)

    receiver.process_payload(valid_payload(sequence=5))
    first_timestamp = receiver.freshness.last_received["LX-001"]

    receiver.process_payload(valid_payload(sequence=5))

    assert receiver.freshness.last_received["LX-001"] == first_timestamp


def test_out_of_order_packet_does_not_refresh_freshness():
    store = FakeStore()
    receiver = TelemetryReceiver(store)

    receiver.process_payload(valid_payload(sequence=10))
    first_timestamp = receiver.freshness.last_received["LX-001"]

    receiver.process_payload(valid_payload(sequence=8))

    assert receiver.freshness.last_received["LX-001"] == first_timestamp


def test_late_packet_does_not_refresh_freshness():
    from datetime import timedelta

    store = FakeStore()
    receiver = TelemetryReceiver(store)

    receiver.process_payload(valid_payload(sequence=1))
    first_timestamp = receiver.freshness.last_received["LX-001"]

    payload = json.loads(valid_payload(sequence=2))
    payload["timestamp"] = (
        datetime.now(timezone.utc) - timedelta(seconds=10)
    ).isoformat()

    receiver.process_payload(json.dumps(payload).encode())

    assert receiver.late == 1
    assert receiver.freshness.last_received["LX-001"] == first_timestamp


def test_database_failure_does_not_refresh_freshness():
    receiver = TelemetryReceiver(
        type("FailingStore", (), {
            "write": lambda self, packet, quality: (
                (_ for _ in ()).throw(RuntimeError("Database failure"))
            )
        })()
    )

    receiver.process_payload(valid_payload(sequence=1))

    assert receiver.stored == 0
    assert "LX-001" not in receiver.freshness.last_received


def test_alarm_event_is_persisted_after_valid_packet():
    class AlarmStore(FakeStore):
        def __init__(self):
            super().__init__()
            self.alarm_events = []

        def write_alarm(self, event):
            self.alarm_events.append(event)

    store = AlarmStore()
    receiver = TelemetryReceiver(store)

    payload = json.loads(valid_payload(sequence=1))
    payload["battery_voltage_v"] = 20.0

    receiver.process_payload(json.dumps(payload).encode())

    assert receiver.stored == 1
    assert len(store.alarm_events) == 1
    assert store.alarm_events[0]["alarm"] == "LOW_BATTERY"
    assert store.alarm_events[0]["state"] == "ACTIVE"


def test_alarm_storage_failure_does_not_interrupt_telemetry():
    class FailingAlarmStore(FakeStore):
        def write_alarm(self, event):
            raise RuntimeError("Simulated alarm database failure")

    store = FailingAlarmStore()
    receiver = TelemetryReceiver(store)

    payload = json.loads(valid_payload(sequence=1))
    payload["battery_voltage_v"] = 20.0

    receiver.process_payload(json.dumps(payload).encode())

    assert receiver.stored == 1
    assert len(store.records) == 1
    assert receiver.freshness.check("LX-001").status == "HEALTHY"
