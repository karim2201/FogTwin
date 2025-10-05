# twin/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import time
import requests
import os
import logging
from typing import Dict, Any, Optional

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("digital_twin")

app = FastAPI(title="FogTwin - Simple Digital Twin")

# Simple persistent store (in production, use Redis/DB)
store: Dict[str, Dict[str, Any]] = {}

class Telemetry(BaseModel):
    deviceId: str
    ts: int
    temp: float
    humidity: Optional[float] = None

class Command(BaseModel):
    action: str
    duration: Optional[int] = None
    parameters: Optional[Dict[str, Any]] = None

@app.post("/twin/{deviceId}/telemetry")
async def update_telemetry(deviceId: str, t: Telemetry):
    try:
        rec = t.dict()
        # Basic validation
        if not deviceId or deviceId != t.deviceId:
            raise HTTPException(status_code=400, detail="Device ID mismatch")
        
        status = "ok" if rec["temp"] < 30 else "warning"
        state = {
            "last": rec, 
            "status": status, 
            "updated_at": int(time.time()),
            "history": store.get(deviceId, {}).get("history", [])[-99:]  # Keep last 100 entries
        }
        state["history"].append(rec)
        
        store[deviceId] = state
        logger.info(f"Updated telemetry for {deviceId}, temp: {rec['temp']}, status: {status}")
        
        return {"ok": True, "state": state}
    except Exception as e:
        logger.error(f"Error updating telemetry for {deviceId}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/twin/{deviceId}")
async def get_twin(deviceId: str):
    if deviceId not in store:
        raise HTTPException(status_code=404, detail="Twin not found")
    return store[deviceId]

@app.post("/twin/{deviceId}/command")
async def send_command(deviceId: str, command: Command):
    bridge_url = os.getenv("MQTT_BRIDGE_URL", "http://bridge:5001/publish")
    payload = {
        "topic": f"devices/{deviceId}/commands",
        "message": command.dict()
    }
    
    try:
        response = requests.post(bridge_url, json=payload, timeout=10)
        if response.status_code == 200:
            logger.info(f"Command sent to {deviceId}: {command.dict()}")
            return {"ok": True, "command": command.dict()}
        else:
            logger.error(f"Bridge returned error: {response.status_code}")
            return {"ok": False, "error": f"Bridge error: {response.status_code}"}
    except requests.exceptions.Timeout:
        logger.error(f"Timeout sending command to {deviceId}")
        return {"ok": False, "error": "Bridge timeout"}
    except requests.exceptions.RequestException as e:
        logger.error(f"Error sending command to {deviceId}: {e}")
        return {"ok": False, "error": str(e)}
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return {"ok": False, "error": "Internal server error"}

@app.get("/health")
def health():
    try:
        # Check if store is accessible
        store_size = len(store)
        return {
            "status": "healthy", 
            "twins_count": store_size,
            "timestamp": int(time.time())
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}, 503

@app.get("/")
def root():
    return {"service": "digital_twin", "status": "running"}