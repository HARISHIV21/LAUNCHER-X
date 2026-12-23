"""Tests for the launcher telemetry simulator."""

from launcher_x.telemetry.simulator import LauncherSimulator


def test_simulator_generates_valid_packet():
    simulator = LauncherSimulator()
    packet = simulator.generate_packet()

    assert packet.vehicle_id == "LX-001"
    assert packet.sequence == 0
    assert packet.battery_voltage_v > 0


def test_sequence_increments():
    simulator = LauncherSimulator()

    first = simulator.generate_packet()
    second = simulator.generate_packet()

    assert first.sequence == 0
    assert second.sequence == 1


def test_simulation_progresses_through_flight_states():
    simulator = LauncherSimulator()

    states = []
    for _ in range(80):
        states.append(simulator.generate_packet().flight_state)

    assert "PAD" in states
    assert "ASCENT" in states
    assert "COAST" in states
    assert "DESCENT" in states
    assert "LANDED" in states


def test_same_seed_produces_same_measurements():
    first = LauncherSimulator(seed=123)
    second = LauncherSimulator(seed=123)

    packet_a = first.generate_packet()
    packet_b = second.generate_packet()

    assert packet_a.altitude_m == packet_b.altitude_m
    assert packet_a.temperature_c == packet_b.temperature_c

def test_simulator_can_start_from_custom_sequence():
    simulator = LauncherSimulator(start_sequence=10)

    first = simulator.generate_packet()
    second = simulator.generate_packet()

    assert first.sequence == 10
    assert second.sequence == 11


def test_simulator_rejects_negative_start_sequence():
    import pytest

    with pytest.raises(ValueError):
        LauncherSimulator(start_sequence=-1)


def test_pad_vehicle_has_zero_altitude_and_velocity():
    simulator = LauncherSimulator()

    for _ in range(5):
        packet = simulator.generate_packet()
        assert packet.flight_state == "PAD"
        assert packet.altitude_m == 0.0
        assert packet.velocity_mps == 0.0


def test_landed_vehicle_has_zero_altitude_and_velocity():
    simulator = LauncherSimulator()
    simulator.elapsed = 75.0

    for _ in range(5):
        packet = simulator.generate_packet()
        assert packet.flight_state == "LANDED"
        assert packet.altitude_m == 0.0
        assert packet.velocity_mps == 0.0
