"""RF link-budget calculations for LAUNCHER-X."""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class LinkBudgetResult:
    wavelength_m: float
    fspl_db: float
    eirp_dbm: float
    received_power_dbm: float
    noise_power_dbm: float
    snr_db: float
    link_margin_db: float


def calculate_link_budget(
    *,
    frequency_mhz: float,
    distance_km: float,
    tx_power_dbm: float,
    tx_gain_dbi: float,
    rx_gain_dbi: float,
    tx_loss_db: float,
    rx_loss_db: float,
    bandwidth_hz: float,
    noise_figure_db: float,
    required_snr_db: float,
) -> LinkBudgetResult:
    """Calculate a free-space RF link budget."""

    values = (
        frequency_mhz, distance_km, bandwidth_hz
    )

    if any(not math.isfinite(v) or v <= 0 for v in values):
        raise ValueError("Frequency, distance and bandwidth must be positive.")

    other_values = (
        tx_power_dbm, tx_gain_dbi, rx_gain_dbi,
        tx_loss_db, rx_loss_db, noise_figure_db,
        required_snr_db,
    )

    if any(not math.isfinite(v) for v in other_values):
        raise ValueError("All RF parameters must be finite.")

    speed_of_light = 299_792_458.0
    frequency_hz = frequency_mhz * 1_000_000
    distance_m = distance_km * 1_000

    wavelength_m = speed_of_light / frequency_hz

    fspl_db = (
        20 * math.log10(4 * math.pi * distance_m / wavelength_m)
    )

    eirp_dbm = tx_power_dbm + tx_gain_dbi - tx_loss_db

    received_power_dbm = (
        eirp_dbm + rx_gain_dbi - rx_loss_db - fspl_db
    )

    noise_power_dbm = (
        -174 + 10 * math.log10(bandwidth_hz) + noise_figure_db
    )

    snr_db = received_power_dbm - noise_power_dbm
    link_margin_db = snr_db - required_snr_db

    return LinkBudgetResult(
        wavelength_m=wavelength_m,
        fspl_db=fspl_db,
        eirp_dbm=eirp_dbm,
        received_power_dbm=received_power_dbm,
        noise_power_dbm=noise_power_dbm,
        snr_db=snr_db,
        link_margin_db=link_margin_db,
    )
