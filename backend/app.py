import os
import json
import uuid
import datetime
import sqlite3
from functools import wraps

from flask import Flask, request, jsonify, g
from flask_cors import CORS
import bcrypt
import jwt

app = Flask(__name__)
CORS(app, supports_credentials=True)

SECRET_KEY = os.environ.get("JWT_SECRET", "change-me-in-production")
DB_PATH = os.environ.get("DB_PATH", "flightplume.db")

# ── Database ──────────────────────────────────────────────────────────────────

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop("db", None)
    if db:
        db.close()

def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          TEXT PRIMARY KEY,
            email       TEXT UNIQUE NOT NULL,
            name        TEXT NOT NULL,
            password    TEXT NOT NULL,
            created_at  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS configs (
            id          TEXT PRIMARY KEY,
            user_id     TEXT NOT NULL,
            name        TEXT NOT NULL,
            config_json TEXT NOT NULL,
            created_at  TEXT NOT NULL,
            updated_at  TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS results (
            id          TEXT PRIMARY KEY,
            user_id     TEXT NOT NULL,
            config_id   TEXT,
            name        TEXT NOT NULL,
            result_json TEXT NOT NULL,
            created_at  TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
    """)
    db.commit()
    db.close()

init_db()

# ── Auth helpers ──────────────────────────────────────────────────────────────

def make_token(user_id, email):
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(days=30),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")

def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify({"error": "Unauthorized"}), 401
        token = auth[7:]
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            g.user_id = payload["sub"]
            g.user_email = payload["email"]
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401
        return f(*args, **kwargs)
    return decorated

# ── Auth routes ───────────────────────────────────────────────────────────────

@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.json
    email    = (data.get("email") or "").strip().lower()
    name     = (data.get("name") or "").strip()
    password = (data.get("password") or "")

    if not email or not name or not password:
        return jsonify({"error": "All fields required"}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    db = get_db()
    if db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
        return jsonify({"error": "Email already registered"}), 409

    user_id  = str(uuid.uuid4())
    hashed   = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    now      = datetime.datetime.utcnow().isoformat()

    db.execute(
        "INSERT INTO users (id, email, name, password, created_at) VALUES (?,?,?,?,?)",
        (user_id, email, name, hashed, now),
    )
    db.commit()

    token = make_token(user_id, email)
    return jsonify({"token": token, "user": {"id": user_id, "email": email, "name": name}})


@app.route("/api/auth/login", methods=["POST"])
def login():
    data     = request.json
    email    = (data.get("email") or "").strip().lower()
    password = (data.get("password") or "")

    db   = get_db()
    user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if not user or not bcrypt.checkpw(password.encode(), user["password"].encode()):
        return jsonify({"error": "Invalid email or password"}), 401

    token = make_token(user["id"], user["email"])
    return jsonify({
        "token": token,
        "user": {"id": user["id"], "email": user["email"], "name": user["name"]},
    })


@app.route("/api/auth/me")
@require_auth
def me():
    db   = get_db()
    user = db.execute("SELECT id, email, name FROM users WHERE id=?", (g.user_id,)).fetchone()
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({"id": user["id"], "email": user["email"], "name": user["name"]})

# ── Config routes ─────────────────────────────────────────────────────────────

@app.route("/api/configs", methods=["GET"])
@require_auth
def list_configs():
    db   = get_db()
    rows = db.execute(
        "SELECT id, name, created_at, updated_at FROM configs WHERE user_id=? ORDER BY updated_at DESC",
        (g.user_id,),
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/configs", methods=["POST"])
@require_auth
def save_config():
    data      = request.json
    name      = (data.get("name") or "Untitled Config").strip()
    config    = data.get("config", {})
    config_id = data.get("id")

    db  = get_db()
    now = datetime.datetime.utcnow().isoformat()

    if config_id:
        row = db.execute(
            "SELECT id FROM configs WHERE id=? AND user_id=?", (config_id, g.user_id)
        ).fetchone()
        if row:
            db.execute(
                "UPDATE configs SET name=?, config_json=?, updated_at=? WHERE id=?",
                (name, json.dumps(config), now, config_id),
            )
            db.commit()
            return jsonify({"id": config_id, "name": name})

    new_id = str(uuid.uuid4())
    db.execute(
        "INSERT INTO configs (id, user_id, name, config_json, created_at, updated_at) VALUES (?,?,?,?,?,?)",
        (new_id, g.user_id, name, json.dumps(config), now, now),
    )
    db.commit()
    return jsonify({"id": new_id, "name": name})


@app.route("/api/configs/<config_id>", methods=["GET"])
@require_auth
def get_config(config_id):
    db  = get_db()
    row = db.execute(
        "SELECT * FROM configs WHERE id=? AND user_id=?", (config_id, g.user_id)
    ).fetchone()
    if not row:
        return jsonify({"error": "Not found"}), 404
    d = dict(row)
    d["config"] = json.loads(d["config_json"])
    del d["config_json"]
    return jsonify(d)


@app.route("/api/configs/<config_id>", methods=["DELETE"])
@require_auth
def delete_config(config_id):
    db = get_db()
    db.execute("DELETE FROM configs WHERE id=? AND user_id=?", (config_id, g.user_id))
    db.commit()
    return jsonify({"ok": True})

# ── Results routes ────────────────────────────────────────────────────────────

@app.route("/api/results", methods=["GET"])
@require_auth
def list_results():
    db   = get_db()
    rows = db.execute(
        "SELECT id, name, config_id, created_at FROM results WHERE user_id=? ORDER BY created_at DESC",
        (g.user_id,),
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/results", methods=["POST"])
@require_auth
def upload_result():
    data      = request.json
    name      = (data.get("name") or "Result").strip()
    config_id = data.get("config_id")
    result    = data.get("result", {})

    db     = get_db()
    now    = datetime.datetime.utcnow().isoformat()
    new_id = str(uuid.uuid4())

    db.execute(
        "INSERT INTO results (id, user_id, config_id, name, result_json, created_at) VALUES (?,?,?,?,?,?)",
        (new_id, g.user_id, config_id, name, json.dumps(result), now),
    )
    db.commit()
    return jsonify({"id": new_id})


@app.route("/api/results/<result_id>", methods=["GET"])
@require_auth
def get_result(result_id):
    db  = get_db()
    row = db.execute(
        "SELECT * FROM results WHERE id=? AND user_id=?", (result_id, g.user_id)
    ).fetchone()
    if not row:
        return jsonify({"error": "Not found"}), 404
    d = dict(row)
    d["result"] = json.loads(d["result_json"])
    del d["result_json"]
    return jsonify(d)


@app.route("/api/results/<result_id>", methods=["DELETE"])
@require_auth
def delete_result(result_id):
    db = get_db()
    db.execute("DELETE FROM results WHERE id=? AND user_id=?", (result_id, g.user_id))
    db.commit()
    return jsonify({"ok": True})


# ── Health check ──────────────────────────────────────────────────────────────

@app.route("/api/health")
def health():
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(debug=True, port=5050)
