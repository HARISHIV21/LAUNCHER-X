import numpy as np
import pytest

from launcher_x.rf.iq_channel import (
    IQChannelConfig,
    apply_channel,
)


def test_noiseless_channel_preserves_signal():
    samples = np.ones(1000, dtype=complex)

    result = apply_channel(
        samples,
        IQChannelConfig(snr_db=200),
    )

    assert np.mean(np.abs(result.received - samples)) < 1e-8


def test_attenuation_reduces_signal_amplitude():
    samples = np.ones(1000, dtype=complex)

    result = apply_channel(
        samples,
        IQChannelConfig(
            attenuation_db=20,
            snr_db=200,
        ),
    )

    assert np.mean(np.abs(result.received)) == pytest.approx(
        0.1, abs=1e-8
    )


def test_phase_offset_rotates_signal():
    samples = np.ones(1000, dtype=complex)

    result = apply_channel(
        samples,
        IQChannelConfig(
            phase_offset_deg=90,
            snr_db=200,
        ),
    )

    assert np.mean(result.received.real) == pytest.approx(
        0, abs=1e-8
    )
    assert np.mean(result.received.imag) == pytest.approx(
        1, abs=1e-8
    )


def test_doppler_changes_signal_phase_over_time():
    samples = np.ones(1000, dtype=complex)

    result = apply_channel(
        samples,
        IQChannelConfig(
            doppler_hz=1000,
            sample_rate_hz=100_000,
            snr_db=200,
        ),
    )

    assert not np.allclose(result.received, samples)


def test_noise_reduces_measured_snr():
    samples = np.ones(100_000, dtype=complex)

    result = apply_channel(
        samples,
        IQChannelConfig(
            snr_db=20,
            seed=42,
        ),
    )

    assert result.measured_snr_db == pytest.approx(
        20, abs=0.3
    )


def test_same_seed_produces_same_output():
    samples = np.ones(1000, dtype=complex)
    config = IQChannelConfig(snr_db=15, seed=123)

    first = apply_channel(samples, config)
    second = apply_channel(samples, config)

    np.testing.assert_array_equal(
        first.received,
        second.received,
    )


def test_invalid_sample_rate_is_rejected():
    with pytest.raises(ValueError):
        apply_channel(
            np.ones(100, dtype=complex),
            IQChannelConfig(sample_rate_hz=0),
        )


def test_empty_samples_are_rejected():
    with pytest.raises(ValueError):
        apply_channel(
            np.array([], dtype=complex),
            IQChannelConfig(),
        )


def test_non_finite_samples_are_rejected():
    samples = np.array([1 + 1j, np.nan + 0j])

    with pytest.raises(ValueError):
        apply_channel(samples, IQChannelConfig())


def test_zero_power_signal_is_rejected():
    samples = np.zeros(100, dtype=complex)

    with pytest.raises(ValueError):
        apply_channel(samples, IQChannelConfig())


def test_multipath_disabled_preserves_existing_behaviour():
    samples = np.ones(1000, dtype=complex)

    baseline = apply_channel(
        samples,
        IQChannelConfig(snr_db=30, seed=42),
    )

    multipath_off = apply_channel(
        samples,
        IQChannelConfig(
            snr_db=30,
            multipath_enabled=False,
            seed=42,
        ),
    )

    np.testing.assert_array_equal(
        baseline.received,
        multipath_off.received,
    )


def test_multipath_changes_received_signal():
    samples = np.ones(100, dtype=complex)

    baseline = apply_channel(
        samples,
        IQChannelConfig(snr_db=100),
    )

    reflected = apply_channel(
        samples,
        IQChannelConfig(
            snr_db=100,
            multipath_enabled=True,
            reflection_gain=0.5,
            reflection_delay_samples=5,
            reflection_phase_deg=0,
        ),
    )

    assert not np.allclose(baseline.received, reflected.received)


def test_multipath_delay_creates_initial_direct_only_samples():
    samples = np.ones(20, dtype=complex)

    result = apply_channel(
        samples,
        IQChannelConfig(
            snr_db=100,
            multipath_enabled=True,
            reflection_gain=0.5,
            reflection_delay_samples=5,
            reflection_phase_deg=0,
        ),
    )

    np.testing.assert_allclose(
        result.received[:5],
        1.0,
        atol=1e-4,
    )

    np.testing.assert_allclose(
        result.received[5:],
        1.5,
        atol=1e-4,
    )


def test_invalid_reflection_gain_is_rejected():
    with pytest.raises(ValueError):
        apply_channel(
            np.ones(100, dtype=complex),
            IQChannelConfig(
                multipath_enabled=True,
                reflection_gain=1.5,
            ),
        )


def test_negative_reflection_delay_is_rejected():
    with pytest.raises(ValueError):
        apply_channel(
            np.ones(100, dtype=complex),
            IQChannelConfig(
                multipath_enabled=True,
                reflection_delay_samples=-1,
            ),
        )


def test_adc_disabled_preserves_existing_output():
    samples = np.ones(1000, dtype=complex)

    baseline = apply_channel(
        samples,
        IQChannelConfig(snr_db=30, seed=42),
    )

    adc_off = apply_channel(
        samples,
        IQChannelConfig(
            snr_db=30,
            adc_enabled=False,
            seed=42,
        ),
    )

    np.testing.assert_array_equal(
        baseline.received,
        adc_off.received,
    )


def test_adc_quantization_produces_discrete_levels():
    samples = np.linspace(-0.9, 0.9, 1000).astype(complex)

    result = apply_channel(
        samples,
        IQChannelConfig(
            snr_db=100,
            adc_enabled=True,
            adc_bits=4,
            adc_full_scale=1.0,
        ),
    )

    unique_levels = np.unique(result.received.real)
    assert len(unique_levels) <= 16


def test_adc_clipping_limits_iq_amplitudes():
    samples = np.full(1000, 2.0 + 2.0j, dtype=complex)

    result = apply_channel(
        samples,
        IQChannelConfig(
            snr_db=100,
            adc_enabled=True,
            adc_bits=12,
            adc_full_scale=1.0,
        ),
    )

    assert np.max(np.abs(result.received.real)) <= 1.0
    assert np.max(np.abs(result.received.imag)) <= 1.0


def test_higher_adc_bit_depth_has_finer_resolution():
    samples = np.linspace(-0.9, 0.9, 1000).astype(complex)

    low_resolution = apply_channel(
        samples,
        IQChannelConfig(
            snr_db=100,
            adc_enabled=True,
            adc_bits=4,
        ),
    )

    high_resolution = apply_channel(
        samples,
        IQChannelConfig(
            snr_db=100,
            adc_enabled=True,
            adc_bits=12,
        ),
    )

    assert len(np.unique(high_resolution.received.real)) > len(
        np.unique(low_resolution.received.real)
    )


def test_invalid_adc_bit_depth_is_rejected():
    with pytest.raises(ValueError):
        apply_channel(
            np.ones(100, dtype=complex),
            IQChannelConfig(adc_enabled=True, adc_bits=1),
        )


def test_adc_clipping_percentage_tracks_saturation():
    samples = np.ones(100, dtype=complex) * (1.0 + 1.0j)

    result = apply_channel(
        samples,
        IQChannelConfig(
            snr_db=100,
            adc_enabled=True,
            adc_bits=8,
            adc_full_scale=0.5,
        ),
    )

    assert result.clipped_i_samples == 100
    assert result.clipped_q_samples == 100
    assert result.clipping_percentage == 100.0
    assert result.adc_step_size > 0
