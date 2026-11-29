# Installation and Reproducibility Guide

## Real-Time Communication System 2.0

This guide describes how to prepare the Ubuntu Docker
environment for the Computer Networks CLO-3 project.

## 1. System Requirements

Recommended operating system:
Ubuntu Linux 24.04 LTS.

Required software:

- Docker Engine
- Docker Compose plugin
- Python 3
- Google Chrome
- Git
- OpenSSL
- iproute2 and util-linux

Recommended network tools:

- Wireshark
- TShark
- tcpdump
- ping and traceroute

## 2. Download the Project

After the project is published to GitHub, clone it
using the repository URL.

Repository:
https://github.com/MujtabaQureshiii/CN-RealTime-Communication-System

Clone into the expected project directory:

git clone https://github.com/MujtabaQureshiii/CN-RealTime-Communication-System.git CN-CLO3-Docker-Topology

Enter the project directory:

cd CN-CLO3-Docker-Topology

## 3. Prepare Runtime Directories

Create these directories in a fresh installation:

mkdir -p runtime/tls runtime/instance

## 4. Prepare Application Configuration

Copy the public template:

cp examples/app.env.example runtime/app.env

Edit runtime/app.env and replace the placeholder secrets
with strong, independently generated random values.

Keep FLASK_HOST, FLASK_PORT, SIGNALING_PORT, TURN_HOST
and TURN_PORT consistent with the Docker topology.

## 5. Prepare TURN Configuration

Copy the public Coturn template:

cp examples/turnserver.docker.conf.example runtime/turnserver.docker.conf

Replace the static-auth-secret placeholder.

The TURN_SECRET value in runtime/app.env must match the
static-auth-secret value in the Coturn configuration.

Do not commit actual secrets, credentials, databases
or private TLS keys to GitHub.


## 6. Generate Local TLS Certificates

This section is for a fresh installation only.

Do not regenerate certificates in an already configured
working laboratory unless certificate replacement is intended.

Create the runtime TLS directory:

`mkdir -p runtime/tls`

Generate a new local certificate authority:

`openssl req -x509 -newkey rsa:3072 -noenc -sha256 -days 3650 -keyout runtime/tls/ca.key -out runtime/tls/ca.crt -subj "/CN=CN-Lab-Local-CA" -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign"`

Generate the server private key and certificate request:

`openssl req -newkey rsa:2048 -noenc -keyout runtime/tls/server.key -out runtime/tls/server.csr -subj "/CN=172.28.20.12"`

Create the server certificate extensions:

`printf 'subjectAltName=IP:172.28.20.12\nextendedKeyUsage=serverAuth\nbasicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\n' > runtime/tls/server.ext`

Sign the server certificate using the local CA:

`openssl x509 -req -in runtime/tls/server.csr -CA runtime/tls/ca.crt -CAkey runtime/tls/ca.key -CAcreateserial -out runtime/tls/server.crt -days 365 -sha256 -extfile runtime/tls/server.ext`

Verify the certificate:

`openssl verify -CAfile runtime/tls/ca.crt runtime/tls/server.crt`

Verify the Subject Alternative Name:

`openssl x509 -in runtime/tls/server.crt -noout -ext subjectAltName`

The certificate must include IP Address:172.28.20.12.

Nginx uses the same server certificate for HTTPS on port
5000 and secure WebSocket connections on port 8765.

Keep ca.key and server.key private. Never upload them to GitHub.

## 7. Browser Certificate Trust

The local certificate authority must be trusted by the
isolated Chrome browser profiles before HTTPS and WSS testing.

Trust only the CA generated for this controlled lab.
Do not disable browser certificate verification.

The exact Chrome profile configuration is documented
in the following installation steps.


## 8. Configure Chrome Certificate Trust

The application uses a private certificate authority
created for this local laboratory.

Chrome must trust the local CA certificate before
connecting to the HTTPS and WSS services.

Install the NSS certificate utility if necessary:

`sudo apt install -y libnss3-tools`

Create the NSS database directory:

`mkdir -p "$HOME/.pki/nssdb"`

If the NSS database is not initialized, initialize it:

`certutil -N --empty-password -d sql:"$HOME/.pki/nssdb"`

If the database already exists, skip initialization.

Import the lab certificate authority:

`certutil -A -d sql:"$HOME/.pki/nssdb" -n "CN-Lab-Local-CA" -t "C,," -i runtime/tls/ca.crt`

Check the installed certificate:

`certutil -L -d sql:"$HOME/.pki/nssdb"`

Restart Chrome after importing the CA certificate.

The browser launcher uses separate profiles:

- CN-Browser-Client-A
- CN-Browser-Client-B

Only trust the CA from this controlled lab.

## 9. Start the Docker Laboratory

Start Docker if it is not already running:

`sudo systemctl start docker`

Enter the cloned project directory.

Start all eight Docker containers:

`bash start-lab.sh`

The startup script also configures the required
static routes for the application services.

Expected result:

SUCCESS: All 8 containers ready

## 10. Launch the Client Browsers

Run:

`bash launch-browsers.sh`

This opens two separate Chrome instances using
isolated client network namespaces.

The application address is:

https://172.28.20.12:5000

Register or log in using separate test accounts.

Do not use real personal credentials for testing.


## 11. Verify Docker Services

After starting the lab, inspect the containers:

`sudo docker compose -f compose.yaml -f compose.app.yaml -f compose.proxy.yaml -f compose.turn.yaml ps`

All eight services should be running:

- r1
- r2
- client-a
- client-b
- flask
- signaling
- secure-proxy
- turn

## 12. Verify Network Routing

Check Router R1:

`sudo docker compose exec -T r1 ip route`

Check Router R2:

`sudo docker compose exec -T r2 ip route`

Test Client A to Client B:

`sudo docker compose exec -T client-a ping -c 4 172.28.30.10`

Test Client B to Client A:

`sudo docker compose exec -T client-b ping -c 4 172.28.10.10`

Both connectivity tests should succeed.

## 13. Verify Application and WebRTC

Open the application in both isolated browsers.

Log in using separate test accounts.

Verify the following features:

- User authentication
- Online presence
- Bidirectional messaging
- Conversation history
- WebRTC voice calling
- Secure WebSocket signaling
- TURN relay connectivity

For TURN verification, inspect the selected ICE
candidate pair in chrome://webrtc-internals.

A successful relay test should show a selected
candidate with candidateType=relay.

## 14. Reproduce Network Experiments

Run the automated experimental evaluation:

`bash run-evaluation-9.sh`

This performs nine ICMP measurement runs:

- Three baseline runs
- Three runs with 100 ms delay
- Three runs with 2 percent configured loss

Results are saved in evidence/experiments/.

Restore normal networking if necessary:

`bash live-tests.sh reset`

## 15. Troubleshooting

If Docker is inactive:

`sudo systemctl start docker`

If containers are stopped:

`bash start-lab.sh`

If network communication fails, inspect both
router routing tables and container IP addresses.

If Chrome reports certificate errors, verify
the local CA trust and the server certificate SAN.

If WebRTC fails, inspect the WSS connection,
microphone permissions, ICE candidates and
TURN configuration.

Never upload runtime secrets or private keys.

## 16. Reproducibility Limitations

These instructions document the tested Ubuntu
laboratory configuration.

A completely fresh installation must also install
Docker Engine, the Docker Compose plugin and the
required Ubuntu networking utilities.

Refer to the official Docker Ubuntu installation
guide: https://docs.docker.com/engine/install/ubuntu/

The clean-install procedure must be tested on a
separate environment before full reproducibility
can be claimed.

