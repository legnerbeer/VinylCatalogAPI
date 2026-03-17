import jwt
from functools import wraps
from flask import request, jsonify, current_app
from database import get_db

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")

        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Token missing"}), 401

        token = auth_header.split(" ")[1]

        # --- 1. check blocklist using MariaDB cursor ---
        con = get_db()
        cursor = con.cursor()
        try:
            cursor.execute(
                "SELECT id FROM token_blocklist WHERE token = %s",
                (token,)
            )
            blocked = cursor.fetchone()
        finally:
            cursor.close()
            con.close()

        if blocked:
            return jsonify({"error": "Token has been revoked. Please log in again."}), 401

        # --- 2. decode token ---
        try:
            payload = jwt.decode(
                token,
                current_app.config["SECRET_KEY"],
                algorithms=["HS256"]
            )
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired. Please log in again."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401

        # pass user_id into the route function
        return f(payload["user_id"], *args, **kwargs)

    return decorated