# Real-Time Communication System 2.0 — CN Proposal Extension

This package continues the **original uploaded Flask-SocketIO web project** and adds an authenticated Node.js `ws` signaling server, WebRTC DataChannel text, optional coturn TURN relay, forced relay, WebRTC `getStats()` measurements, call setup/ICE timers, and Linux/Wireshark experiment resources.

## Windows quickstart

1. Install **Python 3.14.x** and **Node.js LTS (with npm)**. Browser Chrome/Edge and microphone needed for voice. Internet needed once for pip/npm.
2. Extract the ZIP to a writable folder (e.g., `C:\CN_Project`). Do not use Run as Administrator unless your institution explicitly requires it.
3. Double-click `INSTALL_REQUIREMENTS.bat` once. It creates `.venv`, installs web dependencies, attempts pure-Python SQLAlchemy for restrictive Application Control environments, installs `ws` with npm, generates private `.env`, and runs smoke tests.
4. Double-click `RUN_PROJECT.bat`. Keep CMD open. The launcher starts both Node.js signaling (port 8765) and Flask (port 5000).
5. Open http://127.0.0.1:5000 in two browser profiles (normal + Incognito); register separate users, start a voice call, accept, and send messages over the DataChannel once it opens.
6. Before a call, messages use the original Flask-SocketIO transport. During a connected WebRTC call, open DataChannel sends text peer-to-peer. The UI indicates the transport.

**Important:** These are runtime setup instructions, not evidence that external TURN service or multi-device voice calling has been verified. See `TESTING_AND_DEMO.md` and `VALIDATION_REPORT.md`.

## TURN server (Linux VM or VPS required)

1. Use a Linux host/VM reachable by both clients with coturn installed (or Docker installed on Linux). Copy `infrastructure/turnserver.conf.example` to `infrastructure/turnserver.conf`.
2. Replace the shared secret; set `TURN_HOST` to the reachable server IP or DNS and `TURN_SECRET` in local `.env` to the **same secret** as coturn `static-auth-secret`.
3. Open UDP/TCP 3478 and relay ports UDP 49160-49200 on that host/firewall. With NAT, forward the ports and configure `external-ip` in coturn.
4. Start `docker compose -f infrastructure/docker-compose.yml up -d` **on Linux**, or `turnserver -c infrastructure/turnserver.conf` if installed directly.
5. Restart `RUN_PROJECT.bat`, reload both browsers. Confirm the experiment panel reports TURN configured. Check Force TURN relay before initiating call; verify selected ICE pair is `relay`, using chrome://webrtc-internals and browser getStats. A configured TURN server does not alone prove the relay path works.

For another computer on the same LAN, set `FLASK_HOST=0.0.0.0` in `.env`, use the host IP in the browser and allow port 5000 and 8765. WebRTC microphone permission on a non-localhost IP typically requires HTTPS (secure context); use HTTPS reverse proxy with WSS for realistic multi-laptop demonstrations. Do not expose development Flask publicly.

## Optional legacy TCP audio

The original `socket_app/` is retained, except original TLS keys which have been removed for security. Legacy PyAudio dependencies are in `requirements-legacy-socket.txt` and are not required for browser WebRTC. Legacy Python socket scripts are separate from the proposal's browser architecture.

## Architecture & limitations

- Login + registered users: Flask / SQLite (new local DB initialized automatically).
- Existing original text/file transfer: Flask-SocketIO; *not persisted* across reload. Calls and message transport are not an offline message queue.
- New signaling: Node `ws`, signed short-lived token issued from logged-in Flask session, messages offer/answer/candidate/hangup/reject.
- WebRTC: microphone and secured DTLS-SRTP media; RTCDataChannel text is encrypted by WebRTC transport. The original CryptoJS demo key is hard-coded; do not treat it as production secure end-to-end encryption.
- STUN/TURN: existing public STUN plus optional self-hosted coturn; relay tests require a configured running server.
- Measurement: per-call stats from `RTCPeerConnection.getStats()`, selected ICE path, RTT, inbound jitter/loss, outgoing audio bitrate, call setup, and ICE gathering. Measurements are sample estimates and browser availability varies.
- Wireshark captures and controlled impairments are performed outside the browser using supplied guide + Linux scripts, not automatically by Windows BAT.
- User refresh online status corrected to track multiple socket connections per login and only remove the disconnected socket.
- `.env`, SQLite databases, Windows virtualenv, and original private keys are excluded from distribution. The user's original databases are not migrated automatically.
