"""One command launcher for Flask and Node signaling."""
from pathlib import Path
import os, subprocess, sys, time, socket
root=Path(__file__).resolve().parent
config=root/'.env'
if not config.exists():
    subprocess.check_call([sys.executable,str(root/'configure_env.py')])
env=os.environ.copy()
for line in config.read_text().splitlines():
    if not line.strip() or line.lstrip().startswith('#') or '=' not in line:continue
    key,value=line.split('=',1)
    env[key.strip()]=value.strip()
node=subprocess.Popen(['node','server.js'],cwd=root/'signaling',env=env)
try:
    for i in range(35):
        if node.poll() is not None:
            raise RuntimeError('Signaling server exited; check Node.js / npm install.')
        try:
            with socket.create_connection(('127.0.0.1',int(env.get('SIGNALING_PORT','8765'))),timeout=.2):break
        except OSError:time.sleep(.1)
    else:
        raise RuntimeError('Signaling server did not open its port.')
    print('CN signaling is ready; Flask starting on port '+env.get('FLASK_PORT','5000'),flush=True)
    subprocess.run([sys.executable,str(root/'app.py')],cwd=root,env=env,check=True)
finally:
    node.terminate()
    try:node.wait(timeout=4)
    except subprocess.TimeoutExpired:node.kill()
