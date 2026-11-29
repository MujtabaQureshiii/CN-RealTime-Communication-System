# Real-Time Communication System 2.0
## Network Architecture and Addressing Plan

**Course:** CS3001 Computer Networks — Fall 2026
**Deployment:** Ubuntu 24.04, Docker Engine and Docker Compose
**Topology:** Two Linux routers, three IPv4 subnets, eight containers
**Routing:** Static IPv4 routing

## 1. Network Topology

![Network Topology](docs/network-topology.png)

Editable diagram files:
- `docs/network-topology.svg`
- `docs/network-topology.dot`

The system uses two Linux routers, R1 and R2, to connect two
isolated client subnets through a transit network containing
the application and communication servers.

## 2. Subnet Addressing Plan

| Network | IPv4 Subnet | Purpose |
|---|---|---|
| Subnet A | 172.28.10.0/24 | Client A |
| Transit | 172.28.20.0/24 | Routers and servers |
| Subnet C | 172.28.30.0/24 | Client B |

Subnet mask for all networks: 255.255.255.0

Docker bridge gateways use .254 in each subnet.
The client default routes are explicitly replaced to use
the Linux routers rather than those Docker bridge gateways.

## 3. Device and IP Addressing Table

| Device | Interface / Network | IP Address | Function |
|---|---|---|---|
| Client A | Subnet A | 172.28.10.10 | Browser client A |
| Router R1 | Subnet A | 172.28.10.1 | Client A gateway |
| Router R1 | Transit | 172.28.20.1 | Transit routing |
| Router R2 | Transit | 172.28.20.2 | Transit routing |
| Router R2 | Subnet C | 172.28.30.1 | Client B gateway |
| Client B | Subnet C | 172.28.30.10 | Browser client B |
| Flask | Transit | 172.28.20.10 | Web application |
| Node.js | Transit | 172.28.20.11 | WebRTC signaling |
| Nginx | Transit | 172.28.20.12 | HTTPS/WSS proxy |
| Coturn | Transit | 172.28.20.13 | STUN/TURN relay |

The eight containers are R1, R2, Client A, Client B,
Flask, Node.js, Nginx, and Coturn.

For the single-laptop demonstration, Chrome runs on the
Ubuntu host using separate client network namespaces.

## 4. Ports and Protocols

| Service | Protocol | Port | Purpose |
|---|---|---|---|
| Flask | HTTP | 5000 | Internal application backend |
| Nginx | HTTPS | 5000 | Secure application access |
| Node.js | WebSocket | 8765 | Internal WebRTC signaling |
| Nginx | WSS | 8765 | Secure WebRTC signaling |
| Coturn | STUN/TURN UDP/TCP | 3478 | NAT discovery and relay |
| Coturn | UDP | 49160-49200 | Configured relay port range |
| WebRTC | ICE/DTLS/SRTP | Dynamic | Peer-to-peer audio |
| Socket.IO | HTTPS/WebSocket | 5000 | Chat and application events |
| ICMP | ICMP | N/A | Ping and traceroute testing |

## 5. Static Routing

### Client A

Default route:
172.28.10.0/24 -> R1 (172.28.10.1)

### Router R1

Destination: 172.28.30.0/24
Next hop: 172.28.20.2 (R2)

### Router R2

Destination: 172.28.10.0/24
Next hop: 172.28.20.1 (R1)

### Client B

Default route:
172.28.30.0/24 -> R2 (172.28.30.1)

Transit application containers use return routes:
- 172.28.10.0/24 via 172.28.20.1
- 172.28.30.0/24 via 172.28.20.2

These routes are restored by `start-lab.sh`.

## 6. Major Communication Flows

### HTTPS Application Access

Client A -> R1 -> Nginx -> Flask

Client B -> R2 -> Nginx -> Flask

### Secure WebRTC Signaling

Client A -> R1 -> Nginx WSS -> Node.js

Client B -> R2 -> Nginx WSS -> Node.js

### Direct WebRTC Audio

Client A -> R1 -> Transit -> R2 -> Client B

Reverse audio follows the opposite path.

The selected host ICE candidates and router packet captures
were used to verify this direct routed communication.

### TURN-Relayed Communication

Client A -> R1 -> Coturn

Client B -> R2 -> Coturn

Coturn relays traffic between the peers when relay ICE
candidates are selected.

### Application Messaging and File Transfer

Flask-SocketIO handles application messaging and file events.

Chat history is stored in SQLite.
File attachments use encrypted content and persistent storage.

## 7. Network Impairment Experiments

Linux traffic control is used on R1's transit-facing interface.

Implemented conditions:
- Normal baseline
- 100 ms delay
- 200 ms delay
- 2% packet loss
- 5% packet loss
- 1 Mbps bandwidth limit
- Combined delay, loss and bandwidth restriction

Tools:
- tc netem
- tc tbf
- ping
- traceroute
- tcpdump
- iperf3
- Chrome WebRTC Internals

Saved measurements and packet traces are placed in `evidence/`.

## 8. Deployment and Reproducibility

The project uses:
- Docker Engine and Docker Compose
- Ubuntu 24.04
- Python Flask and Flask-SocketIO
- Node.js WebSocket signaling
- Nginx HTTPS/WSS proxy
- Coturn STUN/TURN server
- WebRTC browser APIs
- SQLite persistent application storage

Startup:

    bash start-lab.sh
    bash launch-browsers.sh

The Docker Compose files define the topology and services.
The startup script configures the required application return routes.

Private configuration values and TLS private keys are not
included in the public repository.

## 9. Evidence and Verification

Expected evidence locations:

- `evidence/routing/` — routing tables and traceroutes
- `evidence/pcapng/` — protocol packet captures
- `evidence/screenshots/` — annotated verification screenshots
- `evidence/experiments/` — measurements and CSV results
- `evidence/application/` — application and security evidence

Network configuration and routing were verified through
Docker inspection, ping, traceroute, and packet captures.

Direct WebRTC communication and TURN-relayed calls were
tested using Chrome WebRTC Internals.

Detailed experimental measurements and statistical summaries
will be included in the technical report.
