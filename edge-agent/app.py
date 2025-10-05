# edge-agent/app.py
import os, json, time, threading, logging
import paho.mqtt.client as mqtt
from fastapi import FastAPI
from pydantic import BaseModel

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("edge_agent")

DEVICE_ID = os.getenv("DEVICE_ID", "device-001")
MQTT_BROKER = os.getenv("MQTT_BROKER", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
PUBLISH_ENABLED = os.getenv("PUBLISH_ENABLED", "true").lower() in ("true", "1", "t")

app = FastAPI()

# Global MQTT client
mqtt_client = None
agent_healthy = False

def get_mqtt_client():
    global mqtt_client, agent_healthy
    if mqtt_client is None or not mqtt_client.is_connected():
        mqtt_client = mqtt.Client()
        mqtt_client.on_connect = on_connect
        mqtt_client.on_message = on_message
        mqtt_client.on_disconnect = on_disconnect
        try:
            mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
            mqtt_client.subscribe(f"devices/{DEVICE_ID}/commands")
            mqtt_client.loop_start()
            agent_healthy = True
        except Exception as e:
            logger.error(f"Failed to connect to MQTT: {e}")
            agent_healthy = False
    return mqtt_client

def on_connect(client, userdata, flags, rc):
    global agent_healthy
    if rc == 0:
        logger.info(f"Connected to MQTT broker {MQTT_BROKER}:{MQTT_PORT}")
        agent_healthy = True
    else:
        logger.error(f"Failed to connect to MQTT broker, return code {rc}")
        agent_healthy = False

def on_disconnect(client, userdata, rc):
    global agent_healthy
    logger.warning(f"Disconnected from MQTT broker, return code {rc}")
    agent_healthy = False

def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        logger.info(f"Received command {msg.topic}: {payload}")
        # Here you would run local action (e.g., blink LED)
        # Echo back as status event
        client.publish(f"devices/{DEVICE_ID}/events", json.dumps({
            "event": "command_received", 
            "payload": payload,
            "timestamp": int(time.time())
        }))
    except Exception as e:
        logger.error(f"Error processing message: {e}")

def publish_loop():
    import random
    while True:
        try:
            client = get_mqtt_client()
            if client and client.is_connected():
                payload = {
                    "deviceId": DEVICE_ID, 
                    "ts": int(time.time()), 
                    "temp": round(20 + 10 * random.random(), 2),
                    "humidity": round(40 + 20 * random.random(), 2)
                }
                client.publish(f"devices/{DEVICE_ID}/telemetry", json.dumps(payload))
                logger.info(f"Published telemetry: {payload}")
            else:
                logger.warning("MQTT client not connected, skipping publish")
            time.sleep(3)
        except Exception as e:
            logger.error(f"Publish loop error: {e}")
            time.sleep(5)

# Initialize MQTT client
get_mqtt_client()

if PUBLISH_ENABLED:
    threading.Thread(target=publish_loop, daemon=True).start()

@app.get("/status")
def status():
    return {
        "device": DEVICE_ID, 
        "status": "running", 
        "mqtt_connected": agent_healthy,
        "publish_enabled": PUBLISH_ENABLED
    }

@app.get("/health")
def health():
    if agent_healthy:
        return {"status": "healthy", "mqtt_connected": True}
    else:
        return {"status": "unhealthy", "mqtt_connected": False}, 503