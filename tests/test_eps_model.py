
import pytest
from eps_model import MissionConfig, calculate_orbit, simulate_mission


def test_reference_orbit_period():
    config = MissionConfig()
    period, _ = calculate_orbit(config)
    assert 95.0 < period / 60.0 < 96.0


def test_reference_eclipse_duration():
    config = MissionConfig(beta_angle_deg=0.0)
    _, eclipse = calculate_orbit(config)
    assert 35.0 < eclipse / 60.0 < 36.5


def test_no_eclipse_at_high_beta():
    config = MissionConfig(beta_angle_deg=75.0)
    _, eclipse = calculate_orbit(config)
    assert eclipse == 0.0


def test_soc_remains_within_limits():
    config = MissionConfig()
    results, _ = simulate_mission(config)
    assert results["battery_soc_percent"].min() >= config.minimum_soc_percent
    assert results["battery_soc_percent"].max() <= config.maximum_soc_percent


def test_power_balance_closes():
    config = MissionConfig()
    results, summary = simulate_mission(config)
    assert summary["maximum_power_balance_error_w"] < 1e-8


def test_nominal_mission_has_no_unserved_load():
    config = MissionConfig()
    _, summary = simulate_mission(config)
    assert summary["unserved_energy_wh"] < 1e-8


def test_solar_degradation_reduces_generation():
    healthy = MissionConfig(solar_degradation=1.0)
    degraded = MissionConfig(solar_degradation=0.8)

    healthy_results, _ = simulate_mission(healthy)
    degraded_results, _ = simulate_mission(degraded)

    assert (
        degraded_results["solar_array_power_w"].max()
        < healthy_results["solar_array_power_w"].max()
    )


def test_invalid_time_step_is_rejected():
    config = MissionConfig(time_step_s=0.0)

    with pytest.raises(ValueError):
        simulate_mission(config)


def test_invalid_initial_soc_is_rejected():
    config = MissionConfig(initial_soc_percent=110.0)

    with pytest.raises(ValueError):
        simulate_mission(config)
