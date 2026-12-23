"""Tests for telemetry sequence and timing quality."""

from datetime import datetime, timedelta, timezone

from launcher_x.telemetry.quality import (
    QualityStatus,
    SequenceTracker,
)


def test_first_packet_is_valid():
    now = datetime.now(timezone.utc)
    tracker = SequenceTracker()

    result = tracker.classify("LX-001", 1, now, now)

    assert result.status == QualityStatus.VALID


def test_duplicate_packet_is_detected():
    now = datetime.now(timezone.utc)
    tracker = SequenceTracker()

    tracker.classify("LX-001", 1, now, now)
    result = tracker.classify("LX-001", 1, now, now)

    assert result.status == QualityStatus.DUPLICATE


def test_out_of_order_packet_is_detected():
    now = datetime.now(timezone.utc)
    tracker = SequenceTracker()

    tracker.classify("LX-001", 5, now, now)
    result = tracker.classify("LX-001", 3, now, now)

    assert result.status == QualityStatus.OUT_OF_ORDER


def test_late_packet_is_detected():
    now = datetime.now(timezone.utc)
    tracker = SequenceTracker(late_after_seconds=5)

    event_time = now - timedelta(seconds=10)

    result = tracker.classify("LX-001", 1, event_time, now)

    assert result.status == QualityStatus.LATE


def test_vehicles_have_independent_sequences():
    now = datetime.now(timezone.utc)
    tracker = SequenceTracker()

    tracker.classify("LX-001", 10, now, now)
    result = tracker.classify("LX-002", 1, now, now)

    assert result.status == QualityStatus.VALID
