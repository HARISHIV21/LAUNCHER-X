"""Integration between RF link-budget and IQ channel simulation."""

import numpy as np

from launcher_x.rf.iq_channel import (
    IQChannelConfig,
    IQChannelResult,
    apply_channel,
)
from launcher_x.rf.link_budget import LinkBudgetResult


def simulate_link(
    samples: np.ndarray,
    budget: LinkBudgetResult,
    *,
    tx_power_dbm: float,
    sample_rate_hz: float = 1_000_000.0,
    doppler_hz: float = 0.0,
    phase_offset_deg: float = 0.0,
    multipath_enabled: bool = False,
    reflection_gain: float = 0.35,
    reflection_delay_samples: int = 5,
    reflection_phase_deg: float = 90.0,
    adc_enabled: bool = False,
    adc_bits: int = 12,
    adc_full_scale: float = 1.0,
    seed: int = 42,
) -> IQChannelResult:
    """Apply link-budget attenuation and SNR to an IQ signal."""

    attenuation_db = tx_power_dbm - budget.received_power_dbm

    config = IQChannelConfig(
        attenuation_db=attenuation_db,
        snr_db=budget.snr_db,
        sample_rate_hz=sample_rate_hz,
        doppler_hz=doppler_hz,
        phase_offset_deg=phase_offset_deg,
        multipath_enabled=multipath_enabled,
        reflection_gain=reflection_gain,
        reflection_delay_samples=reflection_delay_samples,
        reflection_phase_deg=reflection_phase_deg,
        adc_enabled=adc_enabled,
        adc_bits=adc_bits,
        adc_full_scale=adc_full_scale,
        seed=seed,
    )

    return apply_channel(samples, config)
