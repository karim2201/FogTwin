#!/usr/bin/env bash
# scripts/deploy_edge.sh
# This runs on the orchestrator machine to SSH into the target and pull/run edge container
set -e
TARGET="$1"  # xOpera will pass the host by default or we use OPERA env
SSH_USER="${OPERA_SSH_USER:-pi}"
if [ -z "$TARGET" ]; then
  TARGET="${OPERA_SSH_USER}@${OPERA_SSH_HOST:-localhost}"
fi
echo "[deploy] target: $TARGET"
ssh -o StrictHostKeyChecking=no "${SSH_USER}@${TARGET}" <<-'EOF'
docker pull yourdockerhubusername/edge-agent:latest || true
docker rm -f edge-agent || true
docker run -d --name edge-agent --restart unless-stopped -e DEVICE_ID=device-001 -e MQTT_BROKER=mosquitto yourdockerhubusername/edge-agent:latest
EOF
