# Detailed Demo and Acceptance Checklist

## Local functional walkthrough (Windows)

1. Run `INSTALL_REQUIREMENTS.bat`, then `RUN_PROJECT.bat`.
2. Open http://127.0.0.1:5000 in Chrome normal as `mujtaba`; create/login account.
3. Open Chrome Incognito as `ali`; create/login account. Confirm Node signaling **Connected** on both and both appear online.
4. Send message without calling: delivery uses Flask-SocketIO. Refresh browser and observe that messages are **not persisted**: proposal does not require chat history.
5. Refresh `ali` repeatedly and check online user list stays correct after reconnection.
6. Initiate Voice Call on `mujtaba`, accept on `ali`; grant microphone. Use headphones.
7. During active call check DataChannel status **OPEN**; send text both directions. WebRTC DataChannel should be used while open.
8. Read setup time, ICE gathering time, RTT, jitter, packets lost, audio bitrate, connection state, path; record a result and export CSV.
9. End/reject call, check microphones released; reconnect/retry.
10. Test file transfer using Flask-SocketIO and check download; test a third user account.

## Direct vs TURN experiment (requires real coturn)

1. Configure coturn as in README and restart app and Node signaling.
2. Start a call with Force TURN unchecked. Wait until connected; verify selected candidate pair and record 20-30 s samples. Record and export as direct.csv.
3. Hang up both sides. Enable Force TURN on both sides before calling; start call. Verify selected candidate pair is `relay` in browser internals AND panel; record equivalent duration, export relay.csv.
4. Compare setup time, RTT, jitter, loss, bitrate. Do **not** label an auto test `direct` without inspecting the selected ICE pair.
5. If relay fails, check coturn process, `turn:` credentials, routing, firewall, NAT advertised external IP and HTTPS/WSS.

## Network impairment with Linux tc/netem

Use a disposable Linux VM/network namespace or designated test interface, **not your everyday Wi-Fi interface**, since this can disrupt connectivity. Example:

```bash
ip -br link
sudo bash infrastructure/netem_apply.sh eth0 100 2
# perform and record call for 30s
sudo bash infrastructure/netem_clear.sh eth0
```

Repeat 0,100,200 ms delays and 0,2,5% loss as proposed. A qdisc on only one interface imposes impairments in one direction only. For controlled bidirectional testing, configure both directed paths as required. Validate applied qdiscs with `tc -s qdisc show dev eth0`.

## Wireshark captures

1. Start capture on the interface carrying browser/coturn packets. Save `.pcapng` with experiment identifier.
2. Useful display filters: `stun`, `dtls`, `rtp`, `rtcp`, `udp.port == 3478`, `tcp.port == 8765`.
3. WebRTC traffic may display as UDP without being decoded automatically; DTLS-SRTP encrypts audio and data. `chrome://webrtc-internals` provides ICE candidate and media context.
4. Repeat with direct and relay modes and note STUN Binding/Allocate flows, DTLS handshake, RTP/RTCP visibility, relay endpoint, and timings. Wireshark is external and cannot be automated by this web page.

## Required manual pass evidence

- Screenshots: registration, two logged-in users, online list after refresh, messaging, call accepted, DataChannel OPEN, auto/direct ICE pair, forced relay ICE pair.
- CSV exported from network monitor for each route.
- tc command outputs for every delay/loss condition.
- Wireshark screenshots + saved pcap for STUN, DTLS, RTP/RTCP where detected.
- Windows CMD logs for both Flask and Node without exceptions.

## Risks / environment constraints

- Modern browsers require HTTPS for microphone on most LAN IPs (localhost is exempt).
- coturn with a private IP behind NAT needs correct external-IP and firewall rules.
- A single laptop with two tabs is suitable for functionality but not a convincing separate-network NAT/TURN demonstration.
- The auto/direct route might select relay; inspect candidate types.
- Self-signed TLS used for LAN should be trusted by both demo browsers.
