import smtplib
import uuid
import random
import os
import bcrypt
import jwt
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from flask import Blueprint, jsonify, request, current_app
from datetime import datetime, timedelta
from database import get_db

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


# ── helper: send verification email ─────────────────────────
def send_verification_email(email, code):
    smtp_server = current_app.config["MAIL_SERVER"]
    smtp_port = current_app.config["MAIL_PORT"]
    smtp_user = current_app.config["MAIL_USERNAME"]
    smtp_password = current_app.config["MAIL_PASSWORD"]
    sender = current_app.config["MAIL_DEFAULT_SENDER"]

    msg = MIMEMultipart()
    msg["From"] = sender
    msg["To"] = email
    msg["Subject"] = "Your Vinyl Catalog verification code"

    body = (
        f"Welcome to Vinyl Catalog!\n\n"
        f"Your verification code is: {code}\n\n"
        f"It expires in 15 minutes.\n"
        f"If you did not register, ignore this email."
    )
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP_SSL(smtp_server, smtp_port) as server:
        server.login(smtp_user, smtp_password)
        server.send_message(msg)


# ── helper: make a JWT token ─────────────────────────────────
def make_token(user_id):
    return jwt.encode(
        {
            "user_id": user_id,
            "exp": datetime.utcnow() + timedelta(days=30)
        },
        current_app.config["SECRET_KEY"],
        algorithm="HS256"
    )


# ────────────────────────────────────────────────────────────
#  POST /auth/register
# ────────────────────────────────────────────────────────────
@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    missing = [f for f in ("username", "email", "password") if not data.get(f)]
    if not data or missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    if len(data["password"]) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    password_hash = bcrypt.hashpw(
        data["password"].encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    code = str(random.randint(100000, 999999))
    # Storing as a proper datetime object for MariaDB
    expires = datetime.utcnow() + timedelta(minutes=15)

    con = get_db()
    cursor = con.cursor()
    try:
        new_id = str(uuid.uuid4())
        cursor.execute(
            """INSERT INTO users
               (id, username, email, password_hash, full_name,
                is_verified, verify_code, verify_code_expires)
               VALUES (%s, %s, %s, %s, %s, 0, %s, %s)""",
            (
                new_id,
                data["username"].strip(),
                data["email"].strip().lower(),
                password_hash,
                data.get("full_name", "").strip() or None,
                code,
                expires
            )
        )
        con.commit()
    except Exception as e:
        print(f"DATABASE ERROR (Register): {e}")
        if "1062" in str(e):
            return jsonify({"error": "Username or email already taken"}), 409
        return jsonify({"error": "Registration failed"}), 500
    finally:
        cursor.close()
        con.close()

    try:
        send_verification_email(data["email"], code)
    except Exception as e:
        print(f"EMAIL ERROR: {e}")
        con = get_db()
        cursor = con.cursor()
        cursor.execute("DELETE FROM users WHERE id = %s", (new_id,))
        con.commit()
        cursor.close()
        con.close()
        return jsonify({"error": "Failed to send verification email. User deleted."}), 500

    return jsonify({
        "message": "Registration successful. Please check your email.",
        "email": data["email"].strip().lower()
    }), 202


# ────────────────────────────────────────────────────────────
#  POST /auth/verify
# ────────────────────────────────────────────────────────────
@auth_bp.route("/verify", methods=["POST"])
def verify():
    data = request.get_json()
    if not data or not data.get("email") or not data.get("code"):
        return jsonify({"error": "email and code are required"}), 400

    con = get_db()
    cursor = con.cursor()
    try:
        cursor.execute("SELECT * FROM users WHERE email = %s", (data["email"].strip().lower(),))
        user = cursor.fetchone()

        if not user:
            return jsonify({"error": "No account found"}), 404
        if user["is_verified"]:
            return jsonify({"error": "Account already verified"}), 400

        # Ensure code comparison is clean
        if str(user["verify_code"]) != str(data["code"]).strip():
            return jsonify({"error": "Invalid code"}), 400

        # --- FIX: Safe Datetime Handling ---
        expiry = user["verify_code_expires"]
        if isinstance(expiry, str):
            expiry = datetime.fromisoformat(expiry)

        if datetime.utcnow() > expiry:
            return jsonify({"error": "Code expired"}), 400

        cursor.execute(
            "UPDATE users SET is_verified = 1, verify_code = NULL, verify_code_expires = NULL WHERE id = %s",
            (user["id"],)
        )
        con.commit()
        return jsonify({"message": "Verified!", "token": make_token(user["id"]), "user_id": user["id"]}), 200
    except Exception as e:
        print(f"DATABASE ERROR (Verify): {e}")
        return jsonify({"error": "Verification failed"}), 500
    finally:
        cursor.close()
        con.close()


# ────────────────────────────────────────────────────────────
#  POST /auth/login
# ────────────────────────────────────────────────────────────
@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    if not data or not data.get("email") or not data.get("password"):
        return jsonify({"error": "email and password required"}), 400

    con = get_db()
    cursor = con.cursor()
    try:
        cursor.execute("SELECT * FROM users WHERE email = %s", (data["email"].strip().lower(),))
        user = cursor.fetchone()

        if not user or not bcrypt.checkpw(data["password"].encode("utf-8"), user["password_hash"].encode("utf-8")):
            return jsonify({"error": "Invalid credentials"}), 401
        if not user["is_verified"]:
            return jsonify({"error": "Please verify your email"}), 403

        return jsonify({"token": make_token(user["id"]), "user_id": user["id"], "username": user["username"]}), 200
    except Exception as e:
        print(f"DATABASE ERROR (Login): {e}")
        return jsonify({"error": "Login failed"}), 500
    finally:
        cursor.close()
        con.close()


# ────────────────────────────────────────────────────────────
#  POST /auth/logout
# ────────────────────────────────────────────────────────────
@auth_bp.route("/logout", methods=["POST"])
def logout():
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return jsonify({"error": "Token missing"}), 401
    token = auth_header.split(" ")[1]

    con = get_db()
    cursor = con.cursor()
    try:
        cursor.execute("INSERT INTO token_blocklist (token) VALUES (%s)", (token,))
        con.commit()
    except Exception:
        pass
    finally:
        cursor.close()
        con.close()
    return jsonify({"message": "Logged out successfully"}), 200