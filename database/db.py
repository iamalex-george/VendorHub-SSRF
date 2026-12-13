import hashlib
import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash


BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "database" / "vendorhub.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"


def get_connection():
    """Create and return a configured SQLite connection."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def table_columns(connection, table_name):
    """Return the column names for a database table."""
    return {
        row["name"]
        for row in connection.execute(
            f"PRAGMA table_info({table_name})"
        )
    }


def create_workspace(connection):
    """Create an initial workspace and return its ID."""
    cursor = connection.execute(
        "INSERT INTO workspaces DEFAULT VALUES"
    )
    return cursor.lastrowid


def migrate_documents(connection, workspace_id):
    """Migrate existing documents into the initial workspace."""
    columns = table_columns(connection, "documents")

    if "workspace_id" in columns:
        return

    connection.execute(
        "ALTER TABLE documents RENAME TO documents_legacy"
    )

    connection.execute("""
        CREATE TABLE documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            workspace_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            source_url TEXT NOT NULL,
            fetched_content TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
                ON DELETE CASCADE,
            FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
                ON DELETE CASCADE
        )
    """)

    connection.execute("""
        INSERT INTO documents (
            id,
            user_id,
            workspace_id,
            title,
            source_url,
            fetched_content,
            created_at
        )
        SELECT
            id,
            user_id,
            ?,
            title,
            source_url,
            fetched_content,
            created_at
        FROM documents_legacy
    """, (workspace_id,))

    connection.execute("DROP TABLE documents_legacy")


def migrate_lab_state(connection, workspace_id):
    """Move the previous global lab state into a workspace."""
    columns = table_columns(connection, "lab_state")

    if "workspace_id" in columns:
        connection.execute("""
            INSERT OR IGNORE INTO lab_state (
                workspace_id,
                solved,
                reset_count
            )
            VALUES (?, 0, 0)
        """, (workspace_id,))
        return

    connection.execute(
        "ALTER TABLE lab_state RENAME TO lab_state_legacy"
    )

    connection.execute("""
        CREATE TABLE lab_state (
            workspace_id INTEGER PRIMARY KEY,
            solved INTEGER NOT NULL DEFAULT 0
                CHECK (solved IN (0, 1)),
            solved_at TEXT,
            reset_count INTEGER NOT NULL DEFAULT 0
                CHECK (reset_count >= 0),
            last_reset_at TEXT,
            FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
                ON DELETE CASCADE
        )
    """)

    old_state = connection.execute("""
        SELECT solved, solved_at, reset_count, last_reset_at
        FROM lab_state_legacy
        WHERE id = 1
    """).fetchone()

    if old_state:
        connection.execute("""
            INSERT INTO lab_state (
                workspace_id,
                solved,
                solved_at,
                reset_count,
                last_reset_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            workspace_id,
            old_state["solved"],
            old_state["solved_at"],
            old_state["reset_count"],
            old_state["last_reset_at"],
        ))
    else:
        connection.execute("""
            INSERT INTO lab_state (workspace_id)
            VALUES (?)
        """, (workspace_id,))

    connection.execute("DROP TABLE lab_state_legacy")


def initialize_database():
    """Initialize the schema and migrate existing data safely."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with get_connection() as connection:
        connection.executescript(schema)
        connection.execute("BEGIN IMMEDIATE")

        try:
            existing_user = connection.execute(
                "SELECT id FROM users WHERE username = ?",
                ("ghost",)
            ).fetchone()

            if existing_user is None:
                connection.execute("""
                    INSERT INTO users (username, password_hash)
                    VALUES (?, ?)
                """, (
                    "ghost",
                    generate_password_hash("protocol"),
                ))

            document_columns = table_columns(
                connection, "documents"
            )
            lab_columns = table_columns(
                connection, "lab_state"
            )

            migration_needed = (
                "workspace_id" not in document_columns
                or "workspace_id" not in lab_columns
            )

            if migration_needed:
                existing_workspace = connection.execute(
                    "SELECT id FROM workspaces ORDER BY id LIMIT 1"
                ).fetchone()

                if existing_workspace:
                    workspace_id = existing_workspace["id"]
                else:
                    workspace_id = create_workspace(connection)

                migrate_documents(connection, workspace_id)
                migrate_lab_state(connection, workspace_id)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_documents_workspace
                ON documents(workspace_id)
            """)

            connection.commit()

        except Exception:
            connection.rollback()
            raise


if __name__ == "__main__":
    initialize_database()
    print("VendorHub database initialized successfully.")


def resolve_workspace(raw_token):
    """Find or create the workspace associated with a browser token."""
    if not raw_token or len(raw_token) < 32:
        raise ValueError("A valid workspace token is required.")

    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        existing = connection.execute("""
            SELECT workspace_id
            FROM workspace_tokens
            WHERE token_hash = ?
        """, (token_hash,)).fetchone()

        if existing:
            workspace_id = existing["workspace_id"]

            connection.execute("""
                UPDATE workspace_tokens
                SET last_seen_at = CURRENT_TIMESTAMP
                WHERE token_hash = ?
            """, (token_hash,))

            connection.execute("""
                UPDATE workspaces
                SET last_activity_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (workspace_id,))

        else:
            workspace = connection.execute("""
                SELECT w.id
                FROM workspaces AS w
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM workspace_tokens AS t
                    WHERE t.workspace_id = w.id
                )
                ORDER BY w.id
                LIMIT 1
            """).fetchone()

            if workspace:
                workspace_id = workspace["id"]
            else:
                workspace_id = create_workspace(connection)

            connection.execute("""
                INSERT OR IGNORE INTO lab_state (workspace_id)
                VALUES (?)
            """, (workspace_id,))

            connection.execute("""
                INSERT INTO workspace_tokens (
                    workspace_id,
                    token_hash
                )
                VALUES (?, ?)
            """, (workspace_id, token_hash))

        connection.commit()
        return workspace_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
