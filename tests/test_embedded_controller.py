
from embedded_controller import EPSController


def test_normal_sunlight_mode():
    controller = EPSController()

    loads, mode = controller.step(
        80.0, False,
        {"obc": 8.0, "adcs": 10.0, "communications": 18.0, "payload": 22.0, "thermal": 0.0},
        28.0
    )

    assert mode == "SUNLIGHT"
    assert sum(loads.values()) == 58.0


def test_low_power_sheds_nonessential_loads():
    controller = EPSController()

    loads, mode = controller.step(
        30.0, True,
        {"obc": 8.0, "adcs": 10.0, "communications": 18.0, "payload": 22.0, "thermal": 5.0},
        28.0
    )

    assert mode == "LOW_POWER"
    assert loads["payload"] == 0.0
    assert loads["communications"] == 0.0
    assert loads["obc"] == 8.0


def test_safe_mode_sheds_payload_and_adcs():
    controller = EPSController()

    loads, mode = controller.step(
        20.0, True,
        {"obc": 8.0, "adcs": 10.0, "communications": 18.0, "payload": 22.0, "thermal": 5.0},
        28.0
    )

    assert mode == "SAFE_MODE"
    assert loads["obc"] == 8.0
    assert loads["payload"] == 0.0
    assert loads["adcs"] == 0.0


def test_overcurrent_trips_only_affected_channel():
    controller = EPSController()

    loads, mode = controller.step(
        80.0, False,
        {"obc": 8.0, "adcs": 10.0, "communications": 18.0, "payload": 22.0, "thermal": 0.0},
        28.0,
        "PAYLOAD_OVERCURRENT"
    )

    assert loads["payload"] == 0.0
    assert loads["obc"] == 8.0
    assert "payload" in controller.pcdu.tripped_channels
    assert len(controller.pcdu.fault_log) == 1


def test_pcdu_trip_is_latched():
    controller = EPSController()

    loads = {
        "obc": 8.0,
        "adcs": 10.0,
        "communications": 18.0,
        "payload": 22.0,
        "thermal": 0.0
    }

    controller.step(80.0, False, loads, 28.0, "PAYLOAD_OVERCURRENT")
    loads, _ = controller.step(80.0, False, loads, 28.0)

    assert loads["payload"] == 0.0
