import http.server
import socketserver
import json
import sqlite3
import os
from urllib.parse import parse_qs
from urllib.parse import urlparse
from http.server import BaseHTTPRequestHandler
import io
import uuid
import time

PORT = 5000
DB = 'nic.db'
UPLOAD_FOLDER = 'videos'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def init_db():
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
        conn.commit()

init_db()

qa = {
    "hi": "Hello! I'm here to help you with your studies. Ask me about topics like photosynthesis, algebra, or gravity!",
    "hello": "Hello! I'm here to help you with your studies. Ask me about topics like photosynthesis, algebra, or gravity!",
    "what is photosynthesis": "Photosynthesis is the process by which green plants, algae, and some bacteria convert light energy into chemical energy stored in glucose. It occurs in chloroplasts, using sunlight, carbon dioxide, and water to produce glucose and oxygen. The equation is: 6CO₂ + 6H₂O + light → C₆H₁₂O₆ + 6O₂.",
    "explain photosynthesis": "Photosynthesis is the process by which green plants use sunlight to synthesize food from carbon dioxide and water, producing glucose and oxygen.",
    "what is algebra": "Algebra is a branch of mathematics that uses symbols, usually letters, to represent numbers and quantities in equations and formulas. It involves solving equations, manipulating expressions, and studying structures like variables, constants, and operations.",
    "define noun": "A noun is a word used to identify any of a class of people, places, or things.",
    "what is computer": "A computer is an electronic device that processes information and performs tasks according to instructions.",
    "who is apj abdul kalam": "Dr. A.P.J. Abdul Kalam was the 11th President of India and a renowned aerospace scientist, known as the 'Missile Man of India'.",
    "what is a triangle": "A triangle is a polygon with three sides and three angles. The sum of its interior angles is always 180 degrees. Types include equilateral (all sides equal), isosceles (two sides equal), and scalene (no sides equal).",
    "what is gravity": "Gravity is the force that attracts objects toward each other, causing them to come together or move closer. On Earth, it gives objects weight and causes them to fall to the ground when dropped. It’s described by Newton’s law: F = G * (m₁m₂/r²).",
    "what is a chemical bond": "A chemical bond is a force that holds atoms together in a molecule or compound. Common types include covalent bonds (electrons shared), ionic bonds (electrons transferred), and metallic bonds (electrons delocalized).",
    "what is dna": "DNA (Deoxyribonucleic Acid) is a molecule that carries genetic information in living organisms. It has a double-helix structure, with nucleotides containing bases (adenine, thymine, cytosine, guanine) that encode instructions for building proteins.",
    "what is the renaissance": "The Renaissance was a cultural movement from the 14th to 17th centuries in Europe, marked by a revival of art, literature, and learning. It emphasized humanism, science, and classical ideas, with figures like Leonardo da Vinci and Michelangelo.",
    "what is a metaphor": "A metaphor is a figure of speech that describes something by comparing it to another unrelated thing, implying they share characteristics, without using 'like' or 'as.' Example: 'Time is a thief' suggests time steals moments.",
    "what is a volcano": "A volcano is a landform where molten rock (magma), ash, and gases erupt from Earth’s crust. They form at tectonic plate boundaries or hotspots. Types include shield, stratovolcano, and cinder cone.",
    "what is a variable in programming": "In programming, a variable is a named storage location that holds data, which can be changed during program execution. For example, in Python, `x = 10` assigns the value 10 to the variable `x`.",
    "what is mitosis": "Mitosis is the process of cell division in which a single cell divides into two identical daughter cells, each with the same number of chromosomes. It consists of stages: prophase, metaphase, anaphase, and telophase.",
    "what is a quadratic equation": "A quadratic equation is a polynomial equation of the form ax² + bx + c = 0, where a, b, and c are constants and a ≠ 0. It can be solved using the quadratic formula: x = [-b ± √(b² - 4ac)] / (2a).",
    "what is momentum": "Momentum is a measure of an object’s motion, calculated as the product of its mass and velocity (p = mv). It is conserved in a closed system unless acted upon by external forces.",
    "what is an acid": "An acid is a substance that donates hydrogen ions (H⁺) in a solution, lowering the pH. Examples include hydrochloric acid (HCl) and sulfuric acid (H₂SO₄).",
    "what is the industrial revolution": "The Industrial Revolution was a period in the 18th to 19th centuries marked by the transition from agrarian to industrial economies, driven by advancements in machinery, steam power, and manufacturing.",
    "what is alliteration": "Alliteration is a literary device where consecutive words begin with the same consonant sound, used for emphasis or rhythm. Example: 'Peter Piper picked a peck of pickled peppers.'",
    "what is a glacier": "A glacier is a large, slow-moving mass of ice formed from compacted snow, found in polar regions or high mountains, shaping landscapes through erosion and deposition.",
    "what is a function in programming": "A function in programming is a reusable block of code that performs a specific task, often accepting inputs (parameters) and returning an output. Example: In Python, `def add(a, b): return a + b`.",
    "what is osmosis": "Osmosis is the movement of water molecules across a semi-permeable membrane from an area of lower solute concentration to an area of higher solute concentration.",
    "what is a derivative": "A derivative in calculus measures the rate of change of a function with respect to a variable. It represents the slope of the tangent line to the function’s graph at a point.",
    "what is kinetic energy": "Kinetic energy is the energy an object possesses due to its motion, calculated as KE = (1/2)mv², where m is mass and v is velocity.",
    "what is a base in chemistry": "A base is a substance that accepts hydrogen ions (H⁺) or donates hydroxide ions (OH⁻) in a solution, increasing the pH. Examples include sodium hydroxide (NaOH).",
    "what is the french revolution": "The French Revolution (1789–1799) was a period of radical social and political change in France, marked by the overthrow of the monarchy and the rise of democratic ideals.",
    "what is a simile": "A simile is a figure of speech that compares two things using 'like' or 'as.' Example: 'Her smile was as bright as the sun.'",
    "what is a peninsula": "A peninsula is a landmass surrounded by water on three sides but connected to a mainland. Example: The Iberian Peninsula includes Spain and Portugal.",
    "what is a loop in programming": "A loop in programming is a control structure that repeats a block of code until a condition is met. Example: In Python, `for i in range(5): print(i)` prints numbers 0 to 4.",
    "what is cellular respiration": "Cellular respiration is the process by which cells convert glucose and oxygen into energy (ATP), carbon dioxide, and water. The equation is: C₆H₁₂O₆ + 6O₂ → 6CO₂ + 6H₂O + ATP.",
    "what is a polynomial": "A polynomial is a mathematical expression consisting of variables and coefficients, combined using addition, subtraction, and multiplication. Example: 3x² + 2x + 1.",
    "what is work in physics": "Work is the transfer of energy when a force is applied to an object over a distance, calculated as W = F * d * cos(θ), where F is force, d is distance, and θ is the angle.",
    "what is an element": "An element is a pure substance made of atoms with the same number of protons, listed in the periodic table. Example: Hydrogen (H) has one proton.",
    "what is world war i": "World War I (1914–1918) was a global conflict involving the Allied and Central Powers, triggered by the assassination of Archduke Franz Ferdinand, fought primarily in trenches.",
    "what is personification": "Personification is a literary device where human characteristics are attributed to non-human things. Example: 'The wind whispered through the trees.'",
    "what is a desert": "A desert is a dry, arid region with low precipitation, supporting sparse vegetation and extreme temperatures. Example: The Sahara Desert.",
    "what is an array in programming": "An array is a data structure that stores a collection of elements, typically of the same type, accessed by indices. Example: In JavaScript, `let arr = [1, 2, 3];`.",
    "what is meiosis": "Meiosis is a type of cell division that produces four daughter cells with half the number of chromosomes, used in sexual reproduction to form gametes like sperm and eggs.",
    "what is a logarithm": "A logarithm is the exponent to which a base must be raised to produce a number. Example: log₂(8) = 3, because 2³ = 8.",
    "what is potential energy": "Potential energy is the stored energy an object has due to its position or state, calculated as PE = mgh for gravitational potential, where m is mass, g is gravity, and h is height.",
    "what is a catalyst": "A catalyst is a substance that increases the rate of a chemical reaction without being consumed in the process, by lowering the activation energy.",
    "what is the american revolution": "The American Revolution (1775–1783) was a conflict where the 13 American colonies fought for independence from British rule, leading to the formation of the United States.",
    "what is irony": "Irony is a literary device where the intended meaning differs from the literal meaning, often for humorous or dramatic effect. Example: A fire station burning down.",
    "what is a river": "A river is a large, flowing body of water that usually empties into a sea or ocean. Example: The Nile River.",
    "what is a conditional statement in programming": "A conditional statement in programming executes code based on a condition. Example: In Python, `if x > 0: print('Positive')` checks if x is positive.",
    "what is natural selection": "Natural selection is the process where organisms with traits better suited to their environment are more likely to survive and reproduce, driving evolution.",
    "what is a matrix": "A matrix is a rectangular array of numbers arranged in rows and columns, used in linear algebra for transformations and solving systems of equations.",
    "what is friction": "Friction is the force that opposes motion between two surfaces in contact, caused by surface irregularities. It can be kinetic or static.",
    "what is a molecule": "A molecule is a group of atoms bonded together, representing the smallest unit of a chemical compound that retains its properties. Example: H₂O (water).",
    "what is the civil rights movement": "The Civil Rights Movement (1950s–1960s) was a struggle for equal rights for African Americans in the U.S., marked by events like the Montgomery Bus Boycott and Martin Luther King Jr.’s leadership.",
    "what is hyperbole": "Hyperbole is an exaggerated statement not meant to be taken literally, used for emphasis. Example: 'I’m so hungry I could eat a horse.'",
    "what is a mountain": "A mountain is a large landform that rises prominently above its surroundings, typically with steep slopes and a peak. Example: Mount Everest.",
    "what is a class in programming": "A class in programming is a blueprint for creating objects, defining properties and methods. Example: In Python, `class Dog: def bark(self): print('Woof')`.",
    "default": "Sorry, I don't have an answer for that question. Try asking about one of the 50 study topics, such as photosynthesis, algebra, or gravity."
}

def normalize_question(text):
    return text.lower().strip().replace(r'[?.!]+$', '').replace(r'\s+', ' ')

def secure_filename(filename):
    return ''.join(c for c in filename if c.isalnum() or c in ('.', '_', '-')).rstrip()

class RequestHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        if path.startswith('/sync/progress/'):
            id = path[len('/sync/progress/'):]
            with sqlite3.connect(DB) as conn:
                c = conn.cursor()
                c.execute('SELECT data, updated FROM progress WHERE id = ?', (id,))
                row = c.fetchone()
                if row:
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({'data': json.loads(row[0]), 'updated': row[1]}).encode())
                else:
                    self.send_response(404)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({'error': 'not found'}).encode())
        elif path == '/sync/ieps':
            with sqlite3.connect(DB) as conn:
                c = conn.cursor()
                c.execute('SELECT id, name, goals, timestamp FROM ieps')
                rows = c.fetchall()
                ieps = [{'id': r[0], 'name': r[1], 'goals': r[2], 'timestamp': r[3]} for r in rows]
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'ieps': ieps}).encode())
        elif path == '/sync/stories':
            with sqlite3.connect(DB) as conn:
                c = conn.cursor()
                c.execute('SELECT id, title, text, timestamp FROM stories')
                rows = c.fetchall()
                stories = [{'id': r[0], 'title': r[1], 'text': r[2], 'timestamp': r[3]} for r in rows]
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'stories': stories}).encode())
        elif path.startswith('/video/'):
            video_id = path[len('/video/'):]
            with sqlite3.connect(DB) as conn:
                c = conn.cursor()
                c.execute('SELECT path FROM videos WHERE id = ?', (video_id,))
                row = c.fetchone()
                if row:
                    self.send_response(200)
                    self.send_header('Content-Type', 'video/mp4')
                    self.end_headers()
                    with open(row[0], 'rb') as f:
                        self.wfile.write(f.read())
                else:
                    self.send_response(404)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({'error': 'not found'}).encode())
        elif path == '/videos':
            with sqlite3.connect(DB) as conn:
                c = conn.cursor()
                c.execute('SELECT id, filename, description FROM videos')
                rows = c.fetchall()
                videos = [{'id': r[0], 'filename': r[1], 'description': r[2]} for r in rows]
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'videos': videos}).encode())
        else:
            self.send_response(404)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'not found'}).encode())

    def do_POST(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        content_length = int(self.headers.get('Content-Length', 0))
        if path == '/tutor/ask':
            data = json.loads(self.rfile.read(content_length).decode())
            question = normalize_question(data.get('question', ''))
            response = qa.get(question, qa['default'])
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'response': response}).encode())
        elif path == '/sync/progress':
            data = json.loads(self.rfile.read(content_length).decode())
            id = data.get('id')
            prog_data = json.dumps(data.get('data', {}))
            updated = data.get('updated', int(time.time()))
            if not id:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'id required'}).encode())
                return
            with sqlite3.connect(DB) as conn:
                c = conn.cursor()
                c.execute('INSERT OR REPLACE INTO progress (id, data, updated) VALUES (?, ?, ?)', (id, prog_data, updated))
                conn.commit()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'success'}).encode())
        elif path == '/sync/ieps':
            data = json.loads(self.rfile.read(content_length).decode())
            name = data.get('name')
            goals = data.get('goals')
            timestamp = data.get('timestamp', int(time.time()))
            if not name or not goals:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'name and goals required'}).encode())
                return
            with sqlite3.connect(DB) as conn:
                c = conn.cursor()
                c.execute('INSERT INTO ieps (name, goals, timestamp) VALUES (?, ?, ?)', (name, goals, timestamp))
                conn.commit()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'success'}).encode())
        elif path == '/sync/stories':
            data = json.loads(self.rfile.read(content_length).decode())
            title = data.get('title')
            text = data.get('text')
            timestamp = data.get('timestamp', int(time.time()))
            if not title or not text:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'title and text required'}).encode())
                return
            with sqlite3.connect(DB) as conn:
                c = conn.cursor()
                c.execute('INSERT INTO stories (title, text, timestamp) VALUES (?, ?, ?)', (title, text, timestamp))
                conn.commit()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
        elif path == '/upload/video':
            content_type = self.headers.get('Content-Type', '')
            if not content_type.startswith('multipart/form-data'):
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'Content-Type must be multipart/form-data'}).encode())
                return

            boundary = content_type.split("boundary=")[-1].encode()
            remainbytes = int(self.headers['Content-Length'])
            line = self.rfile.readline()
            remainbytes -= len(line)
            if boundary not in line:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'Content does not start with boundary'}).encode())
                return

            # Parse headers
            line = self.rfile.readline()
            remainbytes -= len(line)
            fn = None
            description = ''
            while line.strip():
                if b'filename=' in line:
                    fn = line.decode().split('filename=')[1].split('"')[1]
                line = self.rfile.readline()
                remainbytes -= len(line)

            # Skip empty line
            line = self.rfile.readline()
            remainbytes -= len(line)

            if not fn:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'no filename'}).encode())
                return

            filename = secure_filename(fn)
            path = os.path.join(UPLOAD_FOLDER, filename)
            with open(path, 'wb') as f:
                preline = self.rfile.readline()
                remainbytes -= len(preline)
                while remainbytes > 0:
                    line = self.rfile.readline()
                    remainbytes -= len(line)
                    if boundary in line:
                        f.write(preline.rstrip(b'\r\n'))
                        break
                    else:
                        f.write(preline)
                        preline = line

            # Optionally, parse description from the multipart if present (not implemented here)
            with sqlite3.connect(DB) as conn:
                c = conn.cursor()
                c.execute('INSERT INTO videos (filename, path, description) VALUES (?, ?, ?)', (filename, path, description))
                conn.commit()
                video_id = c.lastrowid
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'success', 'id': video_id}).encode())
        else:
            self.send_response(404)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'not found'}).encode())

with socketserver.TCPServer(("", PORT), RequestHandler) as httpd:
    print(f"Serving at port {PORT}")
    httpd.serve_forever()