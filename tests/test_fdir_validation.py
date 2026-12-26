import pytest

from eps_model import MissionConfig, simulate_mission


SENSOR_FAULTS = [
    "VOLTAGE_SENSOR_BIAS",
    "CURRENT_SENSOR_BIAS",
    "TEMPERATURE_SENSOR_BIAS",
    "SOC_SENSOR_BIAS",
]


def test_nominal_mission_has_no_sensor_faults():
    results, summary = simulate_mission(MissionConfig(fault_injection="NONE"))
    assert summary["sensor_fault_count"] == 0
    assert not (results["eps_mode"] == "SAFE_MODE").any()
    assert (results["sensor_faults"] == "").all()


@pytest.mark.parametrize("fault", SENSOR_FAULTS)
def test_sensor_fault_is_detected_and_enters_safe_mode(fault):
    results, summary = simulate_mission(MissionConfig(fault_injection=fault))
    assert summary["sensor_fault_count"] > 0
    assert (results["eps_mode"] == "SAFE_MODE").any()
    assert results["sensor_faults"].str.len().gt(0).any()


@pytest.mark.parametrize("fault", SENSOR_FAULTS)
def test_sensor_fault_sheds_payload_and_communications(fault):
    results, _ = simulate_mission(MissionConfig(fault_injection=fault))
    safe_rows = results[results["eps_mode"] == "SAFE_MODE"]
    assert not safe_rows.empty
    assert (safe_rows["payload_w"] == 0.0).all()
    assert (safe_rows["communications_w"] == 0.0).all()


def test_fault_isolation_reports_the_injected_sensor():
    for fault, channel in [
        ("VOLTAGE_SENSOR_BIAS", "VOLTAGE"),
        ("CURRENT_SENSOR_BIAS", "CURRENT"),
        ("TEMPERATURE_SENSOR_BIAS", "TEMPERATURE"),
        ("SOC_SENSOR_BIAS", "SOC"),
    ]:
        results, summary = simulate_mission(MissionConfig(fault_injection=fault))
        assert channel.lower() in summary["sensor_fault_channels"].split(",")
        assert results["sensor_faults"].str.contains(channel).any()
