import numpy as np
import pytest

from launcher_x.rf.channel_model import simulate_link
from launcher_x.rf.link_budget import calculate_link_budget


@pytest.fixture
def budget():
    return calculate_link_budget(
        frequency_mhz=2200,
        distance_km=100,
        tx_power_dbm=30,
        tx_gain_dbi=10,
        rx_gain_dbi=5,
        tx_loss_db=2,
        rx_loss_db=1,
        bandwidth_hz=1_000_000,
        noise_figure_db=3,
        required_snr_db=10,
    )


def test_link_budget_drives_iq_channel(budget):
    samples = np.ones(100_000, dtype=complex)

    result = simulate_link(
        samples,
        budget,
        tx_power_dbm=30,
        seed=42,
    )

    expected_amplitude = 10 ** (
        -(30 - budget.received_power_dbm) / 20
    )

    assert np.mean(np.abs(result.received)) == pytest.approx(
        expected_amplitude, rel=0.02
    )


def test_integrated_channel_uses_link_budget_snr(budget):
    samples = np.ones(100_000, dtype=complex)

    result = simulate_link(
        samples,
        budget,
        tx_power_dbm=30,
        seed=42,
    )

    assert result.measured_snr_db == pytest.approx(
        budget.snr_db, abs=0.3
    )


def test_integrated_channel_supports_doppler(budget):
    samples = np.ones(1000, dtype=complex)

    result = simulate_link(
        samples,
        budget,
        tx_power_dbm=30,
        doppler_hz=1000,
        sample_rate_hz=100_000,
    )

    assert not np.allclose(result.received, result.received[0])


def test_integrated_channel_is_reproducible(budget):
    samples = np.ones(1000, dtype=complex)

    first = simulate_link(samples, budget, tx_power_dbm=30)
    second = simulate_link(samples, budget, tx_power_dbm=30)

    np.testing.assert_array_equal(first.received, second.received)
