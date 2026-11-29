Real-Time Communication System 2.0 — Network Topology
===================================================

Files:
- network-topology.png  : High-resolution figure for report and GitHub
- network-topology.svg  : Scalable vector image
- network-topology.dot  : Editable Graphviz source

To edit and regenerate on Ubuntu:
  sudo apt-get install -y graphviz  # only if 'dot' is unavailable
  dot -Tpng -Gdpi=170 network-topology.dot -o network-topology.png
  dot -Tsvg network-topology.dot -o network-topology.svg

Documented current CLO-3 Docker network:
Subnet A: 172.28.10.0/24 (Client A .10, R1 .1)
Transit: 172.28.20.0/24 (R1 .1, R2 .2, Flask .10, Node .11, Nginx .12, Coturn .13)
Subnet C: 172.28.30.0/24 (R2 .1, Client B .10)

Service endpoints:
Nginx HTTPS 172.28.20.12:5000 and WSS :8765
Flask/Socket.IO 172.28.20.10:5000
Node signaling 172.28.20.11:8765
Coturn STUN/TURN 172.28.20.13:3478, relay UDP range 49160-49200

Source: Docker lab configuration verified during project implementation.
This documents the Docker two-client topology; physical two-laptop deployment is separate and on hold.
