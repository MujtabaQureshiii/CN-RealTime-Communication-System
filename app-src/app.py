from flask import Flask, render_template, request, url_for, redirect, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_socketio import SocketIO, emit, join_room, leave_room
from werkzeug.security import generate_password_hash, check_password_hash
import os, time, hmac, hashlib, base64, secrets, json, re
from pathlib import Path

# Initialize Flask app
app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("CN_DATABASE_URI", "sqlite:///db.sqlite")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "development-only-change-this-key")
SIGNALING_SECRET = os.getenv("SIGNALING_SECRET", "development-only-signaling-secret")
TURN_SECRET = os.getenv("TURN_SECRET", "")
TURN_HOST = os.getenv("TURN_HOST", "")
TURN_PORT = int(os.getenv("TURN_PORT", "3478"))

# Initialize SocketIO with session support
# File ciphertext can be ~14 MB after encrypting a 10 MB upload.
socketio = SocketIO(app, cors_allowed_origins="*", manage_session=False,
                    max_http_buffer_size=16 * 1024 * 1024)

# Initialize database and login manager
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# Track online users
online_users = {}  # username -> set of active Socket.IO session IDs

# User model
class Users(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(250), unique=True, nullable=False)
    password = db.Column(db.String(250), nullable=False)

# Persistent message records. Stored encrypted if the browser submitted ciphertext.
class ChatMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender = db.Column(db.String(250), nullable=False, index=True)
    recipient = db.Column(db.String(250), nullable=False, index=True)
    message = db.Column(db.Text, nullable=False)
    encrypted = db.Column(db.Boolean, nullable=False, default=False)
    transport = db.Column(db.String(30), nullable=False, default='socketio')
    created_at = db.Column(db.DateTime, nullable=False, default=__import__('datetime').datetime.utcnow)


def message_payload(record):
    """Return lightweight history entries; file ciphertext is fetched on demand."""
    common = {'id': record.id, 'sender': record.sender, 'recipient': record.recipient,
              'encrypted': record.encrypted, 'transport': record.transport,
              'created_at': record.created_at.isoformat() + 'Z'}
    if record.transport == 'file':
        details = json.loads(record.message)
        return {**common, 'file_name': details['file_name'],
                'file_size': details['file_size'],
                'file_url': url_for('get_encrypted_attachment', message_id=record.id)}
    return {**common, 'message': record.message}


# File contents are already encrypted in the browser. Store ciphertext outside
# Flask's public /static directory and outside the read-only application source.
ATTACHMENT_FOLDER = Path(app.instance_path) / 'attachments'
MAX_PLAINTEXT_FILE = 10 * 1024 * 1024
MAX_ENCRYPTED_FILE = 16 * 1024 * 1024


def attachment_path(storage_key):
    if not isinstance(storage_key, str) or not re.fullmatch(r'[0-9a-f]{32}', storage_key):
        raise ValueError('Invalid attachment storage key')
    return ATTACHMENT_FOLDER / (storage_key + '.enc')

# Create database
with app.app_context():
    db.create_all()

# Load user for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    return Users.query.get(int(user_id))

# Home route
@app.route("/")
def home():
    return render_template("home.html")

# Register route
@app.route('/register', methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if Users.query.filter_by(username=username).first():
            return render_template("sign_up.html", error="Username already taken!")

        hashed_password = generate_password_hash(password, method="pbkdf2:sha256")

        new_user = Users(username=username, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()

        return redirect(url_for("login"))
    
    return render_template("sign_up.html")

# Login route
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        user = Users.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("dashboard"))
        else:
            return render_template("login.html", error="Invalid username or password")

    return render_template("login.html")

# Protected dashboard route 
@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("chat.html", username=current_user.username)

# API to get online users
@app.route("/api/users")
@login_required
def get_users():
    users = [{"username": username, "status": "online"} for username in online_users.keys()]
    return jsonify(users)

# Logout route
@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("home"))

# Node.js ws signaling uses a time-limited HMAC token derived from Flask login.
def create_signaling_token(username, at=None):
    now = int(time.time() if at is None else at)
    payload = f"{username}:{now}"
    signature = hmac.new(SIGNALING_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}:{signature}"

@app.route('/api/webrtc-config')
@login_required
def webrtc_config():
    servers = [{"urls": ["stun:stun.l.google.com:19302"]}]
    if TURN_HOST:
        servers.insert(0, {"urls": [f"stun:{TURN_HOST}:{TURN_PORT}"]})
        if TURN_SECRET:
            expiry = int(time.time()) + 3600
            user = f"{expiry}:{current_user.id}"
            digest = hmac.new(TURN_SECRET.encode(), user.encode(), hashlib.sha1).digest()
            credential = base64.b64encode(digest).decode()
            servers.append({"urls": [f"turn:{TURN_HOST}:{TURN_PORT}?transport=udp", f"turn:{TURN_HOST}:{TURN_PORT}?transport=tcp"], "username": user, "credential": credential})
    return jsonify({"iceServers": servers, "turnConfigured": bool(TURN_HOST and TURN_SECRET)})

@app.route('/api/signaling-token')
@login_required
def signaling_token():
    return jsonify({"token": create_signaling_token(current_user.username)})

@app.route('/api/messages/<peer>')
@login_required
def conversation_history(peer):
    if not Users.query.filter_by(username=peer).first():
        return jsonify({'error': 'Unknown account'}), 404
    mine = current_user.username
    messages = (ChatMessage.query.filter(
        db.or_(db.and_(ChatMessage.sender == mine, ChatMessage.recipient == peer),
               db.and_(ChatMessage.sender == peer, ChatMessage.recipient == mine))
    ).order_by(ChatMessage.id.asc()).limit(1000).all())
    return jsonify({'messages': [message_payload(m) for m in messages]})


@app.route('/api/files/<int:message_id>')
@login_required
def get_encrypted_attachment(message_id):
    """Only conversation participants may retrieve stored encrypted file data."""
    record = db.session.get(ChatMessage, message_id)
    if not record or record.transport != 'file' or current_user.username not in (record.sender, record.recipient):
        return jsonify({'error': 'Attachment not found'}), 404
    try:
        details = json.loads(record.message)
        ciphertext = attachment_path(details['storage_key']).read_text(encoding='ascii')
    except (ValueError, KeyError, OSError, UnicodeError):
        app.logger.exception('Stored attachment unavailable (message %s)', message_id)
        return jsonify({'error': 'Stored attachment unavailable'}), 404
    response = jsonify({'file_data': ciphertext})
    response.headers['Cache-Control'] = 'private, no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


@app.route('/api/messages/datachannel', methods=['POST'])
@login_required
def save_datachannel_message():
    data = request.get_json(silent=True) or {}
    recipient = data.get('recipient')
    body = data.get('message')
    if not isinstance(recipient, str) or not Users.query.filter_by(username=recipient).first():
        return jsonify({'error': 'Invalid recipient'}), 400
    if not isinstance(body, str) or not body or len(body) > 20000:
        return jsonify({'error': 'Invalid message'}), 400
    record = ChatMessage(sender=current_user.username, recipient=recipient, message=body,
                         encrypted=bool(data.get('encrypted')), transport='datachannel')
    db.session.add(record)
    db.session.commit()
    # Notify all browser sessions to refresh their saved conversation without forwarding plaintext.
    for sid in online_users.get(recipient, set()):
        socketio.emit('history_updated', {'peer': current_user.username, 'id': record.id}, to=sid)
    return jsonify(message_payload(record)), 201

# SocketIO Events
@socketio.on('connect')
def handle_connect():
    if current_user.is_authenticated:
        online_users.setdefault(current_user.username, set()).add(request.sid)
        emit('user_list', list(online_users.keys()), broadcast=True)
        print(f"[CONNECTED] {current_user.username}")

@socketio.on('disconnect')
def handle_disconnect():
    if current_user.is_authenticated and current_user.username in online_users:
        online_users[current_user.username].discard(request.sid)
        if not online_users[current_user.username]:
            del online_users[current_user.username]
        emit('user_list', list(online_users.keys()), broadcast=True)
        print(f"[DISCONNECTED] {current_user.username}")

@socketio.on('send_message')
def handle_message(data):
    if not current_user.is_authenticated:
        return
    data = data if isinstance(data, dict) else {}
    recipient, message = data.get('recipient'), data.get('message')
    if not isinstance(recipient, str) or not Users.query.filter_by(username=recipient).first():
        emit('message_error', {'reason': 'Recipient does not exist'})
        return
    if not isinstance(message, str) or not message or len(message) > 20000:
        emit('message_error', {'reason': 'Message is empty or too long'})
        return
    record = ChatMessage(sender=current_user.username, recipient=recipient, message=message,
                         encrypted=bool(data.get('encrypted')), transport='socketio')
    db.session.add(record)
    db.session.commit()
    payload = message_payload(record)
    # Deliver to *all* active browser tabs for the recipient, not one arbitrary tab.
    for sid in online_users.get(recipient, set()):
        emit('receive_message', payload, to=sid)
    emit('message_sent', payload)

@socketio.on('call_user')
def handle_call(data):
    recipient = data.get('recipient')
    offer = data.get('offer')
    
    if recipient in online_users:
        emit('incoming_call', {
            'caller': current_user.username,
            'offer': offer
        }, room=next(iter(online_users[recipient])))

@socketio.on('answer_call')
def handle_answer(data):
    caller = data.get('caller')
    answer = data.get('answer')
    
    if caller in online_users:
        emit('call_answered', {
            'answerer': current_user.username,
            'answer': answer
        }, room=next(iter(online_users[caller])))

@socketio.on('ice_candidate')
def handle_ice_candidate(data):
    recipient = data.get('recipient')
    candidate = data.get('candidate')
    
    if recipient in online_users:
        emit('ice_candidate', {
            'sender': current_user.username,
            'candidate': candidate
        }, room=next(iter(online_users[recipient])))

@socketio.on('end_call')
def handle_end_call(data):
    recipient = data.get('recipient')
    
    if recipient in online_users:
        emit('call_ended', {
            'user': current_user.username
        }, room=next(iter(online_users[recipient])))

@socketio.on('send_file')
def handle_file_transfer(data):
    if not current_user.is_authenticated:
        return
    data = data if isinstance(data, dict) else {}
    recipient = data.get('recipient')
    file_data = data.get('file_data')
    file_name = data.get('file_name')
    file_size = data.get('file_size')

    if not isinstance(recipient, str) or not Users.query.filter_by(username=recipient).first():
        emit('file_error', {'reason': 'Invalid recipient'})
        return
    if not isinstance(file_name, str):
        emit('file_error', {'reason': 'Invalid filename'})
        return
    # A filename is display metadata only, never a server filesystem path.
    file_name = file_name.replace('\\', '/').split('/')[-1].strip()
    if not file_name or len(file_name) > 255 or any(ord(c) < 32 for c in file_name):
        emit('file_error', {'reason': 'Invalid filename'})
        return
    if type(file_size) is not int or not (0 <= file_size <= MAX_PLAINTEXT_FILE):
        emit('file_error', {'reason': 'File size exceeds 10 MB or is invalid'})
        return
    if not isinstance(file_data, str) or not (24 <= len(file_data) <= MAX_ENCRYPTED_FILE):
        emit('file_error', {'reason': 'Encrypted file is missing or too large'})
        return
    try:
        # CryptoJS passphrase-AES uses a Base64-encoded OpenSSL Salted__ envelope.
        if not base64.b64decode(file_data, validate=True).startswith(b'Salted__'):
            raise ValueError('Unsupported ciphertext format')
    except (ValueError, base64.binascii.Error):
        emit('file_error', {'reason': 'Invalid encrypted file data'})
        return

    storage_key = secrets.token_hex(16)
    path = attachment_path(storage_key)
    record = ChatMessage(
        sender=current_user.username, recipient=recipient,
        message=json.dumps({'file_name': file_name, 'file_size': file_size,
                            'storage_key': storage_key}),
        encrypted=True, transport='file')
    try:
        ATTACHMENT_FOLDER.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Exclusive creation avoids overwriting a stored attachment.
        with path.open('x', encoding='ascii') as output:
            output.write(file_data)
        path.chmod(0o600)
        db.session.add(record)
        db.session.commit()
    except Exception:
        db.session.rollback()
        path.unlink(missing_ok=True)
        app.logger.exception('Could not store encrypted attachment')
        emit('file_error', {'reason': 'Could not save attachment. Please try again.'})
        return

    payload = message_payload(record)
    # Keep the original live encrypted-file delivery event for compatibility.
    for sid in online_users.get(recipient, set()):
        emit('receive_file', {**payload, 'file_data': file_data}, to=sid)
    emit('file_sent', payload)

if __name__ == "__main__":
    socketio.run(app, host=os.getenv('FLASK_HOST', '127.0.0.1'), port=int(os.getenv('FLASK_PORT', '5000')), debug=False, allow_unsafe_werkzeug=True)