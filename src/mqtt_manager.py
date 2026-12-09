"""MQTT manager for the Leaftix simulator.

Topics (Leaftix canonical):

  Telemetry:     leaftix/{tenant_id}/{site_id}/{zone_id}/telemetry
  Status:        leaftix/{tenant_id}/{site_id}/{zone_id}/status
  Cmd (in):      leaftix/{tenant_id}/{site_id}/{zone_id}/actuators/cmd
  Ack (out):     leaftix/{tenant_id}/{site_id}/{zone_id}/actuators/ack

The manager publishes full canonical JSON payloads and subscribes to actuator
commands for gaiaos_controlled mode.
"""

from __future__ import annotations

import json
import threading
from collections import defaultdict
from typing import Callable, Dict, Optional

import paho.mqtt.client as mqtt


class MqttManager:
    def __init__(
        self,
        broker_address: str = "localhost",
        broker_port: int = 1883,
        keep_alive_interval: int = 60,
        tenant_id: str = "leaftix",
        site_id: str = "gaia-farm-01",
    ):
        self.broker_address = broker_address
        self.broker_port = broker_port
        self.keep_alive_interval = keep_alive_interval
        self.tenant_id = tenant_id
        self.site_id = site_id
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

        # Async machinery (kept from original for inbound command processing)
        self.loop = None
        self.loop_thread = None
        self.topic_queues: Dict[str, any] = defaultdict(list)

        # Callback registry for actuator commands per zone
        self._actuator_cmd_callbacks: Dict[str, Callable[[Dict], None]] = {}

        # Zones map (zone_id -> Zone) for command routing
        self.zones: Dict[str, any] = {}

    # -------------------------------------------------------------- lifecycle
    def start_async_loop(self):
        import asyncio

        self.loop = asyncio.new_event_loop()
        self.loop_thread = threading.Thread(target=self._run_loop, daemon=True)
        self.loop_thread.start()

    def _run_loop(self):
        import asyncio

        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    # -------------------------------------------------------------- wiring
    def receive_zones_map(self, zones):
        self.zones = zones

    def register_actuator_cmd_callback(
        self, zone_id: str, callback: Callable[[Dict], None]
    ):
        """Register a callback to handle actuator commands for a zone."""
        self._actuator_cmd_callbacks[zone_id] = callback

    # -------------------------------------------------------------- callbacks
    def on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            print("[MQTT] Connected successfully to the broker")
            # Subscribe to actuator commands for all known zones
            for zone_id in self.zones:
                self._subscribe_actuator_cmd(zone_id)
        else:
            print(f"[MQTT] Failed to connect with code {rc}")

    def _subscribe_actuator_cmd(self, zone_id: str):
        topic = f"leaftix/{self.tenant_id}/{self.site_id}/{zone_id}/actuators/cmd"
        self.client.subscribe(topic)
        print(f"[MQTT] Subscribed to {topic}")

    def on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode())
        except (json.JSONDecodeError, UnicodeDecodeError):
            print(f"[MQTT] Invalid JSON on {msg.topic}")
            return

        # Route actuator commands
        parts = msg.topic.split("/")
        # leaftix / tenant / site / zone / actuators / cmd
        if (
            len(parts) == 6
            and parts[0] == "leaftix"
            and parts[4] == "actuators"
            and parts[5] == "cmd"
        ):
            zone_id = parts[3]
            callback = self._actuator_cmd_callbacks.get(zone_id)
            if callback:
                try:
                    callback(payload)
                except Exception as e:
                    print(f"[MQTT] Error handling actuator cmd for {zone_id}: {e}")
            else:
                print(f"[MQTT] No callback for zone {zone_id} actuator command")
            return

        print(f"[MQTT] Message on {msg.topic}: {payload}")

    def on_publish(self, client, userdata, mid, properties=None, reason_code=None):
        pass  # quiet by default

    def on_disconnect(self, client, userdata, rc, properties=None, reason_code=None):
        if rc != 0:
            print(f"[MQTT] Disconnected with error code {rc}")
        else:
            print("[MQTT] Disconnected cleanly")

    # -------------------------------------------------------------- setup
    def setup(self):
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect
        self.client.on_publish = self.on_publish

        print(f"[MQTT] Connecting to {self.broker_address}:{self.broker_port}...")
        try:
            self.client.connect(
                self.broker_address, self.broker_port, self.keep_alive_interval
            )
            self.client.loop_start()  # background network thread
        except Exception as e:
            print(f"[MQTT] Connection error: {e}")

    # -------------------------------------------------------------- publish
    def publish(self, topic: str, message: str) -> bool:
        try:
            result = self.client.publish(topic, message)
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                return True
            print(f"[MQTT] Failed to publish to {topic}: rc={result.rc}")
            return False
        except Exception as e:
            print(f"[MQTT] Unexpected error publishing to {topic}: {e}")
            return False

    def publish_telemetry(self, zone_id: str, payload: dict) -> bool:
        topic = f"leaftix/{self.tenant_id}/{self.site_id}/{zone_id}/telemetry"
        return self.publish(topic, json.dumps(payload))

    def publish_status(self, zone_id: str, payload: dict) -> bool:
        topic = f"leaftix/{self.tenant_id}/{self.site_id}/{zone_id}/status"
        return self.publish(topic, json.dumps(payload))

    def publish_ack(self, zone_id: str, payload: dict) -> bool:
        topic = f"leaftix/{self.tenant_id}/{self.site_id}/{zone_id}/actuators/ack"
        return self.publish(topic, json.dumps(payload))

    def subscribe_actuator_commands(self):
        """Convenience: subscribe to actuator cmd topics for all zones."""
        for zone_id in self.zones:
            self._subscribe_actuator_cmd(zone_id)

    # -------------------------------------------------------------- lifecycle
    def disconnect(self):
        try:
            self.client.loop_stop()
            self.client.disconnect()
        except Exception as e:
            print(f"[MQTT] Disconnect error: {e}")
