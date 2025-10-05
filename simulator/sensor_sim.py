#!/usr/bin/env python3
# simulator/sensor_sim.py
import time, json, random, argparse, logging
import paho.mqtt.client as mqtt

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("sensor_sim")

parser = argparse.ArgumentParser()
parser.add_argument("--broker", default="localhost")
parser.add_argument("--port", type=int, default=1883)
parser.add_argument("--device-id", default="device-001")
parser.add_argument("--interval", type=float, default=2.0)
args = parser.parse_args()

topic = f"devices/{args.device_id}/telemetry"
connected = False

def on_connect(client, userdata, flags, rc):
    global connected
    if rc == 0:
        logger.info(f"Connected to MQTT broker {args.broker}:{args.port}")
        connected = True
    else:
        logger.error(f"Failed to connect, return code {rc}")
        connected = False

def on_disconnect(client, userdata, rc):
    global connected
    logger.warning(f"Disconnected from MQTT broker, return code {rc}")
    connected = False

client = mqtt.Client()
client.on_connect = on_connect
client.on_disconnect = on_disconnect

# Connection with retry
max_retries = 5
retry_delay = 5

for attempt in range(max_retries):
    try:
        client.connect(args.broker, args.port, 60)
        client.loop_start()
        break
    except Exception as e:
        logger.error(f"Connection attempt {attempt + 1} failed: {e}")
        if attempt < max_retries - 1:
            time.sleep(retry_delay)
        else:
            logger.error("All connection attempts failed")
            exit(1)

logger.info(f"Publishing to {topic} on {args.broker}:{args.port} every {args.interval}s")

while True:
    if connected:
        payload = {
            "deviceId": args.device_id,
            "ts": int(time.time()),
            "temp": round(20 + 10 * random.random(), 2),
            "humidity": round(40 + 20 * random.random(), 2)
        }
        try:
            client.publish(topic, json.dumps(payload))
            logger.info(f"Published {payload}")
        except Exception as e:
            logger.error(f"Publish failed: {e}")
    else:
        logger.warning("Not connected to MQTT broker, skipping publish")
    
    time.sleep(args.interval)