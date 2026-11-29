#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

COMPOSE=(
  docker compose
  -f compose.yaml
  -f compose.app.yaml
  -f compose.proxy.yaml
  -f compose.turn.yaml
)

echo "=== Starting all 8 Docker containers ==="
sudo "${COMPOSE[@]}" up -d

echo "=== Configuring application and TURN routes ==="

for SERVICE in flask signaling secure-proxy turn; do
    CID=$(sudo "${COMPOSE[@]}" ps -q "$SERVICE")

    if [ -z "$CID" ]; then
        echo "ERROR: $SERVICE container not found"
        exit 1
    fi

    PID=$(sudo docker inspect -f '{{.State.Pid}}' "$CID")

    if [ "$PID" -le 1 ]; then
        echo "ERROR: $SERVICE is not running"
        exit 1
    fi

    sudo nsenter -t "$PID" -n \
      ip route replace 172.28.10.0/24 via 172.28.20.1

    sudo nsenter -t "$PID" -n \
      ip route replace 172.28.30.0/24 via 172.28.20.2

    echo "SUCCESS: $SERVICE routes configured"
done

echo "=== Container Status ==="
sudo "${COMPOSE[@]}" ps

echo "SUCCESS: All 8 containers ready"
