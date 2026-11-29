"""Generate project-local development secrets without altering Windows security settings."""
from pathlib import Path
import secrets
root=Path(__file__).resolve().parent
file=root/'.env'
if file.exists():
    print('Existing .env preserved')
else:
    file.write_text('FLASK_SECRET_KEY='+secrets.token_hex(32)+'\nSIGNALING_SECRET='+secrets.token_hex(32)+'\nFLASK_HOST=127.0.0.1\nFLASK_PORT=5000\nSIGNALING_PORT=8765\nTURN_HOST=\nTURN_PORT=3478\nTURN_SECRET=\n')
    print('Generated local .env; keep it private.')
