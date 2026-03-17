from flask import Blueprint, jsonify, request
import uuid
from database import get_db
from routes.decorators import token_required

catalog_bp = Blueprint("catalog", __name__, url_prefix="/catalog")


def safe_strip(value, length=None):
    if value is None: return None
    stripped = str(value).strip()
    return stripped[:length] if length else stripped


# ════════════════════════════════════════════════════════════
#  ARTISTS (Get or Create)
# ════════════════════════════════════════════════════════════
@catalog_bp.route("/artists", methods=["POST"])
@token_required
def create_artist(user_id):
    data = request.get_json()
    name = safe_strip(data.get("name"), 255)
    if not name: return jsonify({"error": "Name required"}), 400

    con = get_db()
    cursor = con.cursor()
    cursor.execute("SELECT id FROM artists WHERE name = %s", (name,))
    existing = cursor.fetchone()
    if existing:
        cursor.close()
        con.close()
        return jsonify({"message": "Artist found", "artist_id": existing["id"]}), 200

    new_id = str(uuid.uuid4())
    cursor.execute("INSERT INTO artists (id, name, country, bio) VALUES (%s, %s, %s, %s)",
                   (new_id, name, safe_strip(data.get("country"), 100), safe_strip(data.get("bio"))))
    con.commit()
    cursor.close()
    con.close()
    return jsonify({"message": "Artist created", "artist_id": new_id}), 201


# ════════════════════════════════════════════════════════════
#  GENRES & LABELS (Get or Create)
# ════════════════════════════════════════════════════════════
@catalog_bp.route("/genres", methods=["POST"])
@token_required
def create_genre(user_id):
    data = request.get_json()
    name = safe_strip(data.get("name"), 100)
    con = get_db()
    cursor = con.cursor()
    cursor.execute("SELECT id FROM genres WHERE name = %s", (name,))
    existing = cursor.fetchone()
    if existing:
        cursor.close()
        con.close()
        return jsonify({"message": "Genre found", "genre_id": existing["id"]}), 200

    new_id = str(uuid.uuid4())
    cursor.execute("INSERT INTO genres (id, name) VALUES (%s, %s)", (new_id, name))
    con.commit()
    cursor.close()
    con.close()
    return jsonify({"message": "Genre created", "genre_id": new_id}), 201


@catalog_bp.route("/labels", methods=["POST"])
@token_required
def create_label(user_id):
    data = request.get_json()
    name = safe_strip(data.get("name"), 255)
    con = get_db()
    cursor = con.cursor()
    cursor.execute("SELECT id FROM labels WHERE name = %s", (name,))
    existing = cursor.fetchone()
    if existing:
        cursor.close()
        con.close()
        return jsonify({"message": "Label found", "label_id": existing["id"]}), 200

    new_id = str(uuid.uuid4())
    cursor.execute("INSERT INTO labels (id, name) VALUES (%s, %s)", (new_id, name))
    con.commit()
    cursor.close()
    con.close()
    return jsonify({"message": "Label created", "label_id": new_id}), 201


# ════════════════════════════════════════════════════════════
#  ALBUMS (Get or Create)
# ════════════════════════════════════════════════════════════
@catalog_bp.route("/albums", methods=["POST"])
@token_required
def create_album(user_id):
    data = request.get_json()
    title = safe_strip(data.get("title"), 255)
    artist_id = data.get("artist_id")
    con = get_db()
    cursor = con.cursor()
    cursor.execute("SELECT id FROM albums WHERE title = %s AND artist_id = %s", (title, artist_id))
    existing = cursor.fetchone()
    if existing:
        cursor.close()
        con.close()
        return jsonify({"message": "Album found", "album_id": existing["id"]}), 200

    new_id = str(uuid.uuid4())
    cursor.execute("INSERT INTO albums (id, artist_id, title, release_year) VALUES (%s, %s, %s, %s)",
                   (new_id, artist_id, title, data.get("release_year")))
    con.commit()
    cursor.close()
    con.close()
    return jsonify({"message": "Album created", "album_id": new_id}), 201


# ════════════════════════════════════════════════════════════
#  TRACKS (Get or Create)
# ════════════════════════════════════════════════════════════
@catalog_bp.route("/albums/<album_id>/tracks", methods=["POST"])
@token_required
def create_track(user_id, album_id):
    data = request.get_json()
    track_num = int(data.get("track_number"))

    con = get_db()
    cursor = con.cursor()
    # Unique check: Does this track number already exist for THIS album?
    cursor.execute("SELECT id FROM tracks WHERE album_id = %s AND track_number = %s", (album_id, track_num))
    existing = cursor.fetchone()
    if existing:
        cursor.close()
        con.close()
        return jsonify({"message": "Track exists", "track_id": existing["id"]}), 200

    new_id = str(uuid.uuid4())
    cursor.execute(
        "INSERT INTO tracks (id, album_id, track_number, title, duration_seconds) VALUES (%s, %s, %s, %s, %s)",
        (new_id, album_id, track_num, safe_strip(data.get("title"), 255), data.get("duration_seconds")))
    con.commit()
    cursor.close()
    con.close()
    return jsonify({"message": "Track created", "track_id": new_id}), 201


# ════════════════════════════════════════════════════════════
#  VINYL RECORDS (Get or Create)
# ════════════════════════════════════════════════════════════
@catalog_bp.route("/vinyl", methods=["POST"])
@token_required
def create_vinyl(user_id):
    data = request.get_json()
    album_id = data.get("album_id")
    v_format = data.get("format", "LP")

    con = get_db()
    cursor = con.cursor()
    # Check if this exact vinyl release already exists
    cursor.execute("SELECT id FROM vinyl_records WHERE album_id = %s AND format = %s AND color = %s",
                   (album_id, v_format, data.get("color", "Black")))
    existing = cursor.fetchone()
    if existing:
        cursor.close()
        con.close()
        return jsonify({"message": "Vinyl found", "vinyl_id": existing["id"]}), 200

    new_id = str(uuid.uuid4())
    cursor.execute("""INSERT INTO vinyl_records (id, album_id, format, color, vinyl_condition, rpm)
                      VALUES (%s, %s, %s, %s, %s, %s)""",
                   (new_id, album_id, v_format, data.get("color", "Black"), data.get("condition", "NM"),
                    str(data.get("rpm", "33"))))
    con.commit()
    cursor.close()
    con.close()
    return jsonify({"message": "Vinyl created", "vinyl_id": new_id}), 201