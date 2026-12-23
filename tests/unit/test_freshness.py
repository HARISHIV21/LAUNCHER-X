from datetime import datetime, timedelta, timezone

import pytest

from launcher_x.telemetry.quality import (
    FreshnessMonitor,
    SequenceTracker,
    QualityStatus,
)


def test_freshness_reports_no_data_initially():
    monitor = FreshnessMonitor(stale_after_seconds=3)
    result = monitor.check("LX-001", now=10)
    assert result.status == "NO_DATA"
    assert result.age_seconds is None


def test_freshness_is_healthy_within_threshold():
    monitor = FreshnessMonitor(stale_after_seconds=3)
    monitor.record_received("LX-001", received_at=10)
    result = monitor.check("LX-001", now=12)
    assert result.status == "HEALTHY"
    assert result.age_seconds == 2


def test_freshness_becomes_stale_after_threshold():
    monitor = FreshnessMonitor(stale_after_seconds=3)
    monitor.record_received("LX-001", received_at=10)
    result = monitor.check("LX-001", now=14)
    assert result.status == "STALE"


def test_new_packet_restores_healthy_status():
    monitor = FreshnessMonitor(stale_after_seconds=3)
    monitor.record_received("LX-001", received_at=10)
    monitor.record_received("LX-001", received_at=20)
    assert monitor.check("LX-001", now=21).status == "HEALTHY"


def test_sequence_gap_is_counted():
    tracker = SequenceTracker()
    now = datetime.now(timezone.utc)

    tracker.classify("LX-001", 10, now, now)
    tracker.classify("LX-001", 13, now, now)

    assert tracker.total_missing == 2
    assert tracker.missing_packets["LX-001"] == 2


def test_duplicate_does_not_increase_missing_count():
    tracker = SequenceTracker()
    now = datetime.now(timezone.utc)

    tracker.classify("LX-001", 10, now, now)
    result = tracker.classify("LX-001", 10, now, now)

    assert result.status == QualityStatus.DUPLICATE
    assert tracker.total_missing == 0


def test_out_of_order_does_not_increase_missing_count():
    tracker = SequenceTracker()
    now = datetime.now(timezone.utc)

    tracker.classify("LX-001", 10, now, now)
    result = tracker.classify("LX-001", 8, now, now)

    assert result.status == QualityStatus.OUT_OF_ORDER
    assert tracker.total_missing == 0


def test_negative_freshness_threshold_is_rejected():
    with pytest.raises(ValueError):
        FreshnessMonitor(stale_after_seconds=0)
