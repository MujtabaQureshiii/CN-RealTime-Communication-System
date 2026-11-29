"""Dependency-free package integrity checks. Not network/browser acceptance tests."""
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class SourceLayoutTests(unittest.TestCase):
    def test_existing_app_preserved(self):
        app=(ROOT/'app.py').read_text()
        for path in ['templates/login.html','templates/chat.html','socket_app/server.py','socket_app/voice_server.py']:
            self.assertTrue((ROOT/path).is_file(),path)
        for event in ["@socketio.on('send_message')","@socketio.on('send_file')","@socketio.on('connect')"]:
            self.assertIn(event,app)
    def test_new_signaling_and_p2p(self):
        node=(ROOT/'signaling/server.js').read_text()
        client=(ROOT/'static/webrtc_extensions.js').read_text()
        for cmd in ["'join'","'offer'","'answer'","'candidate'","'hangup'","'reject'"]:
            self.assertIn(cmd,node)
        self.assertIn('createDataChannel',client)
        self.assertIn('ondatachannel',client)
    def test_turn_and_monitoring(self):
        app=(ROOT/'app.py').read_text()
        client=(ROOT/'static/webrtc_extensions.js').read_text()
        self.assertIn('TURN_SECRET',app)
        self.assertIn("'relay'",client)
        self.assertIn('getStats()',client)
        self.assertIn('performance.now()',client)
        self.assertIn('exportExperiments',client)
    def test_experiments(self):
        for file in ['infrastructure/netem_apply.sh','infrastructure/netem_clear.sh','infrastructure/turnserver.conf.example','TESTING_AND_DEMO.md']:
            self.assertTrue((ROOT/file).is_file())
        guide=(ROOT/'TESTING_AND_DEMO.md').read_text()
        self.assertIn('Wireshark',guide)
        self.assertIn('0,2,5%',guide)
if __name__=='__main__':unittest.main()
