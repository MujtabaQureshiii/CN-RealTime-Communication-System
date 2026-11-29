import sys,unittest,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import app,create_signaling_token
class BackendTests(unittest.TestCase):
    def test_home(self):
        with app.test_client() as client:
            response=client.get('/')
            self.assertEqual(response.status_code,200)
    def test_unauthorized_config(self):
        with app.test_client() as client:
            response=client.get('/api/webrtc-config')
            self.assertEqual(response.status_code,302)
    def test_signed_token(self):
        token=create_signaling_token('alice',1000)
        self.assertEqual(len(token.split(':')[-1]),64)
    def test_registration_login(self):
        import uuid
        user='test_'+uuid.uuid4().hex[:12]
        with app.test_client() as client:
            self.assertEqual(client.post('/register',data={'username':user,'password':'test-pass-123'}).status_code,302)
            self.assertEqual(client.post('/login',data={'username':user,'password':'test-pass-123'}).status_code,302)
            self.assertEqual(client.get('/dashboard').status_code,200)
            config=client.get('/api/webrtc-config').get_json()
            self.assertTrue(config['iceServers'])
            self.assertIn('token',client.get('/api/signaling-token').get_json())
if __name__=='__main__':unittest.main()
