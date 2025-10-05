# bridge/mqtt_bridge.py
import os, json, logging
import paho.mqtt.client as mqtt
import requests
from fastapi import FastAPI
from pydantic import BaseModel
import threading
import time

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("mqtt_bridge")

MQTT_BROKER = os.getenv("MQTT_BROKER", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
TWIN_URL = os.getenv("TWIN_URL", "http://twin:8000")

app = FastAPI()

# Shared MQTT client
mqtt_client = None
bridge_healthy = False

def get_mqtt_client():
    global mqtt_client
    if mqtt_client is None or not mqtt_client.is_connected():
        mqtt_client = mqtt.Client()
        mqtt_client.on_connect = on_connect
        mqtt_client.on_message = on_message
        mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
        mqtt_client.loop_start()
    return mqtt_client

def on_connect(client, userdata, flags, rc):
    global bridge_healthy
    if rc == 0:
        logger.info(f"Connected to MQTT broker {MQTT_BROKER}:{MQTT_PORT}")
        client.subscribe("devices/+/telemetry")
        bridge_healthy = True
    else:
        logger.error(f"Failed to connect to MQTT broker, return code {rc}")
        bridge_healthy = False

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        logger.debug(f"Received message on {msg.topic}: {payload}")
    except json.JSONDecodeError:
        payload = {"raw": msg.payload.decode()}
        logger.warning(f"Received non-JSON message on {msg.topic}")
    
    # Extract deviceId from topic if not in payload
    deviceId = payload.get("deviceId") or msg.topic.split('/')[1]
    url = f"{TWIN_URL}/twin/{deviceId}/telemetry"
    
    # Retry mechanism for forwarding
    max_retries = 3
    for attempt in range(max_retries):
        try:
            r = requests.post(url, json=payload, timeout=5)
            if r.status_code == 200:
                logger.info(f"Forwarded telemetry for {deviceId}, status: {r.status_code}")
                break
            else:
                logger.warning(f"Forward failed for {deviceId}, status: {r.status_code}, attempt {attempt + 1}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Forward attempt {attempt + 1} failed for {deviceId}: {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # Exponential backoff
        except Exception as e:
            logger.error(f"Unexpected error forwarding telemetry: {e}")
            break

def mqtt_loop():
    while True:
        try:
            client = get_mqtt_client()
            time.sleep(5)  # Check connection periodically
        except Exception as e:
            logger.error(f"MQTT loop error: {e}")
            time.sleep(5)

# Start mqtt loop in thread
threading.Thread(target=mqtt_loop, daemon=True).start()

class PubModel(BaseModel):
    topic: str
    message: dict

@app.post("/publish")
def publish(v: PubModel):
    try:
        client = get_mqtt_client()
        client.publish(v.topic, json.dumps(v.message))
        logger.info(f"Published message to {v.topic}")
        return {"ok": True}
    except Exception as e:
        logger.error(f"Publish failed: {e}")
        return {"ok": False, "error": str(e)}

@app.get("/health")
def health():
    if bridge_healthy and mqtt_client and mqtt_client.is_connected():
        return {"status": "healthy", "mqtt_connected": True}
    else:
        return {"status": "unhealthy", "mqtt_connected": False}, 503

@app.get("/")
def root():
    return {"service": "mqtt_bridge", "status": "running"}