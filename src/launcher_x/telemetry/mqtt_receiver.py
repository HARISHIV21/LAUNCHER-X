"""MQTT receiver, telemetry validation and InfluxDB ingestion."""

import json
import logging
import signal
import threading
import time

import paho.mqtt.client as mqtt
from pydantic import ValidationError

from launcher_x.telemetry.influx_store import TelemetryStore
from launcher_x.telemetry.models import TelemetryPacket
from launcher_x.telemetry.alarms import TelemetryAlarmManager
from launcher_x.telemetry.quality import (
    SequenceTracker,
    QualityStatus,
    FreshnessMonitor,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

LOGGER = logging.getLogger("launcherx.receiver")

BROKER_HOST = "localhost"
BROKER_PORT = 1883
TOPIC = "launcher/telemetry"
EXPECTED_VEHICLE = "LX-001"


class TelemetryReceiver:
    def __init__(self, store):
        self.store = store
        self.tracker = SequenceTracker(late_after_seconds=5.0)
        self.freshness = FreshnessMonitor(stale_after_seconds=3.0)
        self.alarms = TelemetryAlarmManager()

        self.received = 0
        self.stored = 0
        self.invalid = 0
        self.duplicates = 0
        self.out_of_order = 0
        self.late = 0

    def process_payload(self, payload: bytes) -> None:
        self.received += 1

        try:
            raw = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            self.invalid += 1
            LOGGER.warning("Rejected malformed JSON: %s", exc)
            return

        try:
            packet = TelemetryPacket.model_validate(raw)
        except ValidationError as exc:
            self.invalid += 1
            LOGGER.warning("Rejected invalid telemetry packet: %s", exc)
            return

        quality = self.tracker.classify(
            vehicle_id=packet.vehicle_id,
            sequence=packet.sequence,
            event_timestamp=packet.timestamp,
        )

        if quality.status == QualityStatus.DUPLICATE:
            self.duplicates += 1
            LOGGER.warning(
                "Duplicate packet: vehicle=%s sequence=%d",
                packet.vehicle_id,
                packet.sequence,
            )
            return

        if quality.status == QualityStatus.OUT_OF_ORDER:
            self.out_of_order += 1
            LOGGER.warning(
                "Out-of-order packet: vehicle=%s sequence=%d",
                packet.vehicle_id,
                packet.sequence,
            )

        if quality.status == QualityStatus.LATE:
            self.late += 1
            LOGGER.warning(
                "Late packet: vehicle=%s sequence=%d",
                packet.vehicle_id,
                packet.sequence,
            )

        try:
            self.store.write(packet, quality.status)
            self.stored += 1
        except Exception:
            LOGGER.exception(
                "InfluxDB write failed for sequence=%d",
                packet.sequence,
            )
            return

        if quality.status == QualityStatus.VALID:
            self.freshness.record_received(packet.vehicle_id)

            self._log_alarm_events(
                self.alarms.evaluate(
                    vehicle_id=packet.vehicle_id,
                    telemetry_status="HEALTHY",
                    battery_voltage_v=packet.battery_voltage_v,
                    temperature_c=packet.temperature_c,
                )
            )

        LOGGER.info(
            "RX seq=%d state=%s altitude=%.1fm quality=%s",
            packet.sequence,
            packet.flight_state,
            packet.altitude_m,
            quality.status.value,
        )

    def _log_alarm_events(self, events):
        for event in events:
            LOGGER.warning(
                "TELEMETRY ALARM %s: vehicle=%s alarm=%s value=%s threshold=%s",
                event["state"],
                event["vehicle_id"],
                event["alarm"],
                event["value"],
                event["threshold"],
            )

            write_alarm = getattr(self.store, "write_alarm", None)
            if write_alarm is None:
                LOGGER.debug("Alarm storage is not available")
                continue

            try:
                write_alarm(event)
            except Exception:
                LOGGER.exception(
                    "Failed to persist alarm: vehicle=%s alarm=%s state=%s",
                    event["vehicle_id"],
                    event["alarm"],
                    event["state"],
                )


def main():
    store = TelemetryStore()
    receiver = TelemetryReceiver(store)
    stop_event = threading.Event()
    last_freshness_status = {}

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="launcherx-ground-receiver",
        protocol=mqtt.MQTTv311,
    )

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            LOGGER.error("MQTT connection failed: %s", reason_code)
            return

        LOGGER.info("Connected to MQTT broker")
        client.subscribe(TOPIC, qos=1)
        LOGGER.info("Subscribed to %s", TOPIC)

    def on_message(client, userdata, message):
        receiver.process_payload(message.payload)

    client.on_connect = on_connect
    client.on_message = on_message

    def stop_handler(signum, frame):
        LOGGER.info("Shutdown requested")
        stop_event.set()

    signal.signal(signal.SIGINT, stop_handler)
    signal.signal(signal.SIGTERM, stop_handler)

    try:
        client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
        client.loop_start()

        LOGGER.info("LAUNCHER-X ground receiver running")

        while not stop_event.wait(1.0):
            result = receiver.freshness.check(EXPECTED_VEHICLE)

            if last_freshness_status.get(EXPECTED_VEHICLE) != result.status:
                receiver._log_alarm_events(
                    receiver.alarms.evaluate(
                        vehicle_id=EXPECTED_VEHICLE,
                        telemetry_status=result.status,
                    )
                )
                if result.status == "STALE":
                    LOGGER.error(
                        "TELEMETRY STALE: vehicle=%s age=%.2fs",
                        EXPECTED_VEHICLE,
                        result.age_seconds,
                    )
                elif result.status == "HEALTHY":
                    LOGGER.info(
                        "TELEMETRY HEALTHY: vehicle=%s age=%.2fs",
                        EXPECTED_VEHICLE,
                        result.age_seconds,
                    )
                elif result.status == "NO_DATA":
                    LOGGER.warning(
                        "NO TELEMETRY DATA: vehicle=%s",
                        EXPECTED_VEHICLE,
                    )

                try:
                    store.write_health(
                        vehicle_id=EXPECTED_VEHICLE,
                        status=result.status,
                        age_seconds=result.age_seconds,
                    )
                except Exception:
                    LOGGER.exception(
                        "Failed to persist telemetry health: vehicle=%s status=%s",
                        EXPECTED_VEHICLE,
                        result.status,
                    )

                last_freshness_status[EXPECTED_VEHICLE] = result.status

    finally:
        client.loop_stop()
        client.disconnect()
        store.close()

        LOGGER.info(
            "Receiver summary: received=%d stored=%d invalid=%d "
            "duplicates=%d out_of_order=%d late=%d missing=%d",
            receiver.received,
            receiver.stored,
            receiver.invalid,
            receiver.duplicates,
            receiver.out_of_order,
            receiver.late,
            receiver.tracker.total_missing,
        )


if __name__ == "__main__":
    main()
