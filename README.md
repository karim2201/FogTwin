# FogTwin

FogTwin is an educational intermediate project demonstrating **fog orchestration (xOpera + TOSCA)**, **edge-first processing**, and a **digital twin** sync pipeline. The repo contains a sensor simulator, an edge agent container, an MQTT bridge, and a simple Digital Twin (FastAPI), plus a minimal TOSCA template to demonstrate automatic deployment.

## Quickstart (local Docker Compose)
1. Build & start all services:
```bash
docker compose up --build
```


Visit the Twin API:

GET twin: http://localhost:8000/twin/device-001 (after a few seconds the simulator will publish)

Send a command via twin:

```bash
curl -X POST "http://localhost:8000/twin/device-001/command" -H "Content-Type: application/json" -d '{"action":"blink","duration":2}'
```

## Deploy to remote edge via xOpera (basic example)

Install xOpera on your orchestrator machine:

```bash
pip install opera==0.6.8
```


Edit tosca/inputs.yaml and replace manager_ip with the target host IP (or use OPERA env vars).

Ensure SSH keys are set up: `ssh-copy-id user@target-host`

Validate:

```bash
opera validate -e -i tosca/inputs.yaml tosca/service-device.yaml
```


Deploy:

```bash
opera deploy -w 2 -i tosca/inputs.yaml tosca/service-device.yaml
```

## What to change for real Raspberry Pi

- Build multi-arch images (docker buildx) and push to a registry.

- In scripts/deploy_edge.sh replace yourdockerhubusername/edge-agent:latest with the image you pushed.

- Ensure the target Pi has Docker installed and SSH access.

## Project structure

(see top of README or repository tree)

## Next steps / improvements

- Replace simple twin with Eclipse Ditto

- Use InfluxDB + Grafana for telemetry visualization

- Add edge ML (TinyML/TFLite) for anomaly detection