import uuid
from flask import Blueprint, jsonify, request
from database import get_db
from routes.decorators import token_required

collections_bp = Blueprint("collections", __name__, url_prefix="/collections")

def safe_strip(value, length=None):
    if value is None: return None
    stripped = str(value).strip()
    return stripped[:length] if length else stripped

# 1. Get My Collections
@collections_bp.route("", methods=["GET"])
@token_required
def get_my_collections(user_id):
    con = get_db()
    cursor = con.cursor()
    cursor.execute("""
        SELECT c.*, COUNT(ci.id) AS item_count
        FROM user_collections c
        LEFT JOIN collection_items ci ON c.id = ci.collection_id
        WHERE c.user_id = %s
        GROUP BY c.id
        ORDER BY c.created_at DESC
    """, (user_id,))
    collections = cursor.fetchall()
    cursor.close()
    con.close()
    return jsonify(collections), 200

# 2. Create Collection
@collections_bp.route("", methods=["POST"])
@token_required
def create_collection(user_id):
    data = request.get_json()
    if not data or not data.get("name"):
        return jsonify({"error": "Collection name is required"}), 400

    con = get_db()
    cursor = con.cursor()
    try:
        new_id = str(uuid.uuid4())
        name = safe_strip(data.get("name"), 255)
        desc = safe_strip(data.get("description"))
        is_public = 1 if data.get("is_public") else 0

        cursor.execute(
            "INSERT INTO user_collections (id, user_id, name, description, is_public) VALUES (%s, %s, %s, %s, %s)",
            (new_id, user_id, name, desc, is_public)
        )
        con.commit()
        return jsonify({"message": "Collection created", "collection_id": new_id}), 201
    except Exception as e:
        return jsonify({"error": "Failed to create collection", "details": str(e)}), 500
    finally:
        cursor.close()
        con.close()

# 3. Add Item to Collection
@collections_bp.route("/<string:collection_id>/items", methods=["POST"])
@token_required
def add_item_to_collection(user_id, collection_id): # Changed name to be unique
    data = request.get_json()
    if not data or not data.get("vinyl_id"):
        return jsonify({"error": "vinyl_id is required"}), 400

    con = get_db()
    cursor = con.cursor()
    try:
        # Check ownership
        cursor.execute("SELECT user_id FROM user_collections WHERE id = %s", (collection_id,))
        col = cursor.fetchone()
        if not col: return jsonify({"error": "Not found"}), 404
        if col["user_id"] != user_id: return jsonify({"error": "Access denied"}), 403

        item_id = str(uuid.uuid4())
        cursor.execute(
            "INSERT INTO collection_items (id, collection_id, vinyl_id, personal_note) VALUES (%s, %s, %s, %s)",
            (item_id, collection_id, data["vinyl_id"], safe_strip(data.get("personal_note")))
        )
        con.commit()
        return jsonify({"message": "Added", "item_id": item_id}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        con.close()

# 4. Delete Collection
@collections_bp.route("/<string:collection_id>", methods=["DELETE"])
@token_required
def delete_collection(user_id, collection_id):
    con = get_db()
    cursor = con.cursor()
    cursor.execute("DELETE FROM user_collections WHERE id = %s AND user_id = %s", (collection_id, user_id))
    con.commit()
    cursor.close()
    con.close()
    return jsonify({"message": "Deleted"}), 200


@collections_bp.route("/<string:collection_id>/share", methods=["POST"])
@token_required
def share_collection(user_id, collection_id):
    data = request.get_json()
    target_username = data.get("username", "").strip()

    con = get_db()
    cursor = con.cursor()
    try:
        # Get target user ID
        cursor.execute("SELECT id FROM users WHERE username = %s", (target_username,))
        target = cursor.fetchone()
        if not target:
            return jsonify({"error": "User not found"}), 404

        # CHECK IF ALREADY SHARED
        cursor.execute(
            """SELECT id
               FROM shared_collections
               WHERE collection_id = %s
                 AND shared_with_user_id = %s""",
            (collection_id, target["id"])
        )
        if cursor.fetchone():
            return jsonify({"message": f"Already shared with {target_username}"}), 200

        # Create new share
        share_id = str(uuid.uuid4())
        cursor.execute(
            """INSERT INTO shared_collections (id, collection_id, shared_by_user_id, shared_with_user_id)
               VALUES (%s, %s, %s, %s)""",
            (share_id, collection_id, user_id, target["id"])
        )
        con.commit()
        return jsonify({"message": f"Collection shared with {target_username}"}), 201
    finally:
        cursor.close()
        con.close()


@collections_bp.route("/follow/<string:username>", methods=["POST"])
@token_required
def follow_user(user_id, username):
    con = get_db()
    cursor = con.cursor()
    try:
        cursor.execute("SELECT id FROM users WHERE username = %s", (username.strip(),))
        target = cursor.fetchone()
        if not target: return jsonify({"error": "User not found"}), 404
        if target["id"] == user_id: return jsonify({"error": "Cannot follow yourself"}), 400

        # CHECK IF ALREADY FOLLOWING
        cursor.execute(
            "SELECT id FROM user_follows WHERE follower_id = %s AND following_id = %s",
            (user_id, target["id"])
        )
        if cursor.fetchone():
            return jsonify({"message": f"You already follow {username}"}), 200

        # Create new follow
        cursor.execute(
            "INSERT INTO user_follows (id, follower_id, following_id) VALUES (%s, %s, %s)",
            (str(uuid.uuid4()), user_id, target["id"])
        )
        con.commit()
        return jsonify({"message": f"Now following {username}"}), 201
    finally:
        cursor.close()
        con.close()