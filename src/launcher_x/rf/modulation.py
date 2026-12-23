"""Digital baseband modulation for LAUNCHER-X."""

from dataclasses import dataclass
from typing import Literal

import numpy as np
from numpy.typing import NDArray


ModulationScheme = Literal["BPSK", "QPSK"]


@dataclass(frozen=True)
class ModulationResult:
    scheme: str
    bits: NDArray[np.int_]
    symbols: NDArray[np.complex128]
    waveform: NDArray[np.complex128]
    samples_per_symbol: int


def modulate(
    bits,
    scheme: ModulationScheme = "QPSK",
    samples_per_symbol: int = 8,
) -> ModulationResult:
    """Map binary input to BPSK or Gray-coded QPSK baseband samples."""

    data = np.asarray(bits)

    if data.ndim != 1 or data.size == 0:
        raise ValueError("bits must be a non-empty one-dimensional array")

    if not np.all(np.isin(data, [0, 1])):
        raise ValueError("bits must contain only 0 and 1")

    if (
        isinstance(samples_per_symbol, bool)
        or not isinstance(samples_per_symbol, int)
        or samples_per_symbol <= 0
    ):
        raise ValueError("samples_per_symbol must be a positive integer")

    data = data.astype(int)

    if scheme == "BPSK":
        symbols = (1.0 - 2.0 * data).astype(np.complex128)

    elif scheme == "QPSK":
        if len(data) % 2 != 0:
            raise ValueError("QPSK requires an even number of bits")

        pairs = data.reshape(-1, 2)

        # Gray mapping:
        # 00 -> (+1 + j)/sqrt(2)
        # 01 -> (-1 + j)/sqrt(2)
        # 11 -> (-1 - j)/sqrt(2)
        # 10 -> (+1 - j)/sqrt(2)
        i_values = 1.0 - 2.0 * pairs[:, 1]
        q_values = 1.0 - 2.0 * pairs[:, 0]

        symbols = (
            (i_values + 1j * q_values) / np.sqrt(2.0)
        ).astype(np.complex128)

    else:
        raise ValueError("scheme must be BPSK or QPSK")

    waveform = np.repeat(symbols, samples_per_symbol)

    return ModulationResult(
        scheme=scheme,
        bits=data,
        symbols=symbols,
        waveform=waveform,
        samples_per_symbol=samples_per_symbol,
    )
