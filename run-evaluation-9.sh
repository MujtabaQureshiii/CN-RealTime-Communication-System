#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

OUT="evidence/experiments"
mkdir -p "$OUT"

sudo -v

cleanup() {
    echo "=== RESTORING NORMAL NETWORK ==="
    bash live-tests.sh reset > "$OUT/99-final-reset.txt" 2>&1 || true
}

trap cleanup EXIT

echo "====================================="
echo " CN PROJECT - EXPERIMENTAL EVALUATION"
echo "====================================="

for MODE in baseline delay100 loss2; do

    for RUN in 1 2 3; do

        NAME="${MODE}-run${RUN}"

        echo
        echo "====================================="
        echo " CONDITION: $MODE"
        echo " RUN: $RUN / 3"
        echo "====================================="

        echo "Applying network condition..."

        bash live-tests.sh "$MODE" \
          > "$OUT/${NAME}-setup.txt" 2>&1

        sudo docker compose exec -T r1 \
          tc qdisc show dev eth1 \
          > "$OUT/${NAME}-qdisc.txt"

        echo "Running 100-packet measurement..."

        sudo docker compose exec -T client-a \
          ping -n -c 100 -i 0.1 -W 2 \
          172.28.30.10 \
          > "$OUT/${NAME}-ping.txt" 2>&1 || true

        echo "=== RESULTS ==="

        grep -E \
          'packets transmitted|rtt min/avg/max' \
          "$OUT/${NAME}-ping.txt" || true

        echo "Evidence saved: $NAME"

    done

done

echo
echo "=== GENERATING CSV REPORTS ==="

python3 - <<'PY'
import csv
import re
import statistics
from pathlib import Path

out = Path("evidence/experiments")
rows = []

for mode in ("baseline", "delay100", "loss2"):
    for run in (1, 2, 3):

        name = f"{mode}-run{run}"
        content = (out / f"{name}-ping.txt").read_text()

        match = re.search(
            r"(\d+) packets transmitted,\s*(\d+) received,"
            r"\s*([\d.]+)% packet loss",
            content
        )

        if not match:
            raise RuntimeError(
                f"Missing ping statistics: {name}"
            )

        sent, received, loss = match.groups()

        rtt = re.search(
            r"(?:rtt|round-trip) min/avg/max/"
            r"(?:mdev|stddev) = "
            r"([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+) ms",
            content
        )

        values = rtt.groups() if rtt else ("", "", "", "")

        qdisc = (
            out / f"{name}-qdisc.txt"
        ).read_text().strip().replace("\n", " | ")

        rows.append({
            "condition": mode,
            "run": run,
            "packets_sent": int(sent),
            "packets_received": int(received),
            "packet_loss_pct": float(loss),
            "rtt_min_ms": values[0],
            "rtt_avg_ms": values[1],
            "rtt_max_ms": values[2],
            "rtt_mdev_ms": values[3],
            "qdisc": qdisc
        })

detail_path = out / "network-evaluation-9-runs.csv"

with detail_path.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

summary = []

for mode in ("baseline", "delay100", "loss2"):

    group = [r for r in rows if r["condition"] == mode]

    losses = [r["packet_loss_pct"] for r in group]

    rtts = [
        float(r["rtt_avg_ms"])
        for r in group
        if r["rtt_avg_ms"] != ""
    ]

    summary.append({
        "condition": mode,
        "runs": len(group),
        "mean_packet_loss_pct": round(statistics.mean(losses), 3),
        "sd_packet_loss_pct": round(statistics.stdev(losses), 3),
        "mean_rtt_ms": round(statistics.mean(rtts), 3)
            if rtts else "",
        "sd_rtt_ms": round(statistics.stdev(rtts), 3)
            if len(rtts) > 1 else ""
    })

summary_path = out / "network-evaluation-summary.csv"

with summary_path.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=summary[0].keys())
    writer.writeheader()
    writer.writerows(summary)

print("\n=== EXPERIMENT SUMMARY ===")

for r in summary:
    print(
        f"{r['condition']}: "
        f"Mean RTT={r['mean_rtt_ms']} ms, "
        f"Mean Loss={r['mean_packet_loss_pct']}%, "
        f"RTT SD={r['sd_rtt_ms']} ms"
    )

print("\nSUCCESS: 9 experimental runs recorded")
print("Detailed CSV:", detail_path)
print("Summary CSV:", summary_path)
PY

echo
echo "=== EXPERIMENTAL EVALUATION FINISHED ==="
