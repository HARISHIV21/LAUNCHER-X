"""Transition-based telemetry alarm management."""

from datetime import datetime, timezone


class TelemetryAlarmManager:
    """Generate alarm events only when an alarm changes state."""

    def __init__(
        self,
        low_battery_threshold_v: float = 21.0,
        high_temperature_threshold_c: float = 70.0,
    ):
        if low_battery_threshold_v <= 0:
            raise ValueError("Battery threshold must be positive")

        if high_temperature_threshold_c <= 0:
            raise ValueError("Temperature threshold must be positive")

        self.low_battery_threshold_v = low_battery_threshold_v
        self.high_temperature_threshold_c = high_temperature_threshold_c
        self.active_alarms = set()

    def _transition(self, vehicle_id, alarm_name, triggered, value, threshold):
        key = (vehicle_id, alarm_name)
        currently_active = key in self.active_alarms

        if triggered == currently_active:
            return None

        if triggered:
            self.active_alarms.add(key)
            state = "ACTIVE"
        else:
            self.active_alarms.remove(key)
            state = "CLEARED"

        return {
            "vehicle_id": vehicle_id,
            "alarm": alarm_name,
            "state": state,
            "value": value,
            "threshold": threshold,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def evaluate(
        self,
        vehicle_id,
        telemetry_status,
        battery_voltage_v=None,
        temperature_c=None,
    ):
        events = []

        stale_event = self._transition(
            vehicle_id=vehicle_id,
            alarm_name="STALE_TELEMETRY",
            triggered=(telemetry_status == "STALE"),
            value=telemetry_status,
            threshold="HEALTHY",
        )

        if stale_event:
            events.append(stale_event)

        # Do not evaluate old sensor values when telemetry is not healthy.
        if telemetry_status == "HEALTHY":
            if battery_voltage_v is not None:
                battery_event = self._transition(
                    vehicle_id=vehicle_id,
                    alarm_name="LOW_BATTERY",
                    triggered=(
                        battery_voltage_v < self.low_battery_threshold_v
                    ),
                    value=battery_voltage_v,
                    threshold=self.low_battery_threshold_v,
                )
                if battery_event:
                    events.append(battery_event)

            if temperature_c is not None:
                temperature_event = self._transition(
                    vehicle_id=vehicle_id,
                    alarm_name="HIGH_TEMPERATURE",
                    triggered=(
                        temperature_c > self.high_temperature_threshold_c
                    ),
                    value=temperature_c,
                    threshold=self.high_temperature_threshold_c,
                )
                if temperature_event:
                    events.append(temperature_event)

        return events
