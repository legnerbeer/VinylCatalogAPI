import smtplib
import sqlite3
import jwt
import bcrypt
import datetime
import uuid
import random
import os
import dotenv
from email.message import EmailMessage
from pathlib import Path

# Setup Paths and Env
env_path = Path(".auth") / ".env"
dotenv.load_dotenv(dotenv_path=env_path)

SECRET_KEY = os.getenv("DATA_KEY")
DB_DIR = Path(".auth").resolve()
DB_DIR.mkdir(parents=True, exist_ok=True)
DB_NAME = str(DB_DIR / "vinyl_catalog.db")


def send_verification_email(receiver_email, code) -> bool:
    sender_email = os.getenv("LOGIN_EMAIL_MAIL")
    sender_password = os.getenv("LOGIN_EMAIL_PW")

    msg = EmailMessage()
    msg.set_content(f"Your verification code is: {code}")
    msg['Subject'] = "Verify your Account"
    msg['From'] = 'info@legner.beer'  # Ensure your SMTP provider allows this 'From' address
    msg['To'] = receiver_email

    try:
        # Mailbox.org usually uses port 465 for SSL
        with smtplib.SMTP_SSL('smtp.mailbox.org', 465) as smtp:
            smtp.login(sender_email, sender_password)
            smtp.send_message(msg)
        return True
    except Exception as e:
        print(f"Email Error: {e}")
        return False


def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS users
                        (
                            user_id           TEXT PRIMARY KEY,
                            username          TEXT UNIQUE,
                            password          BLOB,
                            email             TEXT UNIQUE,
                            created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            verification_code TEXT,
                            is_active         INTEGER   DEFAULT 0
                        )''')
        conn.commit()


def register_user_with_email(username: str, password: str, email: str) -> dict:
    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    verify_code = str(random.randint(100000, 999999))
    new_user_id = str(uuid.uuid4())  # FIX: Changed variable name from 'uuid' to 'new_user_id'

    try:
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute("""
                         INSERT INTO users (user_id, username, password, email, verification_code, is_active)
                         VALUES (?, ?, ?, ?, ?, 0)""",
                         (new_user_id, username, hashed, email, verify_code))
            conn.commit()

        if send_verification_email(email, verify_code):
            return {"status": "success", "message": "Check email for code."}
        else:
            return {"status": "warning", "message": "User created, but email failed."}
    except sqlite3.IntegrityError:
        return {"status": "error", "message": "Username or Email already exists."}


def verify_code(username, input_code) -> dict:
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute("SELECT verification_code FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()

        if row and row[0] == input_code:
            conn.execute("UPDATE users SET is_active = 1 WHERE username = ?", (username,))
            conn.commit()
            return {"status": "success", "message": "Verified!"}
        return {"status": "error", "message": "Invalid code."}


def login_user(username, password) -> dict:
    with sqlite3.connect(DB_NAME) as conn:
        # FIX: Check if user is active before allowing login
        cursor = conn.execute("SELECT password, is_active FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()

        if row:
            db_pass, is_active = row
            if is_active == 0:
                return {"status": "error", "message": "Account not verified."}

            if bcrypt.checkpw(password.encode('utf-8'), db_pass):
                payload = {
                    "username": username,
                    # FIX: Use UTC for JWT expiration
                    "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)
                }
                token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
                return {"status": "success", "token": token}

        return {"status": "error", "message": "Invalid credentials."}