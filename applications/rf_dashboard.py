"""Interactive RF link-budget and IQ channel dashboard."""

import sys
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from launcher_x.rf.link_budget import calculate_link_budget
from launcher_x.rf.channel_model import simulate_link
from launcher_x.rf.iq_channel import apply_channel, IQChannelConfig


st.set_page_config(
    page_title="LAUNCHER-X | RF Simulator",
    page_icon="📡",
    layout="wide",
)

st.title("📡 LAUNCHER-X | RF Link Simulator")
st.caption("Ground-station RF link budget and IQ channel impairment simulation")

st.sidebar.header("RF Configuration")

frequency = st.sidebar.number_input(
    "Frequency (MHz)", 100.0, 10000.0, 2200.0
)
distance = st.sidebar.number_input(
    "Distance (km)", 1.0, 1000.0, 100.0
)
tx_power = st.sidebar.number_input(
    "Transmit power (dBm)", 0.0, 60.0, 30.0
)
tx_gain = st.sidebar.number_input(
    "Transmit antenna gain (dBi)", 0.0, 40.0, 10.0
)
rx_gain = st.sidebar.number_input(
    "Receive antenna gain (dBi)", 0.0, 40.0, 5.0
)
bandwidth = st.sidebar.number_input(
    "Bandwidth (Hz)", 1000.0, 100000000.0, 1000000.0
)
noise_figure = st.sidebar.number_input(
    "Receiver noise figure (dB)", 0.0, 20.0, 3.0
)
required_snr = st.sidebar.number_input(
    "Required SNR (dB)", 0.0, 40.0, 10.0
)

st.sidebar.divider()
st.sidebar.header("IQ Channel")

doppler = st.sidebar.number_input(
    "Doppler shift (Hz)", -100000.0, 100000.0, 1000.0
)
phase = st.sidebar.slider(
    "Phase offset (degrees)", -180.0, 180.0, 0.0
)

st.sidebar.divider()
st.sidebar.header("Multipath Configuration")

multipath_enabled = st.sidebar.checkbox(
    "Enable multipath propagation",
    value=False,
)
reflection_gain = st.sidebar.slider(
    "Reflection gain",
    min_value=0.0,
    max_value=1.0,
    value=0.35,
    step=0.05,
)
reflection_delay = st.sidebar.number_input(
    "Reflection delay (samples)",
    min_value=0,
    max_value=1000,
    value=5,
    step=1,
)
reflection_phase = st.sidebar.slider(
    "Reflection phase (degrees)",
    min_value=-180.0,
    max_value=180.0,
    value=90.0,
)

st.sidebar.divider()
st.sidebar.header("ADC Configuration")

adc_enabled = st.sidebar.checkbox(
    "Enable ADC clipping and quantization",
    value=False,
)
adc_bits = st.sidebar.slider(
    "ADC resolution (bits)",
    min_value=4,
    max_value=16,
    value=12,
)
adc_full_scale = st.sidebar.number_input(
    "ADC full-scale amplitude",
    min_value=0.000000001,
    max_value=10.0,
    value=0.0000001,
    step=0.00000001,
    format="%.9f",
)

adc_test_mode = st.sidebar.checkbox(
    "ADC Stress Test Mode",
    value=False,
    help="Tests ADC saturation independently of RF path attenuation.",
)

adc_test_amplitude = st.sidebar.number_input(
    "ADC test signal amplitude",
    min_value=0.01,
    max_value=10.0,
    value=1.0,
    step=0.1,
)

sample_rate = st.sidebar.number_input(
    "Sample rate (Hz)", 10000.0, 10000000.0, 100000.0
)

budget = calculate_link_budget(
    frequency_mhz=frequency,
    distance_km=distance,
    tx_power_dbm=tx_power,
    tx_gain_dbi=tx_gain,
    rx_gain_dbi=rx_gain,
    tx_loss_db=2.0,
    rx_loss_db=1.0,
    bandwidth_hz=bandwidth,
    noise_figure_db=noise_figure,
    required_snr_db=required_snr,
)

if adc_test_mode:
    # Isolated ADC test: no RF path attenuation.
    samples = np.full(
        4096,
        adc_test_amplitude * (1.0 + 1.0j),
        dtype=complex,
    )

    result = apply_channel(
        samples,
        IQChannelConfig(
            snr_db=60.0,
            sample_rate_hz=sample_rate,
            doppler_hz=doppler,
            phase_offset_deg=phase,
            adc_enabled=(adc_enabled or adc_test_mode),
            adc_bits=adc_bits,
            adc_full_scale=adc_full_scale,
            seed=42,
        ),
    )
else:
    # Generate a complex baseband test waveform.
    sample_indices = np.arange(4096)
    signal_frequency = 5000.0

    samples = np.exp(
        1j * 2.0 * np.pi * signal_frequency
        * sample_indices / sample_rate
    )

    result = simulate_link(
        samples,
        budget,
        tx_power_dbm=tx_power,
        sample_rate_hz=sample_rate,
        doppler_hz=doppler,
        phase_offset_deg=phase,
        multipath_enabled=multipath_enabled,
        reflection_gain=reflection_gain,
        reflection_delay_samples=reflection_delay,
        reflection_phase_deg=reflection_phase,
        adc_enabled=(adc_enabled or adc_test_mode),
        adc_bits=adc_bits,
        adc_full_scale=adc_full_scale,
    )

st.subheader("RF Link Budget")

columns = st.columns(4)

metrics = [
    ("FSPL", f"{budget.fspl_db:.2f} dB"),
    ("EIRP", f"{budget.eirp_dbm:.2f} dBm"),
    ("Received Power", f"{budget.received_power_dbm:.2f} dBm"),
    ("Noise Power", f"{budget.noise_power_dbm:.2f} dBm"),
]

for column, (label, value) in zip(columns, metrics):
    column.metric(label, value)

columns = st.columns(3)

columns[0].metric("Calculated SNR", f"{budget.snr_db:.2f} dB")
columns[1].metric("Link Margin", f"{budget.link_margin_db:.2f} dB")
columns[2].metric("Measured IQ SNR", f"{result.measured_snr_db:.2f} dB")

if budget.link_margin_db >= 0:
    st.success("LINK STATUS: Positive link margin")
else:
    st.error("LINK STATUS: Negative link margin")

adc_active = adc_enabled or adc_test_mode

if adc_active:
    st.divider()
    st.subheader("ADC Diagnostics")

    adc_columns = st.columns(4)

    adc_columns[0].metric(
        "Clipped I samples",
        f"{result.clipped_i_samples}",
    )
    adc_columns[1].metric(
        "Clipped Q samples",
        f"{result.clipped_q_samples}",
    )
    adc_columns[2].metric(
        "Total clipping",
        f"{result.clipping_percentage:.2f}%",
    )
    adc_columns[3].metric(
        "Quantization step",
        f"{result.adc_step_size:.8f}",
    )

    if result.clipping_percentage > 0:
        st.warning("ADC clipping detected: signal exceeds the ADC input range.")
    else:
        st.success("No ADC clipping detected.")

# IQ waveform visualisation with independent amplitude scales
st.divider()
st.subheader("IQ Signal Visualisation")

tx = result.transmitted
rx = result.received
sample_indices = np.arange(len(tx))

i_col, q_col = st.columns(2)

with i_col:
    st.markdown("#### In-phase (I) Component")

    tx_i_figure = go.Figure()
    tx_i_figure.add_trace(go.Scatter(
        x=sample_indices,
        y=tx.real,
        mode="lines",
        name="Transmitted I",
    ))
    tx_i_figure.update_layout(
        title="Transmitted I",
        xaxis_title="Sample",
        yaxis_title="Amplitude",
        height=300,
        template="plotly_white",
    )
    st.plotly_chart(tx_i_figure, use_container_width=True)

    rx_i_figure = go.Figure()
    rx_i_figure.add_trace(go.Scatter(
        x=sample_indices,
        y=rx.real,
        mode="lines",
        name="Received I",
    ))
    rx_i_figure.update_layout(
        title="Received I — independent scale",
        xaxis_title="Sample",
        yaxis_title="Amplitude",
        height=300,
        template="plotly_white",
    )
    st.plotly_chart(rx_i_figure, use_container_width=True)

with q_col:
    st.markdown("#### Quadrature (Q) Component")

    tx_q_figure = go.Figure()
    tx_q_figure.add_trace(go.Scatter(
        x=sample_indices,
        y=tx.imag,
        mode="lines",
        name="Transmitted Q",
    ))
    tx_q_figure.update_layout(
        title="Transmitted Q",
        xaxis_title="Sample",
        yaxis_title="Amplitude",
        height=300,
        template="plotly_white",
    )
    st.plotly_chart(tx_q_figure, use_container_width=True)

    rx_q_figure = go.Figure()
    rx_q_figure.add_trace(go.Scatter(
        x=sample_indices,
        y=rx.imag,
        mode="lines",
        name="Received Q",
    ))
    rx_q_figure.update_layout(
        title="Received Q — independent scale",
        xaxis_title="Sample",
        yaxis_title="Amplitude",
        height=300,
        template="plotly_white",
    )
    st.plotly_chart(rx_q_figure, use_container_width=True)

st.caption(
    "Transmitted and received signals use independent amplitude scales. "
    "Compare their displayed scales before interpreting attenuation."
)

# Received IQ constellation
st.divider()
st.subheader("Received IQ Constellation")

constellation_samples = result.received

# Limit plotted points for responsive visualisation.
plot_count = min(1500, len(constellation_samples))
plot_indices = np.linspace(
    0, len(constellation_samples) - 1,
    plot_count,
    dtype=int,
)
plot_samples = constellation_samples[plot_indices]

constellation_figure = go.Figure()

constellation_figure.add_trace(go.Scattergl(
    x=plot_samples.real,
    y=plot_samples.imag,
    mode="markers",
    name="Received IQ samples",
    marker=dict(
        size=5,
        opacity=0.65,
    ),
))

constellation_figure.update_layout(
    title="Received Baseband IQ Sample Distribution",
    xaxis_title="In-phase (I)",
    yaxis_title="Quadrature (Q)",
    height=550,
    template="plotly_white",
    showlegend=True,
)

constellation_figure.update_xaxes(
    zeroline=True,
    zerolinecolor="gray",
)
constellation_figure.update_yaxes(
    zeroline=True,
    zerolinecolor="gray",
    scaleanchor="x",
    scaleratio=1,
)

st.plotly_chart(
    constellation_figure,
    use_container_width=True,
)

st.caption(
    "Each point represents a received complex IQ sample. "
    "This is an unmodulated complex test waveform, not a QPSK decoder."
)

# Link margin versus distance
maximum_distance_km = distance * (
    10 ** (budget.link_margin_db / 20)
)

st.divider()
st.subheader("Link Margin vs Distance")

distance_values = np.linspace(1.0, 1000.0, 500)

margin_values = (
    budget.link_margin_db
    - 20.0 * np.log10(distance_values / distance)
)

margin_figure = go.Figure()

margin_figure.add_trace(go.Scatter(
    x=distance_values,
    y=margin_values,
    mode="lines",
    name="Link margin",
))

margin_figure.add_hline(
    y=0,
    line_dash="dash",
    line_color="red",
    annotation_text="Zero-margin threshold",
)

margin_figure.add_trace(go.Scatter(
    x=[distance],
    y=[budget.link_margin_db],
    mode="markers",
    marker=dict(size=11, symbol="circle"),
    name="Current operating point",
))

margin_figure.add_trace(go.Scatter(
    x=[maximum_distance_km],
    y=[0],
    mode="markers",
    marker=dict(size=11, symbol="diamond"),
    name="Zero-margin distance",
))

margin_figure.update_layout(
    title="RF Link Margin vs Transmission Distance",
    xaxis_title="Distance (km)",
    yaxis_title="Link Margin (dB)",
    height=450,
    template="plotly_white",
    hovermode="x unified",
)

st.plotly_chart(margin_figure, use_container_width=True)

st.caption(
    "Free-space model only. Antenna and cable losses are fixed assumptions; "
    "this is a simulation, not a measured flight-link range."
)

st.caption(
    "LAUNCHER-X | Simulated RF environment. "
    "Fixed antenna and cable losses are model assumptions."
)
