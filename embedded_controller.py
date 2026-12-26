import random


class VirtualSensorSuite:
    def __init__(self, adc_bits=12, seed=42):
        if adc_bits < 8:
            raise ValueError("ADC resolution must be at least 8 bits.")
        self.adc_max = (1 << adc_bits) - 1
        self.rng = random.Random(seed)
        self.channels = {
            "voltage": (0.0, 40.0, 0.02),
            "current": (-6.0, 6.0, 0.01),
            "temperature": (-20.0, 100.0, 0.10),
            "soc": (0.0, 100.0, 0.05)
        }

    def _sample(self, name, true_value):
        low, high, noise_sigma = self.channels[name]
        noisy_value = true_value + self.rng.gauss(0.0, noise_sigma)
        bounded_value = min(high, max(low, noisy_value))
        adc_count = round((bounded_value - low) / (high - low) * self.adc_max)
        measured_value = low + adc_count / self.adc_max * (high - low)
        return measured_value, adc_count

    def read(self, voltage_v, current_a, temperature_c, soc_percent, fault_injection="NONE"):
        values = {
            "voltage": voltage_v,
            "current": current_a,
            "temperature": temperature_c,
            "soc": soc_percent
        }
        fault_map = {
            "VOLTAGE_SENSOR_BIAS": ("voltage", 10.0),
            "CURRENT_SENSOR_BIAS": ("current", 8.0),
            "TEMPERATURE_SENSOR_BIAS": ("temperature", 50.0),
            "SOC_SENSOR_BIAS": ("soc", 20.0)
        }
        if fault_injection in fault_map:
            channel, bias = fault_map[fault_injection]
            values[channel] += bias

        measurements = {}
        for name, true_value in values.items():
            measured, adc_count = self._sample(name, true_value)
            measurements[f"{name}_measured"] = measured
            measurements[f"{name}_adc_count"] = adc_count
        return measurements


class FDIRMonitor:
    def __init__(self):
        self.limits = {
            "voltage": (18.0, 32.0),
            "current": (-5.5, 5.5),
            "temperature": (-10.0, 70.0),
            "soc": (0.0, 100.0)
        }
        self.last_valid = {}
        self.fault_log = []

    def evaluate(self, readings, time_s):
        safe_readings = dict(readings)
        detected = []

        for channel, (low, high) in self.limits.items():
            key = f"{channel}_measured"
            value = readings[key]
            adc_saturated = (
                channel == "soc" and readings["soc_adc_count"] >= 4094
            )
            if not low <= value <= high or adc_saturated:
                detected.append(channel.upper())
                if channel in self.last_valid:
                    safe_readings[key] = self.last_valid[channel]
                else:
                    safe_readings[key] = min(high, max(low, value))
                self.fault_log.append({
                    "time_s": time_s,
                    "sensor": channel,
                    "measured_value": value,
                    "fault": "ADC_SATURATION" if adc_saturated else "OUT_OF_RANGE",
                    "action": "LAST_VALID_VALUE_OR_LIMIT"
                })
            else:
                self.last_valid[channel] = value

        return safe_readings, detected


class PCDU:
    def __init__(self):
        self.current_limits_a = {
            "obc": 0.50,
            "adcs": 0.50,
            "communications": 0.80,
            "payload": 1.00,
            "thermal": 0.30
        }
        self.tripped_channels = set()
        self.fault_log = []

    def distribute(self, loads, bus_voltage_v, fault_injection="NONE"):
        active_loads = dict(loads)

        for channel, power_w in loads.items():
            current_a = power_w / max(bus_voltage_v, 1e-6)

            if fault_injection == "PAYLOAD_OVERCURRENT" and channel == "payload":
                current_a += 0.5

            if current_a > self.current_limits_a[channel]:
                if channel not in self.tripped_channels:
                    self.tripped_channels.add(channel)
                    self.fault_log.append({
                        "channel": channel,
                        "measured_current_a": current_a,
                        "current_limit_a": self.current_limits_a[channel],
                        "fault": "OVERCURRENT",
                        "action": "CHANNEL_TRIPPED"
                    })

        for channel in self.tripped_channels:
            active_loads[channel] = 0.0

        return active_loads


class EPSController:
    def __init__(self):
        self.pcdu = PCDU()
        self.mode = "INITIALIZATION"
        self.fdir_faults = []

    def step(self, soc_percent, eclipse, requested_loads, bus_voltage_v, fault_injection="NONE", sensor_faults=None):
        commanded_loads = dict(requested_loads)
        sensor_faults = sensor_faults or []
        self.fdir_faults = list(sensor_faults)

        if sensor_faults:
            self.mode = "SAFE_MODE"
            commanded_loads["communications"] = 0.0
            commanded_loads["payload"] = 0.0
        elif soc_percent <= 25.0:
            self.mode = "SAFE_MODE"
            commanded_loads["communications"] = 0.0
            commanded_loads["payload"] = 0.0
            commanded_loads["adcs"] = 0.0
        elif soc_percent <= 35.0:
            self.mode = "LOW_POWER"
            commanded_loads["communications"] = 0.0
            commanded_loads["payload"] = 0.0
        elif eclipse:
            self.mode = "ECLIPSE"
        else:
            self.mode = "SUNLIGHT"

        distributed_loads = self.pcdu.distribute(
            commanded_loads,
            bus_voltage_v,
            fault_injection
        )
        return distributed_loads, self.mode
