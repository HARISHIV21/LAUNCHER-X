import numpy as np
import pytest

from launcher_x.rf.modulation import modulate


def test_bpsk_symbol_mapping():
    result = modulate([0, 1], "BPSK")
    np.testing.assert_allclose(result.symbols, [1, -1])


def test_qpsk_symbol_mapping():
    result = modulate([0, 0, 0, 1, 1, 1, 1, 0], "QPSK")

    expected = np.array([
        (1 + 1j) / np.sqrt(2),
        (-1 + 1j) / np.sqrt(2),
        (-1 - 1j) / np.sqrt(2),
        (1 - 1j) / np.sqrt(2),
    ])

    np.testing.assert_allclose(result.symbols, expected)


def test_samples_per_symbol():
    result = modulate([0, 1], "BPSK", samples_per_symbol=8)

    assert len(result.waveform) == 16
    assert np.all(result.waveform[:8] == 1)
    assert np.all(result.waveform[8:] == -1)


def test_bpsk_unit_symbol_power():
    result = modulate([0, 1, 0, 1], "BPSK")
    np.testing.assert_allclose(np.abs(result.symbols) ** 2, 1.0)


def test_qpsk_unit_symbol_power():
    result = modulate([0, 0, 0, 1], "QPSK")
    np.testing.assert_allclose(np.abs(result.symbols) ** 2, 1.0)


def test_qpsk_requires_even_bits():
    with pytest.raises(ValueError):
        modulate([0, 1, 0], "QPSK")


def test_invalid_bits_rejected():
    with pytest.raises(ValueError):
        modulate([0, 1, 2], "BPSK")


def test_empty_bits_rejected():
    with pytest.raises(ValueError):
        modulate([], "BPSK")


def test_invalid_scheme_rejected():
    with pytest.raises(ValueError):
        modulate([0, 1], "8PSK")


def test_invalid_samples_per_symbol_rejected():
    with pytest.raises(ValueError):
        modulate([0, 1], "BPSK", samples_per_symbol=0)
