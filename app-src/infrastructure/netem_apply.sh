#!/usr/bin/env bash
set -euo pipefail
# Usage: sudo bash netem_apply.sh <network-interface> <delay_ms> <loss_percent>
IFACE="${1:?Provide interface}"; DELAY="${2:?Provide delay in ms}"; LOSS="${3:?Provide loss percentage}"
[[ "$DELAY" =~ ^(0|100|200)$ ]] || { echo 'Delay must be 0, 100 or 200 ms'; exit 2; }
[[ "$LOSS" =~ ^(0|2|5)$ ]] || { echo 'Loss must be 0, 2 or 5 percent'; exit 2; }
tc qdisc replace dev "$IFACE" root netem delay "${DELAY}ms" loss "${LOSS}%"
tc -s qdisc show dev "$IFACE"
