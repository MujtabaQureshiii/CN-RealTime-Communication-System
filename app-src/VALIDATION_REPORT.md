# Validation report — build-time checks versus live tests

This report is intentionally candid. **A source-code implementation is not proof that every network scenario works on the user's Windows laptop.**

## Implemented source components

1. Node.js authenticated `ws` signaling server: join, offer, answer, candidate, hangup, reject, disconnect cleanup.
2. RTCDataChannel: caller-created ordered text channel, recipient event handler, fallback to Flask chat outside WebRTC connection.
3. coturn TURN: example server config and HMAC time-limited credentials produced by Flask.
4. Forced TURN: relay-only `iceTransportPolicy`, toggle before calls.
5. WebRTC getStats(): RTT, jitter, packet loss, outgoing bitrate, candidate path, connection state.
6. Direct-vs-TURN comparison: selectable modes, record samples, export CSV (manual side-by-side comparison required).
7. Network impairment: Linux netem shell scripts for allowed loss/delay values (must execute on actual Linux network test path).
8. Wireshark: capture instructions and display filters (requires external desktop Wireshark and actual packet captures).
9. Setup/ICE timings: performance.now() instrumentation and live UI fields.
10. Self-hosted coturn STUN configured alongside the existing public STUN fallback.

## Automated verification

- Python syntax compilation (`app.py`) and JavaScript syntax checks (`node --check`) can be run without dependencies.
- `RUN_TESTS.bat`: Flask HTTP/login/token tests plus Node token verification tests, once Python/npm dependencies have been installed.
- **Not yet validated here:** browser microphone/voice flow, TURN in a real deployment, packet captures, Linux tc experiments, Windows Device Guard compatibility, and complete end-to-end compatibility.

## Test results in the build environment

| Test | Result | Scope |
|---|---|---|
| `python -m py_compile app.py launch.py configure_env.py` | PASS | Python syntax only |
| `node --check signaling/server.js` | PASS | Node syntax only |
| `node --check static/webrtc_extensions.js` | PASS | Browser extension JavaScript syntax only |
| `node --check` on extracted inline script from `chat.html` | PASS | Browser inline JavaScript syntax only |
| `node --test signaling/test.js` | 2 PASS | Signed token acceptance, expiry and tamper rejection |
| `python -m unittest tests/test_source_layout.py -v` | 4 PASS | File existence and proposed implementation hooks; not functionality |
| `npm install` in build environment | BLOCKED (download timed out) | `ws` package not locally installed; must install on Windows |
| Flask runtime tests | NOT RUN | Flask modules not available in build environment |
| Browser voice / DataChannel / TURN | NOT RUN | Requires running Flask + Node and real browser microphone/network |
| Linux netem and Wireshark captures | NOT RUN | Requires configured VM/interface and capture tools |
| Device Guard Windows validation | NOT RUN | Requires user's actual laptop |

**Acceptance status: source delivery candidate; not a fully verified production or demonstration build.** Run tests on the target PC and save their actual outputs before claiming all nine features work.
