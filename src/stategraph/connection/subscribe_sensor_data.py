def subscribe_sensor_data(mqtt_manager):
    """Legacy subscription kept for external raw sensor input."""
    topic = f"leaftix/+/+/+/telemetry"
    mqtt_manager.subscribe(topic)
