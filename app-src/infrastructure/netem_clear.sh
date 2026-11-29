#!/usr/bin/env bash
set -euo pipefail
IFACE="${1:?Provide interface}"
tc qdisc del dev "$IFACE" root 2>/dev/null || true
echo "Network impairment removed from $IFACE"
