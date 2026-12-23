# 4. RF Link Budget and IQ Channel Model

## 4.1 Purpose

This document describes the theoretical RF link-budget calculation and the software IQ channel model implemented in LAUNCHER-X.

## 4.2 Link-budget inputs

The model accepts the following parameters:

- Carrier frequency (Hz).
- Transmitter-to-receiver distance (m).
- Transmitter power (dBm).
- Transmitter and receiver antenna gains (dBi).
- Transmitter and receiver losses (dB).
- Receiver bandwidth (Hz).
- Receiver noise figure (dB).
- Required SNR (dB).

## 4.3 Link-budget equations

### Wavelength

λ = c / f

where c is the speed of light and f is the carrier frequency.

### Free-space path loss

FSPL(dB) = 20 log10(4πd / λ)

where d is the propagation distance.

### Effective isotropic radiated power

EIRP(dBm) = P_TX + G_TX - L_TX

### Received power

P_RX(dBm) = EIRP + G_RX - L_RX - FSPL

### Thermal noise power

P_N(dBm) = -174 + 10 log10(B) + NF

where B is receiver bandwidth in Hz and NF is receiver noise figure in dB.

### Signal-to-noise ratio and link margin

SNR(dB) = P_RX - P_N

Link margin (dB) = SNR - Required SNR

The model validates its input parameters and returns wavelength, path loss, EIRP, received power, noise power, SNR, and link margin.

## 4.4 IQ channel model

The channel model processes a one-dimensional array of complex baseband samples. It supports the following configurable effects:

### Attenuation

The voltage amplitude scaling factor is:

A = 10^(-attenuation_dB / 20)

### Doppler and phase offset

The input samples are rotated by a complex exponential:

y(t) = x(t) × exp(j(2πf_Dt + φ))

where f_D is Doppler frequency and φ is the phase offset in radians.

### Additive white Gaussian noise

Complex Gaussian noise is generated from the configured SNR and signal power. A configurable random seed supports repeatable test results.

### Multipath reflection

An optional delayed copy of the input signal is added with configurable reflection gain, sample delay, and phase.

### ADC clipping and quantisation

The optional ADC model clips the in-phase and quadrature components to the configured full-scale range and quantises them using the selected bit resolution.

The model reports clipping counts, clipping percentage, and quantisation step size.

## 4.5 RF integration

The channel integration module derives an attenuation value from the transmitter power and calculated received power. It then applies the configured IQ impairments to the complex sample array.

## 4.6 Dashboard

The Streamlit dashboard provides controls for link-budget parameters and channel impairments. It displays calculated RF quantities, IQ measurements, waveform plots, a constellation view, and ADC diagnostics.

The dashboard uses an unmodulated complex baseband test waveform. The separate BPSK and Gray-coded QPSK symbol-mapping utilities are not integrated into this dashboard processing path.

## 4.7 Model assumptions and boundaries

- Propagation loss is calculated using a free-space model.
- The IQ model is a software simulation, not a physical RF channel.
- No measured antenna patterns, atmospheric propagation data, or hardware calibration are included.
- No physical attenuator, channel emulator, or hardware-in-the-loop equipment is controlled.
- Results should be interpreted as model outputs under the selected assumptions, not as measured link performance.
