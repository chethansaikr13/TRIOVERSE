import http.server
import socketserver
import json
import sqlite3
import os
import mimetypes
from urllib.parse import urlparse

PORT = 5000
DB = 'nic.db'
UPLOAD_FOLDER = 'videos'
AUDIO_FOLDER = 'audios'

# --- Set absolute paths ---
BASE_DIR = os.path.abspath(r"C:\Users\megan\OneDrive\Documents\megana hackathon")
STATIC_DIR = os.path.join(BASE_DIR, 'static')
UPLOAD_FOLDER = os.path.join(BASE_DIR, UPLOAD_FOLDER)
AUDIO_FOLDER = os.path.join(BASE_DIR, AUDIO_FOLDER)

# --- Create directories if they don't exist ---
for folder in [UPLOAD_FOLDER, AUDIO_FOLDER]:
    if not os.path.exists(folder):
        os.makedirs(folder)

# --- Database initialization ---
def init_db():
    try:
        with sqlite3.connect(DB) as conn:
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS progress 
                         (id TEXT PRIMARY KEY, data TEXT, updated INTEGER)''')
            c.execute('''CREATE TABLE IF NOT EXISTS ieps 
                         (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, goals TEXT, timestamp INTEGER)''')
            c.execute('''CREATE TABLE IF NOT EXISTS stories 
                         (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, text TEXT, timestamp INTEGER)''')
            c.execute('''CREATE TABLE IF NOT EXISTS videos 
                         (id INTEGER PRIMARY KEY AUTOINCREMENT, filename TEXT, path TEXT, description TEXT)''')
            c.execute('''CREATE TABLE IF NOT EXISTS audios 
                         (id INTEGER PRIMARY KEY AUTOINCREMENT, filename TEXT, path TEXT, description TEXT)''')
            conn.commit()
    except Exception as e:
        print(f"DB initialization error: {e}")

init_db()

# --- QA dictionary ---
qa = {
    "hi": "Hello! I'm here to help you with your studies...",
    "default": "Sorry, I don't have an answer for that question..."
}

# --- Helper functions ---
def normalize_question(text):
    return text.lower().strip().replace(r'[?.!]+$', '').replace(r'\s+', ' ')

def secure_filename(filename):
    return ''.join(c for c in filename if c.isalnum() or c in ('.', '_', '-')).rstrip()

CHUNK_SIZE = 64 * 1024  # 64 KB for sending files

# --- HTTP request handler ---
class RequestHandler(http.server.BaseHTTPRequestHandler):
    def set_cors_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def do_OPTIONS(self):
        self.send_response(200)
        self.set_cors_headers()
        self.end_headers()

    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        # --- API route for progress ---
        if path.startswith('/sync/progress/'):
            id = path[len('/sync/progress/'):]
            try:
                with sqlite3.connect(DB) as conn:
                    c = conn.cursor()
                    c.execute('SELECT data, updated FROM progress WHERE id=?', (id,))
                    row = c.fetchone()
                    if row:
                        self.send_response(200)
                        self.set_cors_headers()
                        self.send_header('Content-Type', 'application/json')
                        self.end_headers()
                        self.wfile.write(json.dumps({'data': json.loads(row[0]), 'updated': row[1]}).encode())
                    else:
                        self.send_response(404)
                        self.set_cors_headers()
                        self.send_header('Content-Type', 'application/json')
                        self.end_headers()
                        self.wfile.write(json.dumps({'error': 'Progress not found'}).encode())
            except sqlite3.Error as e:
                self.send_response(500)
                self.set_cors_headers()
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': f'Database error: {e}'}).encode())
            return

        # --- Serve QR image ---
        if path == '/qr':
            qr_path = os.path.join(BASE_DIR, 'qr.jpg')
            if os.path.exists(qr_path) and os.path.isfile(qr_path):
                self.send_response(200)
                self.set_cors_headers()
                self.send_header('Content-Type', 'image/jpeg')
                self.end_headers()
                with open(qr_path, 'rb') as f:
                    while chunk := f.read(CHUNK_SIZE):
                        try:
                            self.wfile.write(chunk)
                        except ConnectionAbortedError:
                            print("Client aborted connection while sending QR")
                            break
            else:
                self.send_response(404)
                self.set_cors_headers()
                self.end_headers()
                self.wfile.write(b'QR not found')
            return

        # --- Serve QR PDF ---
        if path == '/qr-pdf':
            pdf_path = os.path.join(BASE_DIR, 'qr.pdf')
            if os.path.exists(pdf_path) and os.path.isfile(pdf_path):
                self.send_response(200)
                self.set_cors_headers()
                self.send_header('Content-Type', 'application/pdf')
                self.end_headers()
                with open(pdf_path, 'rb') as f:
                    while chunk := f.read(CHUNK_SIZE):
                        try:
                            self.wfile.write(chunk)
                        except ConnectionAbortedError:
                            print("Client aborted connection while sending PDF")
                            break
            else:
                self.send_response(404)
                self.set_cors_headers()
                self.end_headers()
                self.wfile.write(b'QR PDF not found')
            return

        # --- List available audio files with full URLs ---
        if path == '/audios' or path == '/audios/':
            try:
                audios = []
                description_map = {
                    'Mathematics': 'Mathematics – Algebra',
                    'Science': 'Science – Photosynthesis',
                    'Languages': 'Languages – Noun'
                }
                if os.path.exists(AUDIO_FOLDER):
                    for subject in os.listdir(AUDIO_FOLDER):
                        subject_path = os.path.join(AUDIO_FOLDER, subject)
                        if os.path.isdir(subject_path):
                            files = [f for f in os.listdir(subject_path) if f.endswith(('.mp3', '.wav', '.ogg'))]
                            description = description_map.get(subject, f"{subject} – Unknown")
                            for f in files:
                                audios.append({
                                    "id": f"{subject}/{f}",
                                    "description": description,
                                    "name": os.path.splitext(f)[0],
                                    "url": f"http://127.0.0.1:{PORT}/audio/{subject}/{f}"
                                })
                    self.send_response(200)
                    self.set_cors_headers()
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({'audios': audios}).encode())
                else:
                    self.send_response(404)
                    self.set_cors_headers()
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({'error': 'Audio folder not found'}).encode())
            except Exception as e:
                self.send_response(500)
                self.set_cors_headers()
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': f'Failed to list audios: {e}'}).encode())
            return

        # --- Serve individual audio file ---
        if path.startswith('/audio/') or path.startswith('/audios/'):
            parts = path.strip('/').split('/')
            if len(parts) >= 3:
                subject = parts[1]
                filename = '/'.join(parts[2:])
                file_path = os.path.join(AUDIO_FOLDER, subject, filename)
                
                if os.path.exists(file_path) and os.path.isfile(file_path):
                    self.send_response(200)
                    self.set_cors_headers()
                    mime_type, _ = mimetypes.guess_type(file_path)
                    if mime_type is None:
                        mime_type = 'application/octet-stream'
                    self.send_header('Content-Type', mime_type)
                    self.send_header('Content-Length', str(os.path.getsize(file_path)))
                    self.end_headers()
                    with open(file_path, 'rb') as f:
                        while chunk := f.read(CHUNK_SIZE):
                            try:
                                self.wfile.write(chunk)
                            except ConnectionAbortedError:
                                print(f"Client aborted connection while sending {filename}")
                                break
                else:
                    self.send_response(404)
                    self.set_cors_headers()
                    self.end_headers()
                    self.wfile.write(b'Audio not found')
            else:
                self.send_response(400)
                self.set_cors_headers()
                self.end_headers()
                self.wfile.write(b'Invalid audio request')
            return

        # --- Serve frontend files ---
        if path == '/':
            file_path = os.path.join(STATIC_DIR, 'index.html')
        elif path.startswith('/static/'):
            file_path = os.path.join(STATIC_DIR, path[len('/static/'):])
        else:
            file_path = None

        if file_path and os.path.exists(file_path) and os.path.isfile(file_path):
            self.send_response(200)
            self.set_cors_headers()
            if file_path.endswith('.html'):
                self.send_header('Content-Type', 'text/html')
            elif file_path.endswith('.js'):
                self.send_header('Content-Type', 'application/javascript')
            elif file_path.endswith('.css'):
                self.send_header('Content-Type', 'text/css')
            else:
                self.send_header('Content-Type', 'application/octet-stream')
            self.end_headers()
            with open(file_path, 'rb') as f:
                while chunk := f.read(CHUNK_SIZE):
                    try:
                        self.wfile.write(chunk)
                    except ConnectionAbortedError:
                        print(f"Client aborted connection while sending {file_path}")
                        break
        else:
            self.send_response(404)
            self.set_cors_headers()
            self.end_headers()
            self.wfile.write(b'File not found')

    def do_POST(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        content_length = int(self.headers.get('Content-Length', 0))

        if path == '/tutor/ask':
            try:
                data = json.loads(self.rfile.read(content_length).decode())
                question = normalize_question(data.get('question', ''))
                response = qa.get(question, qa['default'])
                self.send_response(200)
                self.set_cors_headers()
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'response': response}).encode())
            except json.JSONDecodeError:
                self.send_response(400)
                self.set_cors_headers()
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'Invalid JSON'}).encode())

# --- Start server ---
with socketserver.TCPServer(("", PORT), RequestHandler) as httpd:
    print(f"Serving at port {PORT}")
    httpd.serve_forever()
