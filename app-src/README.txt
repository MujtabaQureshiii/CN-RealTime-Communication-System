CN Real-Time Communication System 2.0 — Combined Chat Fix
========================================================

THIS PACKAGE FIXES BOTH:
1. File attachments disappearing after later messages or page refresh.
2. Chat message input / Send bar moving out of view during long conversations.

CONTENTS AND DESTINATIONS:
  app.py              -> ~/CN-CLO3-Docker-Topology/app-src/app.py
  templates/chat.html -> ~/CN-CLO3-Docker-Topology/app-src/templates/chat.html

No CSS replacement is needed. The layout correction is a small scoped style
inside chat.html, designed to work with the application's existing chat.css.

THE TWO FIXES:
- Files are encrypted by the existing browser-side routine and their ciphertext
  is saved under persistent /app/instance/attachments/ (the Docker bind mount
  ~/CN-CLO3-Docker-Topology/runtime/instance/attachments/).
- Each attachment gets a metadata entry in the existing ChatMessage table.
  The existing database schema is reused; no migration/reset needed.
- Sender and recipient can see attachment cards after refresh and can download
  saved files. The encrypted download endpoint checks the logged-in user is
  one of the two conversation participants.
- Message history becomes independently scrollable, while the input composer
  and Send button stay within the viewport. Also handles long conversations
  when many messages are rendered.
- The other existing application and WebRTC features were not intentionally
  changed. Your original Windows app is not altered by this installation.

INSTALL IN UBUNTU (BEFORE RUNNING: end any active voice calls)
========================================================
1. Download CN_Combined_Chat_Fixes.zip INTO Ubuntu's ~/Downloads directory.
   If using Windows, copy the downloaded ZIP into the Ubuntu VM's Downloads
   directory first.

2. BACK UP the existing two source files:

   cd ~/CN-CLO3-Docker-Topology
   mkdir -p backup-before-combined-chat-fix/templates
   cp -p app-src/app.py backup-before-combined-chat-fix/app.py
   cp -p app-src/templates/chat.html backup-before-combined-chat-fix/templates/chat.html

3. REPLACE, CHECK PYTHON SYNTAX, RESTART FLASK, REAPPLY ROUTES:

   cd ~/CN-CLO3-Docker-Topology
   python3 -m zipfile -e "$HOME/Downloads/CN_Combined_Chat_Fixes.zip" app-src
   python3 -m py_compile app-src/app.py
   sudo docker compose -f compose.yaml -f compose.app.yaml -f compose.proxy.yaml -f compose.turn.yaml restart flask
   bash start-lab.sh

   Expected ending: SUCCESS: All 8 containers ready

4. In Chrome Client A and Client B refresh https://172.28.20.12:5000,
   using Ctrl+Shift+R, then log in if needed.

CHECK BOTH BUG FIXES:
=====================
A. File history
- Client A sends a small TXT file to Client B.
- Client B downloads it, and both users send several text messages.
- Refresh both browsers and reopen the conversation.
- The attachment card still appears in history and downloads for each user.
- Repeat from Client B to Client A.
- Try to download the saved file while signed in as an unrelated account:
  it must be denied.

B. Long chat layout
- Keep the chat window open and send many messages, or reopen an existing
  conversation with a long history.
- The Send button / message input remains visible at the bottom.
- Only the conversation message list scrolls; new messages scroll into view.
- Existing floating Network Monitor and WebRTC Experiment Lab may overlap
  the bottom of the screen when expanded. Minimize those panels if necessary.

C. Quick regression
- Confirm text messages work, and direct/TURN voice calls connect after
  deployment. No Docker router or TURN configuration needs editing.

NOTE: Old attachments that were never saved by the old relay-only version
cannot be recovered automatically. Only new uploads after this fix persist.

SECURITY / DATA:
- The original application's browser encryption key remains unchanged;
  it is embedded in the client-side source and is NOT production-grade secret
  storage. This package does not redesign the cryptographic protocol.
- Keep runtime/instance (db.sqlite AND attachments) backed up together.
- Never upload runtime/app.env, runtime/instance, or runtime/tls private keys.
- Do not use `docker compose down -v` or `--remove-orphans` for this update.

ROLLBACK (IF NECESSARY):
========================
  cd ~/CN-CLO3-Docker-Topology
  cp -p backup-before-combined-chat-fix/app.py app-src/app.py
  cp -p backup-before-combined-chat-fix/templates/chat.html app-src/templates/chat.html
  sudo docker compose -f compose.yaml -f compose.app.yaml -f compose.proxy.yaml -f compose.turn.yaml restart flask
  bash start-lab.sh

  Saved encrypted files in runtime/instance/attachments are left untouched;
  the older app simply won't show the new attachment metadata.

VALIDATION BEFORE DELIVERY:
- Python `py_compile` passed.
- Browser inline JavaScript syntax check passed.
- Isolated attachment save/history/authorization tests passed.
- Headless Chromium simulated 150 messages and verified the input composer
  remained visible while the message list scrolled at 1366x768, 900x500,
  and 430x650 viewport sizes.
- Live testing inside your Ubuntu VM is still required.
