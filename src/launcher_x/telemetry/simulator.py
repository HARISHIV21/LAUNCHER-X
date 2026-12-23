"""Deterministic, configurable launcher telemetry simulation."""

from datetime import datetime, timezone
import math
import random

from launcher_x.telemetry.models import TelemetryPacket


class LauncherSimulator:
    def __init__(
        self,
        vehicle_id: str = "LX-001",
        seed: int = 42,
        interval_seconds: float = 1.0,
        start_sequence: int = 0,
    ):
        if start_sequence < 0:
            raise ValueError("start_sequence cannot be negative")

        self.vehicle_id = vehicle_id
        self.interval_seconds = interval_seconds
        self.sequence = start_sequence
        self.elapsed = 0.0
        self.rng = random.Random(seed)

    def _flight_state(self) -> str:
        if self.elapsed < 5:
            return "PAD"
        if self.elapsed < 35:
            return "ASCENT"
        if self.elapsed < 50:
            return "COAST"
        if self.elapsed < 75:
            return "DESCENT"
        return "LANDED"

    def _altitude(self) -> float:
        t = self.elapsed

        if t < 5:
            altitude = 0.0
        elif t < 35:
            altitude = 150.0 * (t - 5)
        elif t < 50:
            altitude = 4500.0
        elif t < 75:
            altitude = max(0.0, 4500.0 - 180.0 * (t - 50))
        else:
            altitude = 0.0

        # A stationary vehicle must remain at ground level.
        if t < 5 or t >= 75:
            return 0.0

        return max(0.0, altitude + self.rng.gauss(0, 2.0))

    def _velocity(self) -> float:
        t = self.elapsed

        if t < 5 or t >= 75:
            velocity = 0.0
        elif t < 35:
            velocity = 150.0
        elif t < 50:
            velocity = 0.0
        else:
            velocity = -180.0

        # No artificial velocity while stationary on the pad or landed.
        if t < 5 or t >= 75:
            return 0.0

        return velocity + self.rng.gauss(0, 0.5)

    def generate_packet(self) -> TelemetryPacket:
        """Generate one telemetry sample and advance simulation time."""

        t = self.elapsed

        altitude = self._altitude()
        velocity = self._velocity()

        voltage = max(
            18.0,
            24.5 - 0.035 * t + self.rng.gauss(0, 0.05),
        )

        temperature = (
            25.0
            + 0.08 * t
            + 2.0 * math.sin(t / 12.0)
            + self.rng.gauss(0, 0.15)
        )

        latitude = 48.8566 + self.rng.gauss(0, 0.00001)
        longitude = 2.3522 + self.rng.gauss(0, 0.00001)

        packet = TelemetryPacket(
            vehicle_id=self.vehicle_id,
            sequence=self.sequence,
            timestamp=datetime.now(timezone.utc),
            altitude_m=round(altitude, 3),
            velocity_mps=round(velocity, 3),
            battery_voltage_v=round(voltage, 3),
            temperature_c=round(temperature, 3),
            latitude_deg=latitude,
            longitude_deg=longitude,
            flight_state=self._flight_state(),
        )

        self.sequence += 1
        self.elapsed += self.interval_seconds

        return packet
