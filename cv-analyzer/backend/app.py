# backend/app.py
from flask import Flask, request, jsonify, send_from_directory, session
from flask_cors import CORS
import os, sqlite3, json, secrets
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

from analyzer.text_extractor import extract_text_from_pdf
from analyzer.nlp_analyzer import analyze_cv

# ------------------- Flask / CORS -------------------
app = Flask(__name__)
# Cookie tabanlı oturum için secret
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(16))
# Frontend ile oturum cookie’si geçsin
CORS(app, supports_credentials=True)

# ------------------- Yol & Klasörler -------------------
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR  = os.path.dirname(BASE_DIR)
FRONTEND_DIR = os.path.join(PROJECT_DIR, "frontend")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ------------------- DB -------------------
DB_PATH = os.path.join(BASE_DIR, "app.db")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    con = db()
    con.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      email TEXT UNIQUE NOT NULL,
      name TEXT,
      password_hash TEXT NOT NULL,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS uploads(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      filename TEXT NOT NULL,
      size INTEGER NOT NULL,
      analysis_json TEXT NOT NULL,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(user_id) REFERENCES users(id)
    );
    """)
    con.commit(); con.close()

init_db()

def current_user():
    uid = session.get("uid")
    if not uid: return None
    con = db()
    row = con.execute("SELECT id,email,name FROM users WHERE id=?", (uid,)).fetchone()
    con.close()
    return dict(row) if row else None

def login_required(fn):
    @wraps(fn)
    def wrap(*a, **kw):
        if not current_user():
            return jsonify({"error":"auth_required"}), 401
        return fn(*a, **kw)
    return wrap

# ------------------- Yardımcılar -------------------
ALLOWED_EXTS = {".pdf", ".txt"}
def _allowed(filename: str) -> bool:
    return os.path.splitext(filename)[1].lower() in ALLOWED_EXTS

# ------------------- Static -------------------
@app.get("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")

@app.get("/<path:path>")
def assets(path):
    return send_from_directory(FRONTEND_DIR, path)

@app.get("/health")
def health():
    return jsonify({"ok": True})

# ------------------- Auth -------------------
@app.post("/auth/register")
def register():
    data = request.get_json(force=True, silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    pwd   = data.get("password") or ""
    name  = (data.get("name") or "").strip()
    if not email or not pwd:
        return jsonify({"error":"email_password_required"}), 400
    con = db()
    try:
        con.execute(
            "INSERT INTO users(email,name,password_hash) VALUES(?,?,?)",
            (email, name, generate_password_hash(pwd))
        )
        con.commit()
        uid = con.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()["id"]
    except sqlite3.IntegrityError:
        con.close()
        return jsonify({"error":"email_exists"}), 409
    con.close()
    session["uid"] = uid
    return jsonify({"ok": True, "user":{"id":uid,"email":email,"name":name}})

@app.post("/auth/login")
def login():
    data = request.get_json(force=True, silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    pwd   = data.get("password") or ""
    con = db()
    row = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    con.close()
    if not row or not check_password_hash(row["password_hash"], pwd):
        return jsonify({"error":"invalid_credentials"}), 401
    session["uid"] = row["id"]
    return jsonify({"ok": True, "user":{"id":row["id"],"email":row["email"],"name":row["name"]}})

@app.post("/auth/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})

@app.get("/auth/me")
def me():
    u = current_user()
    return jsonify({"user": u})

# ------------------- Upload / Analiz -------------------
@app.post("/upload")
def upload_cv():
    if "cvFile" not in request.files:
        return jsonify({"error": "cvFile alanı yok"}), 400
    f = request.files["cvFile"]
    if not f or not f.filename or not _allowed(f.filename):
        return jsonify({"error": "Geçerli PDF/TXT seç"}), 400

    save_path = os.path.join(UPLOAD_FOLDER, f.filename)
    f.save(save_path)

    if f.filename.lower().endswith(".pdf"):
        text = extract_text_from_pdf(save_path)
    else:
        # Windows'ta latin-1 ile kaydedilmiş dosya ihtimali için errors='ignore'
        with open(save_path, "r", encoding="utf-8", errors="ignore") as fp:
            text = fp.read()

    strict = request.form.get("strict") in ("1", "true", "True", "on")
    analysis = analyze_cv(text, strict=strict)

    # Giriş yapılmışsa DB'ye kaydet
    u = current_user()
    if u:
        con = db()
        con.execute(
            "INSERT INTO uploads(user_id, filename, size, analysis_json) VALUES(?,?,?,?)",
            (u["id"], f.filename, os.path.getsize(save_path), json.dumps(analysis, ensure_ascii=False))
        )
        con.commit(); con.close()

    return jsonify({
        "filename": f.filename,
        "size": os.path.getsize(save_path),
        "analysis": analysis,
        "saved": bool(u)
    })

# Kullanıcının geçmişi
@app.get("/uploads")
@login_required
def my_uploads():
    u = current_user()
    con = db()
    rows = con.execute(
        "SELECT id, filename, size, created_at FROM uploads WHERE user_id=? ORDER BY id DESC LIMIT 50",
        (u["id"],)
    ).fetchall()
    con.close()
    return jsonify({"items":[dict(r) for r in rows]})

# Tek bir kayıt (detay)
@app.get("/uploads/<int:upload_id>")
@login_required
def upload_detail(upload_id):
    u = current_user()
    con = db()
    row = con.execute(
        "SELECT id, filename, size, created_at, analysis_json FROM uploads WHERE id=? AND user_id=?",
        (upload_id, u["id"])
    ).fetchone()
    con.close()
    if not row:
        return jsonify({"error":"not_found"}), 404
    return jsonify({
        "id": row["id"],
        "filename": row["filename"],
        "size": row["size"],
        "created_at": row["created_at"],
        "analysis": json.loads(row["analysis_json"])
    })

# ------------------- Run -------------------
if __name__ == "__main__":
    # backend klasöründe çalıştır:
    #   python app.py
    app.run(host="0.0.0.0", port=5000, debug=True)
