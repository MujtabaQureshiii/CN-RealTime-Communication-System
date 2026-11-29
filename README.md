# Real-Time Communication System 2.0

## Computer Networks — CLO-3 Project

A real-time communication application deployed across three isolated Docker networks using two Linux routers, static routing, HTTPS, secure WebSocket signaling, WebRTC, and Coturn.

This project demonstrates real-time messaging and voice communication together with network routing, packet analysis, security, and controlled experimental evaluation.

## 1. Project Objectives

- Deploy a real-time communication application across routed subnets.
- Configure two Linux routers and three Docker networks.
- Implement IP addressing, subnetting, and static routing.
- Enable secure HTTPS and WebSocket signaling.
- Support real-time messaging and WebRTC voice calls.
- Implement STUN and TURN relay connectivity.
- Analyze actual traffic using Wireshark and tcpdump.
- Evaluate network delay and packet loss using Linux tc/netem.

## 2. Technology Stack

- Ubuntu Linux 24.04
- Docker Engine and Docker Compose
- Linux IP forwarding and static routing
- Python, Flask, and SQLite
- Node.js and WebSocket signaling
- Nginx HTTPS/WSS reverse proxy
- WebRTC, ICE, DTLS, and SRTP
- Coturn STUN/TURN server
- Linux tc/netem
- Wireshark, TShark, and tcpdump
- Git and GitHub

## 3. Network Architecture

The project uses eight Docker containers connected through three networks.

| Network | Subnet | Purpose |
|---|---|---|
| Subnet A | 172.28.10.0/24 | Client A |
| Transit | 172.28.20.0/24 | Routers and servers |
| Subnet C | 172.28.30.0/24 | Client B |

### Docker Containers and IP Addresses

| Container | IP Address | Purpose |
|---|---|---|
| client-a | 172.28.10.10 | First WebRTC client |
| r1 | 172.28.10.1, 172.28.20.1 | Linux Router 1 |
| r2 | 172.28.20.2, 172.28.30.1 | Linux Router 2 |
| client-b | 172.28.30.10 | Second WebRTC client |
| flask | 172.28.20.10 | Web application |
| signaling | 172.28.20.11 | WebSocket signaling |
| secure-proxy | 172.28.20.12 | HTTPS and WSS |
| turn | 172.28.20.13 | STUN/TURN server |

### Network Topology Diagram

![Network Topology](docs/network-topology.png)

For complete subnet details, static routes and traffic flows, see [ARCHITECTURE.md](ARCHITECTURE.md).

### Routing Configuration

Router R1 connects Subnet A with the transit network.

Router R2 connects the transit network with Subnet C.

Static routes enable Client A and Client B to communicate through both routers.

## 4. Communication Protocols

| Protocol | Purpose |
|---|---|
| IPv4 | Addressing and routing |
| ICMP | Connectivity and latency testing |
| TCP | Reliable communication |
| HTTPS/TLS | Secure web access |
| WSS | Secure signaling |
| STUN | Connectivity discovery |
| TURN | Relayed WebRTC traffic |
| ICE | Connection establishment |
| DTLS | WebRTC transport security |
| SRTP | Encrypted real-time audio |

## 5. Important Service Ports

| Service | Port | Transport |
|---|---|---|
| HTTPS Proxy | 5000 | TCP/TLS |
| WSS Proxy | 8765 | TCP/TLS |
| Coturn | 3478 | UDP/TCP |
| TURN Relay | 49160-49200 | UDP |

## 6. Application Features

- User registration and authentication
- Persistent user and conversation data
- Online user presence
- Real-time two-way text messaging
- WebRTC voice calling
- Simultaneous voice and text communication
- Secure WebSocket signaling
- STUN/TURN relay connectivity
- WebRTC Experiment Lab
- Network performance and protocol analysis


## 7. System Requirements

The project was tested on Ubuntu Linux 24.04 using VirtualBox.

Required software:

- Docker Engine
- Docker Compose plugin
- Python 3
- Google Chrome
- Linux iproute2 and util-linux
- tcpdump and Wireshark
- TShark for packet inspection

## 8. Project Configuration

The deployment uses four Docker Compose files:

- compose.yaml
- compose.app.yaml
- compose.proxy.yaml
- compose.turn.yaml

Application source files are located in the app-src directory.

The runtime directory contains local application configuration, TLS certificates, and TURN server settings.

Actual runtime secrets, private keys, databases, and credentials are excluded from GitHub.

A fresh installation requires local runtime configuration and TLS certificate setup before startup.

## 9. Starting the Configured Project

Open Ubuntu Terminal and navigate to the project directory.

Run: `cd ~/CN-CLO3-Docker-Topology`

Start the complete Docker topology:

`bash start-lab.sh`

This starts eight Docker containers and applies the required static routes.

Expected completion message:

`SUCCESS: All 8 containers ready`

Launch both isolated Chrome clients:

`bash launch-browsers.sh`

The application URL is:

`https://172.28.20.12:5000`

The test browsers require the locally trusted TLS certificate authority.

## 10. Docker Verification

List the containers:

`sudo docker compose ps`

Check Docker service:

`systemctl is-active docker`

Inspect Router R1 routing table:

`sudo docker compose exec -T r1 ip route`

Inspect Router R2 routing table:

`sudo docker compose exec -T r2 ip route`

## 11. Network Connectivity Testing

Test connectivity from Client A to Client B:

`sudo docker compose exec -T client-a ping -c 4 172.28.30.10`

Test connectivity from Client B to Client A:

`sudo docker compose exec -T client-b ping -c 4 172.28.10.10`

Both tests should succeed when routing is configured correctly.

## 12. Network Impairment Testing

The live-tests.sh script configures Linux tc/netem on Router R1.

Available modes include baseline, delay100, delay200, loss2, loss5, limit1m, combined, and reset.

Apply a 100 ms delay:

`bash live-tests.sh delay100`

Apply 2 percent random packet loss:

`bash live-tests.sh loss2`

Restore the normal network:

`bash live-tests.sh reset`

These impairments affect traffic leaving the selected R1 interface.


## 13. Experimental Evaluation

The project includes nine controlled network measurements.

Three network conditions were tested:

- Baseline without artificial impairment
- 100 ms additional delay
- 2 percent configured random packet loss

Each condition was evaluated three times with 100 ICMP
echo requests per measurement.

### Experimental Results

| Condition | Mean RTT | Mean Packet Loss |
|---|---:|---:|
| Baseline | 0.101 ms | 0% |
| 100 ms Delay | 100.722 ms | 0% |
| 2% Packet Loss | 0.118 ms | 2% |

The results demonstrate the effects of artificial
network impairments on routed ICMP communication.

These results do not directly measure WebRTC audio quality.

Detailed methodology, statistics and limitations:

[Experimental Evaluation](docs/EXPERIMENTAL_EVALUATION.md)

Individual measurement CSV:

evidence/experiments/network-evaluation-9-runs.csv

Statistical summary CSV:

evidence/experiments/network-evaluation-summary.csv

## 14. Packet Capture Evidence

Real packet captures were collected using tcpdump
and analyzed with TShark and Wireshark.

Captured protocol exchanges include:

- ICMP Echo Requests and Echo Replies
- HTTPS/TLS Client Hello and Server Hello
- Secure WebSocket TLS handshake
- STUN Binding Request and Success Response
- TURN Allocate authentication challenge
- Bidirectional TURN ChannelData traffic

Chrome WebRTC Internals was used to verify:

- ICE connection establishment
- Selected TURN relay candidates
- UDP relay transport
- Connected DTLS transport
- Incoming and outgoing audio statistics

Packet captures are stored in:

evidence/pcapng/

Annotated screenshots are stored in:

evidence/screenshots/

## 15. Repository Structure

- app-src/ : Application source code
- docs/ : Architecture diagrams and evaluation documentation
- evidence/application/ : Application test logs
- evidence/experiments/ : Experimental measurements and CSV data
- evidence/pcapng/ : Network packet captures
- evidence/routing/ : Routing tables and traceroute evidence
- evidence/screenshots/ : Wireshark and WebRTC screenshots
- compose.yaml : Base Docker topology
- compose.app.yaml : Application services
- compose.proxy.yaml : Secure proxy service
- compose.turn.yaml : Coturn service
- start-lab.sh : Complete topology startup
- launch-browsers.sh : Isolated Chrome clients
- live-tests.sh : Network impairment tests
- run-evaluation-9.sh : Automated nine-run evaluation
- ARCHITECTURE.md : Complete network addressing plan
- README.md : Project setup and documentation

## 16. Security

The repository excludes sensitive runtime information,
including private TLS keys, application secrets,
TURN authentication secrets and local databases.

TLS protects HTTPS and WSS traffic.

WebRTC uses ICE, DTLS and encrypted real-time media.

TURN authentication controls relay allocation.

A final source-code and evidence security review
is required before publishing the repository.

## 17. Reproducibility

The startup instructions in this README apply to the
previously configured Ubuntu laboratory environment.

A fresh deployment additionally requires generation
of local TLS certificates, environment configuration
and TURN server settings.

Private runtime credentials are not distributed.

Configuration templates and clean-install instructions
must be completed before claiming full reproducibility.

## 18. AI Assistance Disclosure

AI assistance was used for implementation guidance,
troubleshooting, command preparation, test planning,
documentation and analysis support.

All reported measurements were obtained from commands
executed in the actual Ubuntu/Docker environment.

AI-generated explanations and documentation were
reviewed against the project's recorded test results.

## 19. Academic Submission

Computer Networks CLO-3 Project

Project: Real-Time Communication System 2.0

Submission deliverables include:

- Project proposal PDF
- Architecture diagram and addressing plan
- Working proof of concept
- Packet capture files and annotated screenshots
- Experimental evaluation
- Technical report PDF
- GitHub repository
- Demonstration video
- AI assistance disclosure

