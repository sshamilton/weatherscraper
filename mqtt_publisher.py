#!/usr/bin/env python3
"""
Home Assistant MQTT publisher with MQTT Auto-Discovery for Davis VP2 weather data.

Publishes:
  1. Retained Home Assistant MQTT Discovery config messages under:
       <MQTT_DISCOVERY_PREFIX>/sensor/davis_vp2/<sensor_key>/config
  2. Retained JSON state payload containing all weather fields under:
       <MQTT_BASE_TOPIC>/state

Adding new fields later:
  Add an entry to SENSORS below matching the key in the scraped data dict.
"""

import argparse
from datetime import datetime
import json
import logging
import os
from pathlib import Path
import sqlite3
import threading
from typing import Any

from dotenv import load_dotenv
import paho.mqtt.client as mqtt

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

logger = logging.getLogger(__name__)

DEVICE_ID = "davis_vp2"
DEVICE_INFO = {
    "identifiers": ["davis_vp2_weather_station"],
    "name": "Davis VP2",
    "manufacturer": "Davis Instruments",
    "model": "Vantage Pro2",
}

# Sensor definitions for Home Assistant MQTT Auto-Discovery.
# To expose a new scraped field in Home Assistant, add a dict here matching its key.
SENSORS: list[dict[str, Any]] = [
    {
        "key": "temperature",
        "name": "Temperature",
        "device_class": "temperature",
        "unit_of_measurement": "°F",
        "state_class": "measurement",
        "suggested_display_precision": 1,
    },
    {
        "key": "humidity",
        "name": "Humidity",
        "device_class": "humidity",
        "unit_of_measurement": "%",
        "state_class": "measurement",
        "suggested_display_precision": 0,
    },
    {
        "key": "pressure",
        "name": "Barometric Pressure",
        "device_class": "atmospheric_pressure",
        "unit_of_measurement": "inHg",
        "state_class": "measurement",
        "suggested_display_precision": 2,
    },
    {
        "key": "wind_speed",
        "name": "Wind Speed",
        "device_class": "wind_speed",
        "unit_of_measurement": "mph",
        "state_class": "measurement",
        "suggested_display_precision": 1,
    },
    {
        "key": "wind_direction",
        "name": "Wind Direction",
        "icon": "mdi:compass",
        "unit_of_measurement": "°",
        "state_class": "measurement",
        "suggested_display_precision": 0,
    },
    {
        "key": "rainfall",
        "name": "Rain Rate",
        "device_class": "precipitation_intensity",
        "unit_of_measurement": "in/h",
        "state_class": "measurement",
        "suggested_display_precision": 2,
    },
    {
        "key": "uv_index",
        "name": "UV Index",
        "icon": "mdi:weather-sunny-alert",
        "unit_of_measurement": "UV index",
        "state_class": "measurement",
        "suggested_display_precision": 1,
    },
    {
        "key": "solar_radiation",
        "name": "Solar Radiation",
        "device_class": "irradiance",
        "unit_of_measurement": "W/m²",
        "state_class": "measurement",
        "suggested_display_precision": 0,
    },
    {
        "key": "wind_chill",
        "name": "Wind Chill",
        "device_class": "temperature",
        "unit_of_measurement": "°F",
        "state_class": "measurement",
        "suggested_display_precision": 1,
    },
    {
        "key": "soil_temp_1",
        "name": "Soil Temperature 1",
        "device_class": "temperature",
        "unit_of_measurement": "°F",
        "state_class": "measurement",
        "icon": "mdi:thermometer-lines",
        "suggested_display_precision": 1,
    },
    {
        "key": "soil_temp_2",
        "name": "Soil Temperature 2",
        "device_class": "temperature",
        "unit_of_measurement": "°F",
        "state_class": "measurement",
        "icon": "mdi:thermometer-lines",
        "suggested_display_precision": 1,
    },
    {
        "key": "soil_temp_3",
        "name": "Soil Temperature 3",
        "device_class": "temperature",
        "unit_of_measurement": "°F",
        "state_class": "measurement",
        "icon": "mdi:thermometer-lines",
        "suggested_display_precision": 1,
    },
    {
        "key": "soil_temp_4",
        "name": "Soil Temperature 4",
        "device_class": "temperature",
        "unit_of_measurement": "°F",
        "state_class": "measurement",
        "icon": "mdi:thermometer-lines",
        "suggested_display_precision": 1,
    },
    {
        "key": "timestamp",
        "name": "Last Updated",
        "device_class": "timestamp",
        "entity_category": "diagnostic",
    },
]


def get_mqtt_config() -> dict[str, Any]:
    """Read MQTT configuration from environment variables."""
    return {
        "enabled": os.getenv("MQTT_ENABLED", "true").strip().lower()
        not in ("0", "false", "no", "off"),
        "broker": os.getenv("MQTT_BROKER", "192.168.1.95").strip(),
        "port": int(os.getenv("MQTT_PORT", "1883")),
        "username": os.getenv("MQTT_USERNAME", "").strip(),
        "password": os.getenv("MQTT_PASSWORD", ""),
        "base_topic": os.getenv("MQTT_BASE_TOPIC", "weather/davis_vp2").strip().rstrip("/"),
        "discovery_prefix": os.getenv("MQTT_DISCOVERY_PREFIX", "homeassistant")
        .strip()
        .rstrip("/"),
        "expire_after": int(os.getenv("MQTT_EXPIRE_AFTER", "3600")),
    }


def build_discovery_payload(
    sensor: dict[str, Any],
    state_topic: str,
    expire_after: int,
) -> dict[str, Any]:
    """Build a Home Assistant MQTT Discovery payload for a single sensor."""
    key = sensor["key"]
    payload: dict[str, Any] = {
        "name": sensor["name"],
        "unique_id": f"{DEVICE_ID}_{key}",
        "state_topic": state_topic,
        "value_template": f"{{{{ value_json.get('{key}') }}}}",
        "expire_after": expire_after,
        "device": DEVICE_INFO,
    }

    for field in (
        "device_class",
        "unit_of_measurement",
        "state_class",
        "icon",
        "entity_category",
        "suggested_display_precision",
    ):
        if field in sensor and sensor[field] is not None:
            payload[field] = sensor[field]

    return payload


def build_state_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Build the JSON state payload from scraped weather data."""
    payload = dict(data)
    if not payload.get("timestamp"):
        payload["timestamp"] = datetime.now().astimezone().isoformat(timespec="seconds")
    return payload


def publish_weather_data(
    data: dict[str, Any],
    publish_discovery: bool = True,
    dry_run: bool = False,
) -> bool:
    """Publish Home Assistant MQTT discovery configs and weather state payload."""
    cfg = get_mqtt_config()

    if not cfg["enabled"] and not dry_run:
        logger.info("MQTT publishing disabled via MQTT_ENABLED")
        return False

    state_topic = f"{cfg['base_topic']}/state"
    state_payload = build_state_payload(data)

    discovery_messages: list[tuple[str, str]] = []
    if publish_discovery:
        for sensor in SENSORS:
            if sensor["key"] in state_payload and state_payload[sensor["key"]] is not None:
                topic = f"{cfg['discovery_prefix']}/sensor/{DEVICE_ID}/{sensor['key']}/config"
                payload = build_discovery_payload(sensor, state_topic, cfg["expire_after"])
                discovery_messages.append((topic, json.dumps(payload)))

    state_json = json.dumps(state_payload)

    if dry_run:
        print(f"Broker: {cfg['broker']}:{cfg['port']} (auth={'yes' if cfg['username'] else 'no'})")
        print(f"Discovery messages ({len(discovery_messages)}):")
        for topic, payload in discovery_messages:
            print(f"  {topic} -> {payload}")
        print(f"State message:\n  {state_topic} -> {state_json}")
        return True

    connected_event = threading.Event()
    connect_error: list[str] = []

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            connect_error.append(str(reason_code))
        connected_event.set()

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"{DEVICE_ID}_scraper",
    )

    if cfg["username"]:
        client.username_pw_set(cfg["username"], cfg["password"])

    client.on_connect = on_connect

    logger.info(f"Connecting to MQTT broker {cfg['broker']}:{cfg['port']}...")
    client.connect(cfg["broker"], cfg["port"], keepalive=30)
    client.loop_start()

    try:
        if not connected_event.wait(timeout=10):
            raise TimeoutError(
                f"Timed out connecting to MQTT broker {cfg['broker']}:{cfg['port']}"
            )
        if connect_error:
            raise ConnectionError(
                f"MQTT broker rejected connection ({connect_error[0]}). "
                "Check MQTT_USERNAME and MQTT_PASSWORD in .env."
            )

        pending = []
        for topic, payload in discovery_messages:
            pending.append(client.publish(topic, payload, qos=1, retain=True))

        pending.append(client.publish(state_topic, state_json, qos=1, retain=True))

        for msg_info in pending:
            msg_info.wait_for_publish(timeout=10)

        logger.info(
            f"Published {len(discovery_messages)} HA discovery configs and state to {state_topic}"
        )
        return True
    finally:
        client.loop_stop()
        client.disconnect()


def load_latest_from_db(db_path: Path | None = None) -> dict[str, Any]:
    """Load the most recent weather_data row from SQLite for standalone testing."""
    candidates = (
        [db_path]
        if db_path
        else [BASE_DIR / "weather_data.db", Path.home() / "weather_data.db"]
    )
    existing = [p for p in candidates if p.exists()]
    if not existing:
        raise FileNotFoundError(f"No weather_data.db found in: {[str(p) for p in candidates]}")

    # Pick the most recently modified database if multiple exist
    target_db = max(existing, key=lambda p: p.stat().st_mtime)
    logger.info(f"Reading latest row from {target_db}")

    conn = sqlite3.connect(target_db)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT * FROM weather_data ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if not row:
            raise ValueError(f"No rows found in {target_db}")
        data = dict(row)
        data.pop("id", None)
        # Replace SQLite naive UTC string with fresh timezone-aware ISO timestamp
        data["timestamp"] = datetime.now().astimezone().isoformat(timespec="seconds")
        return data
    finally:
        conn.close()


def main():
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
    )
    parser = argparse.ArgumentParser(
        description="Test publishing Davis VP2 weather data to Home Assistant via MQTT."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print discovery and state payloads without connecting to MQTT.",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=None,
        help="Path to SQLite weather_data.db (defaults to most recently updated DB).",
    )
    args = parser.parse_args()

    data = load_latest_from_db(args.db)
    publish_weather_data(data, publish_discovery=True, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
