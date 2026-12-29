import hmac
import os
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory, session
from werkzeug.middleware.proxy_fix import ProxyFix

from ms_botique import register_ms_botique


ROOT = Path(__file__).resolve().parents[1]
DATABASE = Path(
    os.environ.get("MS_BOTIQUE_DATABASE", ROOT / "instance" / "ms_botique.sqlite3")
).resolve()
ADMIN_PASSWORD = os.environ.get("BOOKING_ADMIN_PASSWORD", "")
app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Strict",
    SESSION_COOKIE_SECURE=(
        os.environ.get("APP_ENV", "").lower() == "production"
        or os.environ.get("BOOKING_COOKIE_SECURE", "").lower() == "true"
    ),
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=15),
    SESSION_REFRESH_EACH_REQUEST=False,
)


def booking_connection():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE, timeout=10)
    connection.row_factory = sqlite3.Row
    table_exists = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'ms_botique_items'"
    ).fetchone() is not None
    connection.execute("""
        CREATE TABLE IF NOT EXISTS ms_botique_items (
            id TEXT PRIMARY KEY,
            kind TEXT NOT NULL CHECK (kind IN ('product', 'post')),
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            price_inr INTEGER,
            original_price_inr INTEGER,
            image_url TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT 'New',
            is_published BOOLEAN NOT NULL DEFAULT FALSE,
            is_featured BOOLEAN NOT NULL DEFAULT FALSE,
            sort_order INTEGER NOT NULL DEFAULT 0,
            is_sample BOOLEAN NOT NULL DEFAULT FALSE,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS ms_botique_settings (
            setting_key TEXT PRIMARY KEY,
            setting_value TEXT NOT NULL
        )
    """)
    connection.executemany(
        """INSERT OR IGNORE INTO ms_botique_settings
           (setting_key, setting_value) VALUES (?, ?)""",
        [
            ("hero_title", "Small things."),
            ("hero_accent", "Big feel-good energy."),
            (
                "hero_description",
                "Organic mehndi cones and pretty clips, colourful bangles, and leafy little indoor plants—small joys for festive hands and cosy corners.",
            ),
        ],
    )
    if not table_exists:
        seed_timestamp = datetime.now(timezone.utc).isoformat()
        sample_items = [
            (
                "sample-organic-mehndi", "product", "Organic mehndi cone trio",
                "A sample listing for the organic mehndi cones featured on Instagram.",
                350, 450, "/assets/images/ms-botique-mehndi.svg",
                "Mehndi & clips", True, True, 1, True,
            ),
            (
                "sample-floral-clips", "product", "Little floral hair clips",
                "A sample listing for a sweet little clip set. Update details and price in Store Admin.",
                250, None, "/assets/images/ms-botique-clips.svg",
                "Mehndi & clips", True, False, 2, True,
            ),
            (
                "sample-bangle-stack", "product", "Festive bangle stack",
                "A sample listing for a colourful bangle stack made for happy celebrations.",
                550, 690, "/assets/images/ms-botique-bangles.svg",
                "Bangles", True, True, 3, True,
            ),
            (
                "sample-money-plant", "product", "Little leafy money plant",
                "A sample indoor plant for a favourite shelf, sunny sill, or cosy corner.",
                490, None, "/assets/images/ms-botique-plants.svg",
                "Indoor plants", True, False, 4, True,
            ),
            (
                "sample-plant-pair", "product", "Happy home plant pair",
                "A sample pair of indoor greens to bring a little life to home.",
                690, None, "/assets/images/ms-botique-plants.svg",
                "Indoor plants", True, False, 5, True,
            ),
            (
                "sample-mehndi-moments", "post", "A little mehndi moment",
                "A sample post for organic cones, practice, and celebratory hands.",
                None, None, "/assets/images/ms-botique-mehndi.svg",
                "Mehndi & clips", True, False, 1, True,
            ),
            (
                "sample-bangle-colours", "post", "Bangle colours for the happy days",
                "A sample post for the bright little details that make a celebration yours.",
                None, None, "/assets/images/ms-botique-bangles.svg",
                "Bangles", True, False, 2, True,
            ),
            (
                "sample-green-corners", "post", "A green corner of your own",
                "A sample post for bringing a little indoor greenery into your home.",
                None, None, "/assets/images/ms-botique-plants.svg",
                "Indoor plants", True, False, 3, True,
            ),
        ]
        connection.executemany(
            """INSERT OR IGNORE INTO ms_botique_items
               (id, kind, title, description, price_inr, original_price_inr,
                image_url, category, is_published, is_featured, sort_order,
                is_sample, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [(*item, seed_timestamp, seed_timestamp) for item in sample_items],
        )
    connection.commit()
    return connection


def require_admin():
    if not session.get("store_admin"):
        return jsonify({"error": "Admin sign-in is required."}), 401
    return None


@app.before_request
def protect_admin_mutations():
    if not request.path.startswith("/api/admin/") or request.method in {
        "GET", "HEAD", "OPTIONS",
    }:
        return None
    origin = request.headers.get("Origin", "")
    if origin.rstrip("/") != f"{request.scheme}://{request.host}".rstrip("/"):
        return jsonify({"error": "Admin requests must come from this website."}), 403
    if request.path == "/api/admin/login":
        return None
    expected_token = session.get("admin_csrf_token", "")
    supplied_token = request.headers.get("X-CSRF-Token", "")
    if (
        not session.get("store_admin")
        or not expected_token
        or not supplied_token
        or not hmac.compare_digest(expected_token, supplied_token)
    ):
        return jsonify({"error": "The admin session expired. Sign in again."}), 401
    return None


@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=()")
    if request.path.startswith("/api/admin/") or request.path == "/ms-botique-admin.html":
        response.headers["Cache-Control"] = "no-store"
    if request.is_secure:
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response


@app.get("/")
def storefront_home():
    return send_from_directory(ROOT, "ms-botique.html")


@app.get("/<path:asset_path>")
def serve_storefront(asset_path):
    return send_from_directory(ROOT, asset_path)


@app.get("/api/health")
def health():
    connection = booking_connection()
    connection.close()
    return jsonify({"status": "ok"})


@app.get("/api/admin/session")
def admin_session():
    authenticated = bool(session.get("store_admin"))
    response = jsonify({
        "authenticated": authenticated,
        "csrfToken": session.get("admin_csrf_token") if authenticated else None,
    })
    response.headers["Cache-Control"] = "no-store"
    return response


@app.post("/api/admin/login")
def admin_login():
    if not ADMIN_PASSWORD:
        return jsonify({
            "error": "Admin access is not configured. Set BOOKING_ADMIN_PASSWORD on the server."
        }), 503
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Submit the admin password as a JSON object."}), 400
    submitted = payload.get("password", "")
    if not isinstance(submitted, str) or not hmac.compare_digest(submitted, ADMIN_PASSWORD):
        return jsonify({"error": "The password is incorrect."}), 401
    session.clear()
    session.permanent = True
    session["store_admin"] = True
    session["admin_csrf_token"] = secrets.token_urlsafe(32)
    return jsonify({"authenticated": True, "csrfToken": session["admin_csrf_token"]})


@app.post("/api/admin/logout")
def admin_logout():
    session.clear()
    return jsonify({"authenticated": False})


register_ms_botique(app, booking_connection, require_admin)


if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=False,
    )
