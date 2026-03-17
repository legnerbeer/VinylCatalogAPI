import os
from os.path import dirname, join
from dotenv import load_dotenv
from flask import Flask, jsonify
from database import get_db
from routes.collections import collections_bp
from routes.decorators import token_required
from routes.catalog import catalog_bp
app = Flask(__name__)

load_dotenv(join(dirname(__file__), '.auth/.env'))
app.config["SECRET_KEY"]          = os.environ.get("SECRET_KEY")
app.config["MAIL_SERVER"]         = os.environ.get("MAIL_SERVER")
app.config["MAIL_PORT"]           = int(os.environ.get("MAIL_PORT", 465))
app.config["MAIL_USE_TLS"]        = os.environ.get("MAIL_USE_TLS", "true").lower() == "true"
app.config["MAIL_USERNAME"]       = os.environ.get("MAIL_USERNAME")
app.config["MAIL_PASSWORD"]       = os.environ.get("MAIL_PASSWORD")
app.config["MAIL_DEFAULT_SENDER"] = os.environ.get("MAIL_SENDER")

from routes.auth import auth_bp
app.register_blueprint(auth_bp)

app.register_blueprint(catalog_bp)
app.register_blueprint(collections_bp)
@app.route("/profile")
@token_required
def profile(user_id):
    con = get_db()
    cursor = con.cursor() # <--- MUST USE CURSOR for MariaDB
    try:
        # Changed '?' to '%s'
        cursor.execute(
            "SELECT id, username, email, full_name, created_at FROM users WHERE id = %s",
            (user_id,)
        )
        user = cursor.fetchone()

        if not user:
            return jsonify({"error": "User not found"}), 404

        # Date handling: MariaDB returns a datetime object, which jsonify handles well,
        # but we use the dict keys provided by your DictCursor.
        return jsonify({
            "user_id":    user["id"],
            "username":   user["username"],
            "email":      user["email"],
            "full_name":  user["full_name"],
            "created_at": user["created_at"]
        }), 200
    except Exception as e:
        print(f"PROFILE ERROR: {e}")
        return jsonify({"error": "Internal server error"}), 500
    finally:
        cursor.close()
        con.close()

if __name__ == "__main__":
    app.run(debug=True)