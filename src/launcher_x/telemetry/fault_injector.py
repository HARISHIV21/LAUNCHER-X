"""MQTT telemetry fault-injection publisher for LAUNCHER-X."""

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

LOGGER = logging.getLogger("launcherx.fault_injector")

BROKER_HOST = "localhost"
BROKER_PORT = 1883
TOPIC = "launcher/telemetry"


def main():
    parser = argparse.ArgumentParser(
        description="Inject telemetry communication faults."
    )

    parser.add_argument(
        "--scenario",
        choices=[
            "normal",
            "delay",
            "drop",
            "duplicate",
            "out_of_order",
            "corrupt",
            "interruption",
        ],
        default="normal",
    )
    parser.add_argument("--vehicle", default="LX-001")
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--delay", type=float, default=4.0)

    args = parser.parse_args()

    if args.interval <= 0 or args.count <= 0 or args.delay < 0:
        parser.error("Intervals and count must be positive; delay cannot be negative.")

    simulator = LauncherSimulator(
        vehicle_id=args.vehicle,
        interval_seconds=args.interval,
    )

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"launcherx-fault-{args.vehicle}",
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

    sent = 0

    def publish(payload, description):
        nonlocal sent

        info = client.publish(
            TOPIC,
            payload=payload,
            qos=1,
            retain=False,
        )
        info.wait_for_publish(timeout=5)

        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"MQTT publish failed: {info.rc}")

        sent += 1
        LOGGER.info("%s", description)

    LOGGER.info("Fault scenario started: %s", args.scenario)

    try:
        for index in range(args.count):
            if not running:
                break

            packet = simulator.generate_packet()
            payload = packet.model_dump_json()

            if args.scenario == "delay":
                time.sleep(args.delay)
                publish(payload, f"DELAYED seq={packet.sequence}")

            elif args.scenario == "drop" and index % 4 == 0:
                LOGGER.warning("DROPPED seq=%d", packet.sequence)

            elif args.scenario == "duplicate":
                publish(payload, f"TX seq={packet.sequence}")
                publish(payload, f"DUPLICATE seq={packet.sequence}")

            elif args.scenario == "out_of_order" and index % 3 == 2:
                future = packet.model_copy(
                    update={"sequence": packet.sequence + 1}
                )
                publish(
                    future.model_dump_json(),
                    f"TX FUTURE seq={future.sequence}"
                )
                publish(
                    packet.model_dump_json(),
                    f"OUT_OF_ORDER seq={packet.sequence}"
                )
                simulator.sequence += 1

            elif args.scenario == "corrupt":
                publish(
                    '{"vehicle_id":"LX-001","sequence":',
                    f"CORRUPTED payload index={index}",
                )

            elif args.scenario == "interruption":
                if index == args.count // 2:
                    LOGGER.warning("SIMULATING TELEMETRY INTERRUPTION")
                    time.sleep(5)

                publish(payload, f"TX seq={packet.sequence}")

            else:
                publish(payload, f"TX seq={packet.sequence}")

            if index < args.count - 1:
                time.sleep(args.interval)

    finally:
        client.loop_stop()
        client.disconnect()
        LOGGER.info("Scenario finished. MQTT messages published: %d", sent)


if __name__ == "__main__":
    main()
