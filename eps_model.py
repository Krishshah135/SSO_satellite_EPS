
from dataclasses import dataclass
from math import acos, asin, cos, pi, radians, sin, sqrt
import numpy as np
import pandas as pd
from embedded_controller import EPSController, VirtualSensorSuite, FDIRMonitor


class BatteryModel:
    def __init__(self, capacity_ah, nominal_voltage, initial_soc, min_soc, max_soc):
        if capacity_ah <= 0 or nominal_voltage <= 0:
            raise ValueError("Battery capacity and nominal voltage must be positive.")
        if not 0 <= min_soc <= initial_soc <= max_soc <= 100:
            raise ValueError("SOC limits must satisfy 0 <= min <= initial <= max <= 100.")
        self.initial_capacity_ah = capacity_ah
        self.nominal_voltage = nominal_voltage
        self.soc = initial_soc
        self.min_soc = min_soc
        self.max_soc = max_soc
        self.resistance_ohm = 0.08
        self.temperature_c = 25.0
        self.ambient_temperature_c = 20.0
        self.thermal_capacity_j_k = 1800.0
        self.thermal_resistance_k_w = 3.0
        self.charge_efficiency = 0.95
        self.discharge_efficiency = 0.95
        self.max_charge_current_a = 3.0
        self.max_discharge_current_a = 5.0
        self.soh = 100.0
        self.terminal_voltage_v = nominal_voltage
        self.current_a = 0.0

    @property
    def available_capacity_ah(self):
        return self.initial_capacity_ah * self.soh / 100.0

    def open_circuit_voltage(self):
        return self.nominal_voltage * (0.90 + 0.10 * self.soc / 100.0)

    def step(self, requested_power_w, dt_s, eclipse=False):
        if dt_s <= 0:
            raise ValueError("Time step must be positive.")

        voc = max(self.open_circuit_voltage(), 1.0)
        capacity = max(self.available_capacity_ah, 0.01)
        resistance = max(self.resistance_ohm, 1e-9)

        if requested_power_w >= 0:
            discriminant = max(voc**2 - 4.0 * resistance * requested_power_w, 0.0)
            requested_current = (
                2.0 * requested_power_w / (voc + sqrt(discriminant))
                if requested_power_w > 0 else 0.0
            )
            soc_limit = (
                (self.soc - self.min_soc) / 100.0
                * capacity * 3600.0 / dt_s * self.discharge_efficiency
            )
            current = min(requested_current, self.max_discharge_current_a, max(0.0, soc_limit))
            terminal_voltage = max(voc - current * resistance, 0.0)
            actual_power = terminal_voltage * current
            self.soc -= current * dt_s / (3600.0 * capacity) * 100.0 / self.discharge_efficiency
            signed_current, signed_power = current, actual_power
        else:
            charge_power = abs(requested_power_w)
            requested_current = (
                2.0 * charge_power / (voc + sqrt(voc**2 + 4.0 * resistance * charge_power))
                if charge_power > 0 else 0.0
            )
            soc_limit = (
                (self.max_soc - self.soc) / 100.0
                * capacity * 3600.0 / dt_s / self.charge_efficiency
            )
            current = min(requested_current, self.max_charge_current_a, max(0.0, soc_limit))
            terminal_voltage = voc + current * resistance
            actual_power = terminal_voltage * current
            self.soc += current * dt_s / (3600.0 * capacity) * 100.0 * self.charge_efficiency
            signed_current, signed_power = -current, -actual_power

        self.soc = min(self.max_soc, max(self.min_soc, self.soc))
        heat_w = current**2 * resistance
        cooling_w = (self.temperature_c - self.ambient_temperature_c) / self.thermal_resistance_k_w
        self.temperature_c += (heat_w - cooling_w) * dt_s / self.thermal_capacity_j_k
        self.current_a = signed_current
        self.terminal_voltage_v = terminal_voltage

        return {
            "soc_percent": self.soc,
            "soh_percent": self.soh,
            "voltage_v": self.terminal_voltage_v,
            "current_a": self.current_a,
            "temperature_c": self.temperature_c,
            "actual_power_w": signed_power
        }


@dataclass
class MissionConfig:
    altitude_km: float = 550.0
    earth_radius_km: float = 6378.137
    gravitational_parameter_km3_s2: float = 398600.4418
    beta_angle_deg: float = 0.0
    solar_irradiance_w_m2: float = 1361.0
    solar_array_area_m2: float = 0.25
    solar_cell_efficiency: float = 0.30
    solar_system_derating: float = 0.85
    solar_incidence_factor: float = 0.90
    solar_degradation: float = 0.95
    cell_temperature_c: float = 45.0
    temperature_coefficient_per_c: float = -0.002
    reference_temperature_c: float = 28.0
    bus_voltage_v: float = 28.0
    battery_capacity_ah: float = 20.0
    battery_nominal_voltage_v: float = 28.0
    initial_soc_percent: float = 90.0
    minimum_soc_percent: float = 20.0
    maximum_soc_percent: float = 95.0
    charge_efficiency: float = 0.95
    discharge_efficiency: float = 0.95
    maximum_charge_power_w: float = 80.0
    maximum_discharge_power_w: float = 120.0
    time_step_s: float = 10.0
    number_of_orbits: int = 2
    fault_injection: str = "NONE"


def calculate_orbit(config):
    orbital_radius = config.earth_radius_km + config.altitude_km
    mean_motion = sqrt(config.gravitational_parameter_km3_s2 / orbital_radius**3)
    period_s = 2.0 * pi / mean_motion
    beta = abs(radians(config.beta_angle_deg))
    earth_ratio = config.earth_radius_km / orbital_radius

    if beta >= asin(earth_ratio):
        eclipse_duration_s = 0.0
    else:
        threshold = sqrt(1.0 - earth_ratio**2) / cos(beta)
        if threshold >= 1.0:
            eclipse_duration_s = 0.0
        else:
            eclipse_half_angle = acos(threshold)
            eclipse_duration_s = 2.0 * eclipse_half_angle / mean_motion

    return period_s, eclipse_duration_s


def calculate_loads(orbital_time_s, eclipse):
    obc_w = 8.0
    adcs_w = 10.0
    communications_w = 18.0 if 300.0 <= orbital_time_s < 900.0 else 0.0
    payload_w = 22.0 if 1200.0 <= orbital_time_s < 2100.0 else 0.0
    thermal_w = 5.0 if eclipse else 0.0

    return {
        "obc_w": obc_w,
        "adcs_w": adcs_w,
        "communications_w": communications_w,
        "payload_w": payload_w,
        "thermal_w": thermal_w
    }


def simulate_mission(config=None):
    if config is None:
        config = MissionConfig()

    if config.time_step_s <= 0 or config.number_of_orbits <= 0:
        raise ValueError("Time step and number of orbits must be positive.")

    if not 0 <= config.initial_soc_percent <= 100:
        raise ValueError("Initial SOC must be between 0 and 100 percent.")

    period_s, eclipse_duration_s = calculate_orbit(config)
    total_time_s = period_s * config.number_of_orbits
    time_s = np.arange(0.0, total_time_s, config.time_step_s)

    battery = BatteryModel(
        config.battery_capacity_ah,
        config.battery_nominal_voltage_v,
        config.initial_soc_percent,
        config.minimum_soc_percent,
        config.maximum_soc_percent
    )
    battery.charge_efficiency = config.charge_efficiency
    battery.discharge_efficiency = config.discharge_efficiency
    battery.max_charge_current_a = min(
        battery.max_charge_current_a,
        config.maximum_charge_power_w / config.battery_nominal_voltage_v
    )
    battery.max_discharge_current_a = min(
        battery.max_discharge_current_a,
        config.maximum_discharge_power_w / config.battery_nominal_voltage_v
    )

    temperature_factor = max(
        0.0,
        1.0 + config.temperature_coefficient_per_c *
        (config.cell_temperature_c - config.reference_temperature_c)
    )

    solar_power_at_normal_incidence_w = (
        config.solar_irradiance_w_m2
        * config.solar_array_area_m2
        * config.solar_cell_efficiency
        * config.solar_system_derating
        * config.solar_degradation
        * temperature_factor
        * config.solar_incidence_factor
    )

    records = []
    initial_battery_energy_wh = (
        battery.available_capacity_ah
        * config.battery_nominal_voltage_v
        * battery.soc / 100.0
    )
    controller = EPSController()
    sensors = VirtualSensorSuite(adc_bits=12, seed=42)
    fdir = FDIRMonitor()
    for current_time_s in time_s:
        orbital_phase_s = current_time_s % period_s
        distance_from_eclipse_center_s = abs(orbital_phase_s - period_s / 2.0)
        eclipse = distance_from_eclipse_center_s < eclipse_duration_s / 2.0

        solar_power_w = 0.0 if eclipse else solar_power_at_normal_incidence_w

        requested_loads = calculate_loads(orbital_phase_s, eclipse)
        control_sensor_readings = sensors.read(
            voltage_v=battery.terminal_voltage_v,
            current_a=battery.current_a,
            temperature_c=battery.temperature_c,
            soc_percent=battery.soc,
            fault_injection=config.fault_injection
        )
        control_sensor_readings, control_faults = fdir.evaluate(
            control_sensor_readings, current_time_s
        )

        loads, eps_mode = controller.step(
            soc_percent=control_sensor_readings["soc_measured"],
            eclipse=eclipse,
            requested_loads={
                "obc": requested_loads["obc_w"],
                "adcs": requested_loads["adcs_w"],
                "communications": requested_loads["communications_w"],
                "payload": requested_loads["payload_w"],
                "thermal": requested_loads["thermal_w"]
            },
            bus_voltage_v=config.bus_voltage_v,
            fault_injection=config.fault_injection,
            sensor_faults=control_faults
        )

        loads = {f"{name}_w": power for name, power in loads.items()}
        load_power_w = sum(loads.values())

        net_battery_request_w = load_power_w - solar_power_w
        battery_state = battery.step(net_battery_request_w, config.time_step_s)

        battery_discharge_w = max(0.0, battery_state["actual_power_w"])
        battery_charge_w = max(0.0, -battery_state["actual_power_w"])
        deficit_power_w = max(0.0, load_power_w - solar_power_w)
        surplus_power_w = max(0.0, solar_power_w - load_power_w)
        unserved_load_w = max(0.0, deficit_power_w - battery_discharge_w)
        curtailed_power_w = max(0.0, surplus_power_w - battery_charge_w)

        sensor_readings = sensors.read(
            voltage_v=battery_state["voltage_v"],
            current_a=battery_state["current_a"],
            temperature_c=battery_state["temperature_c"],
            soc_percent=battery_state["soc_percent"],
            fault_injection=config.fault_injection
        )
        sensor_readings, detected_sensor_faults = fdir.evaluate(
            sensor_readings, current_time_s
        )
        battery_energy_wh = (
            battery.available_capacity_ah
            * config.battery_nominal_voltage_v
            * battery.soc / 100.0
        )
        power_balance_error_w = (
            solar_power_w + battery_discharge_w
            - load_power_w - battery_charge_w
            - curtailed_power_w - unserved_load_w
        )

        records.append({
            "time_s": current_time_s,
            "orbit_phase_s": orbital_phase_s,
            "eclipse": eclipse,
            "solar_array_power_w": solar_power_w,
            **loads,
            "total_load_power_w": load_power_w,
            "battery_charge_power_w": battery_charge_w,
            "battery_discharge_power_w": battery_discharge_w,
            "battery_current_a": battery_state["current_a"],
            "battery_voltage_v": battery_state["voltage_v"],
            "battery_temperature_c": battery_state["temperature_c"],
            "battery_soh_percent": battery_state["soh_percent"],
            "battery_voltage_measured_v": sensor_readings["voltage_measured"],
            "battery_current_measured_a": sensor_readings["current_measured"],
            "battery_temperature_measured_c": sensor_readings["temperature_measured"],
            "battery_soc_measured_percent": sensor_readings["soc_measured"],
            "voltage_adc_count": sensor_readings["voltage_adc_count"],
            "current_adc_count": sensor_readings["current_adc_count"],
            "temperature_adc_count": sensor_readings["temperature_adc_count"],
            "soc_adc_count": sensor_readings["soc_adc_count"],
            "sensor_faults": ",".join(detected_sensor_faults),
            "fdir_mode": "SAFE_MODE" if detected_sensor_faults else "NOMINAL",
            "battery_energy_wh": battery_energy_wh,
            "battery_soc_percent": battery_state["soc_percent"],
            "bus_voltage_v": config.bus_voltage_v,
            "unserved_load_w": unserved_load_w,
            "curtailed_power_w": curtailed_power_w,
            "eps_mode": eps_mode,
            "pcdu_tripped_channels": ",".join(sorted(controller.pcdu.tripped_channels)),
            "power_balance_error_w": power_balance_error_w
        })

    results = pd.DataFrame(records)
    dt_hours = config.time_step_s / 3600.0

    final_battery_energy_wh = (
        battery.available_capacity_ah
        * config.battery_nominal_voltage_v
        * battery.soc / 100.0
    )

    summary = {
        "orbit_period_min": period_s / 60.0,
        "eclipse_duration_min": eclipse_duration_s / 60.0,
        "sunlight_duration_min": (period_s - eclipse_duration_s) / 60.0,
        "solar_generation_wh": results["solar_array_power_w"].sum() * dt_hours,
        "load_energy_wh": results["total_load_power_w"].sum() * dt_hours,
        "battery_initial_energy_wh": initial_battery_energy_wh,
        "battery_final_energy_wh": final_battery_energy_wh,
        "battery_energy_change_wh": final_battery_energy_wh - initial_battery_energy_wh,
        "minimum_soc_percent": results["battery_soc_percent"].min(),
        "maximum_soc_percent": results["battery_soc_percent"].max(),
        "final_battery_temperature_c": battery.temperature_c,
        "final_battery_soh_percent": battery.soh,
        "sensor_fault_count": len({
            (item["time_s"], item["sensor"])
            for item in fdir.fault_log
        }),
        "sensor_fault_channels": ",".join(sorted({item["sensor"] for item in fdir.fault_log})),
        "unserved_energy_wh": results["unserved_load_w"].sum() * dt_hours,
        "curtailed_energy_wh": results["curtailed_power_w"].sum() * dt_hours,
        "maximum_power_balance_error_w": results["power_balance_error_w"].abs().max()
    }

    return results, summary
