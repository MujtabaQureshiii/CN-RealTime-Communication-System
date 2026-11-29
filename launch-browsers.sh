#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

sudo -v

for CLIENT in A B; do
    SERVICE="client-${CLIENT,,}"

    CID=$(sudo docker compose \
        -f compose.yaml \
        -f compose.app.yaml \
        ps -q "$SERVICE")

    PID=$(sudo docker inspect -f '{{.State.Pid}}' "$CID")

    PROFILE="$HOME/CN-Browser-Client-$CLIENT"
    mkdir -p "$PROFILE"

    echo "Launching Chrome Client $CLIENT..."

    sudo nsenter -t "$PID" -n \
        --setgid "$(id -g)" \
        --setuid "$(id -u)" \
        env HOME="$HOME" \
        XDG_RUNTIME_DIR="$XDG_RUNTIME_DIR" \
        WAYLAND_DISPLAY="$WAYLAND_DISPLAY" \
        DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-}" \
        google-chrome-stable \
        --ozone-platform=wayland \
        --user-data-dir="$PROFILE" \
        --no-first-run \
        --new-window \
        https://172.28.20.12:5000 \
        > "$HOME/CN-Browser-Client-$CLIENT.log" 2>&1 &

done

echo "SUCCESS: Both secure browser launches requested"
