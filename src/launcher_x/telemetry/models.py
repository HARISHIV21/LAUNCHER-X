"""Canonical telemetry packet model for LAUNCHER-X."""

from datetime import datetime, timezone
from math import isfinite
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TelemetryPacket(BaseModel):
    """One simulated launcher telemetry packet."""

    model_config = ConfigDict(extra="forbid")

    vehicle_id: str = Field(min_length=1, max_length=64)
    sequence: int = Field(ge=0)
    timestamp: datetime

    altitude_m: float
    velocity_mps: float
    battery_voltage_v: float
    temperature_c: float
    latitude_deg: float
    longitude_deg: float

    flight_state: Literal[
        "PAD",
        "ASCENT",
        "COAST",
        "DESCENT",
        "LANDED",
    ]

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")
        return value.astimezone(timezone.utc)

    @field_validator(
        "altitude_m",
        "velocity_mps",
        "battery_voltage_v",
        "temperature_c",
        "latitude_deg",
        "longitude_deg",
    )
    @classmethod
    def values_must_be_finite(cls, value: float) -> float:
        if not isfinite(value):
            raise ValueError("telemetry values must be finite")
        return value

    @field_validator("altitude_m", "battery_voltage_v")
    @classmethod
    def non_negative_physical_values(cls, value: float) -> float:
        if value < 0:
            raise ValueError("value cannot be negative")
        return value

    @field_validator("latitude_deg")
    @classmethod
    def valid_latitude(cls, value: float) -> float:
        if not -90 <= value <= 90:
            raise ValueError("latitude must be between -90 and 90")
        return value

    @field_validator("longitude_deg")
    @classmethod
    def valid_longitude(cls, value: float) -> float:
        if not -180 <= value <= 180:
            raise ValueError("longitude must be between -180 and 180")
        return value
