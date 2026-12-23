"""InfluxDB storage for validated telemetry packets."""

import os

from dotenv import load_dotenv

from influxdb_client import InfluxDBClient, Point, WriteOptions
from influxdb_client.client.write_api import SYNCHRONOUS

from launcher_x.telemetry.models import TelemetryPacket
from launcher_x.telemetry.quality import QualityStatus


load_dotenv()


class TelemetryStore:
    def __init__(self):
        self.url = os.getenv("INFLUXDB_URL", "http://localhost:8086")
        self.token = os.getenv("INFLUXDB_TOKEN")
        self.org = os.getenv("INFLUXDB_ORG", "latitude-lab")
        self.bucket = os.getenv("INFLUXDB_BUCKET", "telemetry")

        if not self.token:
            raise RuntimeError(
                "INFLUXDB_TOKEN is missing. Configure it in the project .env file."
            )

        self.client = InfluxDBClient(
            url=self.url,
            token=self.token,
            org=self.org,
        )
        self.write_api = self.client.write_api(
            write_options=SYNCHRONOUS
        )

    def write(
        self,
        packet: TelemetryPacket,
        quality: QualityStatus,
    ) -> None:
        point = (
            Point("telemetry")
            .tag("vehicle_id", packet.vehicle_id)
            .tag("flight_state", packet.flight_state)
            .tag("quality", quality.value)
            .field("sequence", packet.sequence)
            .field("altitude_m", packet.altitude_m)
            .field("velocity_mps", packet.velocity_mps)
            .field("battery_voltage_v", packet.battery_voltage_v)
            .field("temperature_c", packet.temperature_c)
            .field("latitude_deg", packet.latitude_deg)
            .field("longitude_deg", packet.longitude_deg)
            .time(packet.timestamp)
        )

        self.write_api.write(
            bucket=self.bucket,
            org=self.org,
            record=point,
        )


    def write_health(
        self,
        vehicle_id: str,
        status: str,
        age_seconds: float | None,
    ) -> None:
        """Persist a telemetry stream health transition."""
        state_codes = {
            "NO_DATA": 0,
            "HEALTHY": 1,
            "STALE": 2,
        }

        if status not in state_codes:
            raise ValueError(f"Unknown telemetry health status: {status}")

        point = (
            Point("telemetry_health")
            .tag("vehicle_id", vehicle_id)
            .tag("status", status)
            .field("state_code", state_codes[status])
        )

        if age_seconds is not None:
            point = point.field("packet_age_s", float(age_seconds))

        self.write_api.write(
            bucket=self.bucket,
            org=self.org,
            record=point,
        )

    def write_alarm(self, event: dict) -> None:
        """Persist a telemetry alarm activation or recovery event."""

        from datetime import datetime

        point = (
            Point("telemetry_alarm")
            .tag("vehicle_id", event["vehicle_id"])
            .tag("alarm", event["alarm"])
            .tag("state", event["state"])
        )

        value = event.get("value")
        threshold = event.get("threshold")

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            point = point.field("value_numeric", float(value))
        elif value is not None:
            point = point.field("value_text", str(value))

        if isinstance(threshold, (int, float)) and not isinstance(threshold, bool):
            point = point.field("threshold_numeric", float(threshold))
        elif threshold is not None:
            point = point.field("threshold_text", str(threshold))

        timestamp = datetime.fromisoformat(event["timestamp"])
        point = point.time(timestamp)

        self.write_api.write(
            bucket=self.bucket,
            org=self.org,
            record=point,
        )

    def close(self) -> None:
        self.client.close()
