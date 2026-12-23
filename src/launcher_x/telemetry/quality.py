"""Telemetry quality, sequence-gap and freshness monitoring."""

import time
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum


class QualityStatus(str, Enum):
    VALID = "VALID"
    LATE = "LATE"
    DUPLICATE = "DUPLICATE"
    OUT_OF_ORDER = "OUT_OF_ORDER"


@dataclass(frozen=True)
class QualityResult:
    status: QualityStatus
    reason: str


class SequenceTracker:
    """Track sequence numbers independently for each vehicle."""

    def __init__(
        self,
        late_after_seconds: float = 5.0,
        initial_sequence: int | None = None,
    ):
        if late_after_seconds < 0:
            raise ValueError("late_after_seconds cannot be negative")

        if initial_sequence is not None and initial_sequence < 0:
            raise ValueError("initial_sequence cannot be negative")

        self.late_after_seconds = late_after_seconds
        self.initial_sequence = initial_sequence
        self.last_sequence: dict[str, int] = {}
        self.missing_packets: dict[str, int] = {}

    @property
    def total_missing(self) -> int:
        return sum(self.missing_packets.values())

    def classify(
        self,
        vehicle_id: str,
        sequence: int,
        event_timestamp: datetime,
        received_at: datetime | None = None,
    ) -> QualityResult:

        if event_timestamp.tzinfo is None or event_timestamp.utcoffset() is None:
            raise ValueError("event_timestamp must be timezone-aware")

        previous = self.last_sequence.get(vehicle_id)

        if previous is not None and sequence == previous:
            return QualityResult(
                QualityStatus.DUPLICATE,
                "Sequence number already received",
            )

        if previous is not None and sequence < previous:
            return QualityResult(
                QualityStatus.OUT_OF_ORDER,
                "Sequence number is older than the latest received packet",
            )

        now = received_at or datetime.now(timezone.utc)

        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("received_at must be timezone-aware")

        age_seconds = (
            now.astimezone(timezone.utc)
            - event_timestamp.astimezone(timezone.utc)
        ).total_seconds()

        if previous is not None and sequence > previous + 1:
            gap = sequence - previous - 1
            self.missing_packets[vehicle_id] = (
                self.missing_packets.get(vehicle_id, 0) + gap
            )
        elif previous is None and self.initial_sequence is not None:
            if sequence > self.initial_sequence:
                gap = sequence - self.initial_sequence
                self.missing_packets[vehicle_id] = (
                    self.missing_packets.get(vehicle_id, 0) + gap
                )

        self.last_sequence[vehicle_id] = sequence

        if age_seconds > self.late_after_seconds:
            return QualityResult(
                QualityStatus.LATE,
                f"Packet arrived {age_seconds:.2f} seconds after event time",
            )

        return QualityResult(
            QualityStatus.VALID,
            "Packet passed sequence and timing checks",
        )


@dataclass(frozen=True)
class FreshnessResult:
    status: str
    age_seconds: float | None


class FreshnessMonitor:
    """Monitor time since the most recent packet for each vehicle."""

    def __init__(self, stale_after_seconds: float = 3.0):
        if stale_after_seconds <= 0:
            raise ValueError("stale_after_seconds must be positive")

        self.stale_after_seconds = stale_after_seconds
        self.last_received: dict[str, float] = {}

    def record_received(
        self,
        vehicle_id: str,
        received_at: float | None = None,
    ) -> None:
        self.last_received[vehicle_id] = (
            time.monotonic() if received_at is None else received_at
        )

    def check(
        self,
        vehicle_id: str,
        now: float | None = None,
    ) -> FreshnessResult:

        if vehicle_id not in self.last_received:
            return FreshnessResult("NO_DATA", None)

        current = time.monotonic() if now is None else now
        age = max(0.0, current - self.last_received[vehicle_id])

        if age > self.stale_after_seconds:
            return FreshnessResult("STALE", age)

        return FreshnessResult("HEALTHY", age)
