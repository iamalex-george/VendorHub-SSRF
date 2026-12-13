from werkzeug.security import check_password_hash

from database.db import get_connection


def authenticate_user(username: str, password: str):
    """Authenticate a user using their stored password hash."""

    if not username or not password:
        return None

    connection = get_connection()

    try:
        user = connection.execute(
            """
            SELECT id, username, password_hash
            FROM users
            WHERE username = ?
            """,
            (username.strip(),)
        ).fetchone()

        if user is None:
            return None

        if not check_password_hash(user["password_hash"], password):
            return None

        return {
            "id": user["id"],
            "username": user["username"]
        }

    finally:
        connection.close()
