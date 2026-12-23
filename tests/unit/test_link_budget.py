"""Unit tests for RF link-budget calculations."""

import math
import pytest

from launcher_x.rf.link_budget import calculate_link_budget


@pytest.fixture
def reference_budget():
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


def test_wavelength(reference_budget):
    expected = 299_792_458 / 2_200_000_000
    assert reference_budget.wavelength_m == pytest.approx(expected)


def test_free_space_path_loss(reference_budget):
    expected = 139.30
    assert reference_budget.fspl_db == pytest.approx(expected, abs=0.02)


def test_eirp(reference_budget):
    assert reference_budget.eirp_dbm == pytest.approx(38.0)


def test_received_power(reference_budget):
    expected = 38 + 5 - 1 - reference_budget.fspl_db
    assert reference_budget.received_power_dbm == pytest.approx(expected)


def test_noise_power(reference_budget):
    assert reference_budget.noise_power_dbm == pytest.approx(-111.0)


def test_snr(reference_budget):
    expected = reference_budget.received_power_dbm + 111
    assert reference_budget.snr_db == pytest.approx(expected)


def test_link_margin(reference_budget):
    assert reference_budget.link_margin_db == pytest.approx(
        reference_budget.snr_db - 10
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("frequency_mhz", 0),
        ("frequency_mhz", -2200),
        ("distance_km", 0),
        ("distance_km", -100),
        ("bandwidth_hz", 0),
        ("bandwidth_hz", -1),
    ],
)
def test_invalid_positive_parameters_are_rejected(field, value):
    parameters = {
        "frequency_mhz": 2200,
        "distance_km": 100,
        "tx_power_dbm": 30,
        "tx_gain_dbi": 10,
        "rx_gain_dbi": 5,
        "tx_loss_db": 2,
        "rx_loss_db": 1,
        "bandwidth_hz": 1_000_000,
        "noise_figure_db": 3,
        "required_snr_db": 10,
    }

    parameters[field] = value

    with pytest.raises(ValueError):
        calculate_link_budget(**parameters)


def test_nan_parameter_is_rejected():
    with pytest.raises(ValueError):
        calculate_link_budget(
            frequency_mhz=math.nan,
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
