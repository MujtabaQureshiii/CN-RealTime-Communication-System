# Experimental Evaluation

## Objective

Evaluate the effect of controlled network delay and packet loss on connectivity between Client A and Client B in the routed Docker topology.

## Test Environment

- Platform: Ubuntu Linux with Docker Engine and Docker Compose
- Routers: R1 and R2 using Linux IP forwarding and static routes
- Source: Client A (172.28.10.10)
- Destination: Client B (172.28.30.10)
- Impairment point: Router R1, outgoing interface eth1
- Impairment tool: Linux tc netem
- Measurement: ICMP ping round-trip time and packet loss
- Runs: Three independent measurement runs per condition
- Probes: 100 ICMP echo requests per measurement run

## Individual Run Results

| Condition | Run | Sent | Received | Loss (%) | Mean RTT (ms) |
|---|---:|---:|---:|---:|---:|
| Baseline | 1 | 100 | 100 | 0.0 | 0.097 |
| Baseline | 2 | 100 | 100 | 0.0 | 0.100 |
| Baseline | 3 | 100 | 100 | 0.0 | 0.107 |
| 100 ms Delay | 1 | 100 | 100 | 0.0 | 100.724 |
| 100 ms Delay | 2 | 100 | 100 | 0.0 | 100.792 |
| 100 ms Delay | 3 | 100 | 100 | 0.0 | 100.650 |
| 2% Packet Loss | 1 | 100 | 98 | 2.0 | 0.110 |
| 2% Packet Loss | 2 | 100 | 97 | 3.0 | 0.125 |
| 2% Packet Loss | 3 | 100 | 99 | 1.0 | 0.118 |

## Summary Statistics

| Condition | Runs | Mean Loss (%) | Loss SD | Mean RTT (ms) | RTT SD (ms) |
|---|---:|---:|---:|---:|---:|
| Baseline | 3 | 0.0 | 0.0 | 0.101 | 0.005 |
| 100 ms Delay | 3 | 0.0 | 0.0 | 100.722 | 0.071 |
| 2% Packet Loss | 3 | 2.0 | 1.0 | 0.118 | 0.008 |

## Interpretation

The baseline condition measures normal communication without artificial impairment. The 100 ms delay condition applies netem delay on R1's outgoing interface, increasing measured round-trip time. The 2% loss condition introduces random packet drops and demonstrates their effect on delivery.

The standard deviations in the summary describe variation across the three run-level measurements.

## Limitations

- These measurements describe ICMP behavior, not audio quality.
- The network operates inside a local Docker environment.
- Impairment is applied on one router egress interface.
- Random packet loss can vary between measurement runs.
- Three runs provide limited statistical precision.

## Supporting Evidence

- evidence/experiments/network-evaluation-9-runs.csv
- evidence/experiments/network-evaluation-summary.csv
- evidence/experiments/*-ping.txt
- evidence/experiments/*-qdisc.txt
- evidence/experiments/99-final-reset.txt
