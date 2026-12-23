"""Configurable IQ channel impairment simulator."""

from dataclasses import dataclass
import math

import numpy as np


@dataclass(frozen=True)
class IQChannelConfig:
    attenuation_db: float = 0.0
    snr_db: float = 30.0
    sample_rate_hz: float = 1_000_000.0
    doppler_hz: float = 0.0
    phase_offset_deg: float = 0.0
    multipath_enabled: bool = False
    reflection_gain: float = 0.35
    reflection_delay_samples: int = 5
    reflection_phase_deg: float = 90.0
    adc_enabled: bool = False
    adc_bits: int = 12
    adc_full_scale: float = 1.0
    seed: int = 42


@dataclass(frozen=True)
class IQChannelResult:
    transmitted: np.ndarray
    received: np.ndarray
    signal_power: float
    noise_power: float
    measured_snr_db: float
    clipped_i_samples: int = 0
    clipped_q_samples: int = 0
    clipping_percentage: float = 0.0
    adc_step_size: float = 0.0


def apply_channel(
    samples: np.ndarray,
    config: IQChannelConfig,
) -> IQChannelResult:
    """Apply attenuation, AWGN, Doppler and phase offset."""

    samples = np.asarray(samples, dtype=np.complex128)

    if samples.ndim != 1 or samples.size == 0:
        raise ValueError("IQ samples must be a non-empty 1D array.")

    numeric_values = (
        config.attenuation_db,
        config.snr_db,
        config.sample_rate_hz,
        config.doppler_hz,
        config.phase_offset_deg,
        config.reflection_gain,
        config.reflection_phase_deg,
        config.adc_full_scale,
    )

    if not all(math.isfinite(v) for v in numeric_values):
        raise ValueError("Channel parameters must be finite.")

    if config.sample_rate_hz <= 0:
        raise ValueError("Sample rate must be positive.")

    if not 0 <= config.reflection_gain <= 1:
        raise ValueError("Reflection gain must be between 0 and 1.")

    if (
        not isinstance(config.reflection_delay_samples, int)
        or isinstance(config.reflection_delay_samples, bool)
        or config.reflection_delay_samples < 0
    ):
        raise ValueError("Reflection delay must be a non-negative integer.")

    if not np.all(np.isfinite(samples)):
        raise ValueError("IQ samples must be finite.")

    if (
        not isinstance(config.adc_bits, int)
        or isinstance(config.adc_bits, bool)
        or not 2 <= config.adc_bits <= 24
    ):
        raise ValueError("ADC bit depth must be an integer from 2 to 24.")

    if config.adc_full_scale <= 0:
        raise ValueError("ADC full scale must be positive.")

    rng = np.random.default_rng(config.seed)

    attenuation = 10 ** (-config.attenuation_db / 20)
    phase = np.deg2rad(config.phase_offset_deg)

    time = np.arange(samples.size) / config.sample_rate_hz

    carrier_rotation = np.exp(
        1j * (2 * np.pi * config.doppler_hz * time + phase)
    )

    clean_received = samples * attenuation * carrier_rotation

    if config.multipath_enabled and config.reflection_gain > 0:
        delay = config.reflection_delay_samples
        reflected = np.zeros_like(clean_received)

        if delay == 0:
            reflected = clean_received.copy()
        elif delay < clean_received.size:
            reflected[delay:] = clean_received[:-delay]

        reflection_phase = np.deg2rad(config.reflection_phase_deg)
        clean_received = (
            clean_received
            + config.reflection_gain
            * reflected
            * np.exp(1j * reflection_phase)
        )

    signal_power = float(np.mean(np.abs(clean_received) ** 2))

    if signal_power <= 0:
        raise ValueError("Input signal must have non-zero power.")

    noise_power = signal_power / (10 ** (config.snr_db / 10))

    noise = np.sqrt(noise_power / 2) * (
        rng.standard_normal(samples.size)
        + 1j * rng.standard_normal(samples.size)
    )

    received = clean_received + noise

    clipped_i_samples = 0
    clipped_q_samples = 0
    adc_step_size = 0.0

    if config.adc_enabled:
        levels = (2 ** config.adc_bits) - 1
        step = (2 * config.adc_full_scale) / levels
        adc_step_size = float(step)

        # Count overload samples BEFORE clipping.
        clipped_i_samples = int(
            np.count_nonzero(np.abs(received.real) > config.adc_full_scale)
        )
        clipped_q_samples = int(
            np.count_nonzero(np.abs(received.imag) > config.adc_full_scale)
        )

        i_clipped = np.clip(
            received.real,
            -config.adc_full_scale,
            config.adc_full_scale,
        )
        q_clipped = np.clip(
            received.imag,
            -config.adc_full_scale,
            config.adc_full_scale,
        )

        i_quantized = (
            np.round((i_clipped + config.adc_full_scale) / step)
            * step - config.adc_full_scale
        )
        q_quantized = (
            np.round((q_clipped + config.adc_full_scale) / step)
            * step - config.adc_full_scale
        )

        received = i_quantized + 1j * q_quantized

    measured_noise = received - clean_received
    measured_noise_power = float(
        np.mean(np.abs(measured_noise) ** 2)
    )

    measured_snr = 10 * np.log10(
        signal_power / measured_noise_power
    )

    return IQChannelResult(
        transmitted=samples.copy(),
        received=received,
        signal_power=signal_power,
        noise_power=measured_noise_power,
        measured_snr_db=float(measured_snr),
        clipped_i_samples=clipped_i_samples,
        clipped_q_samples=clipped_q_samples,
        clipping_percentage=(
            100.0 * (clipped_i_samples + clipped_q_samples)
            / (2 * received.size)
        ),
        adc_step_size=adc_step_size,
    )
