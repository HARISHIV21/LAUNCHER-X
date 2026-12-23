"""MQTT telemetry publisher."""

import argparse
import json
import logging
import signal
import time

import paho.mqtt.client as mqtt

from launcher_x.telemetry.simulator import LauncherSimulator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

LOGGER = logging.getLogger("launcherx.publisher")

BROKER_HOST = "localhost"
BROKER_PORT = 1883
TOPIC = "launcher/telemetry"


def main():
    parser = argparse.ArgumentParser(
        description="Publish simulated launcher telemetry over MQTT."
    )
    parser.add_argument("--vehicle", default="LX-001")
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--start-sequence", type=int, default=0,
                        help="Initial packet sequence number.")
    parser.add_argument("--count", type=int, default=0,
                        help="Number of packets; 0 means continuous.")
    args = parser.parse_args()

    if args.interval <= 0:
        parser.error("--interval must be positive")
    if args.start_sequence < 0:
        parser.error("--start-sequence cannot be negative")

    simulator = LauncherSimulator(
        vehicle_id=args.vehicle,
        interval_seconds=args.interval,
        start_sequence=args.start_sequence,
    )

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"launcherx-publisher-{args.vehicle}",
        protocol=mqtt.MQTTv311,
    )

    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
    client.loop_start()

    running = True

    def stop_handler(signum, frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, stop_handler)
    signal.signal(signal.SIGTERM, stop_handler)

    LOGGER.info(
        "Publishing vehicle=%s topic=%s interval=%.2fs",
        args.vehicle,
        TOPIC,
        args.interval,
    )

    sent = 0

    try:
        while running and (args.count == 0 or sent < args.count):
            packet = simulator.generate_packet()

            payload = packet.model_dump_json()

            info = client.publish(
                TOPIC,
                payload=payload,
                qos=1,
                retain=False,
            )

            info.wait_for_publish(timeout=5)

            if info.rc != mqtt.MQTT_ERR_SUCCESS:
                LOGGER.error("MQTT publish failed: rc=%s", info.rc)
                break

            LOGGER.info(
                "TX seq=%d state=%s altitude=%.1fm velocity=%.1fm/s voltage=%.2fV",
                packet.sequence,
                packet.flight_state,
                packet.altitude_m,
                packet.velocity_mps,
                packet.battery_voltage_v,
            )

            sent += 1
            if args.count == 0 or sent < args.count:
                time.sleep(args.interval)

    finally:
        client.loop_stop()
        client.disconnect()
        LOGGER.info("Publisher stopped. Packets sent: %d", sent)


if __name__ == "__main__":
    main()
