import os, sys
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# --- PATH AYARI: backend/ -> projenin kökü
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR    = os.path.dirname(BACKEND_DIR)
FRONT_DIR   = os.path.join(BASE_DIR, "frontend")
UPLOAD_DIR  = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ai paketini import edebilmek için kökü path'e ekle
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from ai.text_extractor import extract_text_from_pdf
from ai.analyzer import analyze_cv

# static_url_path="" => /style.css, /script.js doğrudan kökten servis edilir
app = Flask(__name__, static_folder=FRONT_DIR, static_url_path="")
CORS(app)

# ---------- FRONTEND ----------
@app.route("/")
def index():
    # frontend/index.html dosyasını gönder
    return send_from_directory(FRONT_DIR, "index.html")

# (opsiyonel) Eğer farklı asset'ler olursa:
@app.route("/<path:filename>")
def assets(filename):
    return send_from_directory(FRONT_DIR, filename)

# ---------- API ----------
def _read_text_file(fp: str) -> str:
    try:
        with open(fp, "rb") as f:
            return (f.read() or b"").decode("utf-8", errors="ignore")
    except Exception:
        return ""

@app.route("/upload", methods=["POST"])
def upload_cv():
    if "cvFile" not in request.files:
        return jsonify({"error": "Dosya bulunamadı"}), 400

    file = request.files["cvFile"]
    if not file.filename:
        return jsonify({"error": "Dosya seçilmedi"}), 400

    save_path = os.path.join(UPLOAD_DIR, file.filename)
    file.save(save_path)

    strict = request.args.get("strict", "0") in ("1", "true", "True")

    ext = os.path.splitext(file.filename.lower())[1]
    if ext == ".pdf":
        text = extract_text_from_pdf(save_path)
    else:
        text = _read_text_file(save_path)

    results = analyze_cv(text, strict=strict)
    return jsonify(results), 200

if __name__ == "__main__":
    # 127.0.0.1:5000 üzerinde hem frontend hem API
    app.run(debug=True)
