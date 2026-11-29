#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

MODE="${1:-}"

case "$MODE" in
  baseline|delay100|delay200|loss2|loss5|limit1m|combined|reset)
    ;;
  *)
    echo "ERROR: Unknown test mode"
    echo "Modes: baseline delay100 delay200 loss2 loss5 limit1m combined reset"
    exit 1
    ;;
esac

echo "=== CONFIGURING R1: $MODE ==="

sudo docker compose -f compose.yaml -f compose.app.yaml \
  exec -T r1 bash -s -- "$MODE" <<'ROUTER'

set -eu

MODE="$1"

IFACE=$(ip route get 172.28.30.10 | awk '{
  for (i=1; i<=NF; i++)
    if ($i=="dev") {print $(i+1); exit}
}')

if [ -z "$IFACE" ]; then
  echo "ERROR: Could not identify router interface"
  exit 1
fi

echo "R1 interface: $IFACE"

# Clear previous network impairment
tc qdisc del dev "$IFACE" root 2>/dev/null || true

case "$MODE" in

  baseline|reset)
    echo "Normal network restored"
    ;;

  delay100)
    tc qdisc add dev "$IFACE" root netem delay 100ms
    ;;

  delay200)
    tc qdisc add dev "$IFACE" root netem delay 200ms
    ;;

  loss2)
    tc qdisc add dev "$IFACE" root netem loss 2%
    ;;

  loss5)
    tc qdisc add dev "$IFACE" root netem loss 5%
    ;;

  limit1m)
    tc qdisc add dev "$IFACE" root tbf \
      rate 1mbit burst 16kb latency 400ms
    ;;

  combined)
    tc qdisc add dev "$IFACE" root netem \
      delay 100ms loss 2% rate 1mbit
    ;;

esac

echo "=== ACTIVE QUEUE SETTINGS ==="
tc qdisc show dev "$IFACE"

ROUTER

if [ "$MODE" = "reset" ]; then
  echo "SUCCESS: All network impairments removed"
  exit 0
fi

case "$MODE" in
  loss2|loss5|combined)
    COUNT=100
    INTERVAL=0.1
    ;;
  *)
    COUNT=10
    INTERVAL=0.2
    ;;
esac

echo "=== PING TEST: CLIENT A TO CLIENT B ==="

sudo docker compose -f compose.yaml -f compose.app.yaml \
  exec -T client-a ping -n \
  -c "$COUNT" -i "$INTERVAL" -W 2 \
  172.28.30.10 || true

echo "=== TEST FINISHED ==="
echo "ACTIVE NETWORK CONDITION: $MODE"
echo "Condition remains active until changed or reset."
