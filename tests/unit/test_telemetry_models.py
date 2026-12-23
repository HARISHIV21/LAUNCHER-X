"""Tests for telemetry packet validation."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from launcher_x.telemetry.models import TelemetryPacket


def valid_packet():
    return {
        "vehicle_id": "LX-001",
        "sequence": 1,
        "timestamp": datetime.now(timezone.utc),
        "altitude_m": 120.5,
        "velocity_mps": 35.2,
        "battery_voltage_v": 24.1,
        "temperature_c": 28.5,
        "latitude_deg": 48.8566,
        "longitude_deg": 2.3522,
        "flight_state": "ASCENT",
    }


def test_valid_packet_is_accepted():
    packet = TelemetryPacket(**valid_packet())
    assert packet.vehicle_id == "LX-001"
    assert packet.sequence == 1


def test_missing_timezone_is_rejected():
    data = valid_packet()
    data["timestamp"] = datetime(2026, 12, 22, 12, 0, 0)

    with pytest.raises(ValidationError):
        TelemetryPacket(**data)


def test_invalid_latitude_is_rejected():
    data = valid_packet()
    data["latitude_deg"] = 120

    with pytest.raises(ValidationError):
        TelemetryPacket(**data)


def test_negative_altitude_is_rejected():
    data = valid_packet()
    data["altitude_m"] = -10

    with pytest.raises(ValidationError):
        TelemetryPacket(**data)


def test_unknown_fields_are_rejected():
    data = valid_packet()
    data["unknown_parameter"] = 100

    with pytest.raises(ValidationError):
        TelemetryPacket(**data)
