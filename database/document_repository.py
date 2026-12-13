from contextlib import closing

from database.db import get_connection


def save_document(user_id, workspace_id, title, source_url, fetched_content):
    """Replace the current workspace's previous document."""

    with closing(get_connection()) as connection:
        with connection:
            connection.execute(
                "DELETE FROM documents WHERE workspace_id = ?",
                (workspace_id,),
            )

            cursor = connection.execute(
                """
                INSERT INTO documents (
                    user_id,
                    workspace_id,
                    title,
                    source_url,
                    fetched_content
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, workspace_id, title, source_url, fetched_content),
            )

            return cursor.lastrowid


def get_user_documents(workspace_id):
    """Return documents belonging to a specific browser workspace."""

    with closing(get_connection()) as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                title,
                source_url,
                fetched_content,
                created_at
            FROM documents
            WHERE workspace_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (workspace_id,),
        ).fetchall()

        return [dict(row) for row in rows]


def get_lab_state(workspace_id):
    """Return completion and reset information for a workspace."""

    with closing(get_connection()) as connection:
        row = connection.execute(
            """
            SELECT
                solved,
                solved_at,
                reset_count,
                last_reset_at
            FROM lab_state
            WHERE workspace_id = ?
            """,
            (workspace_id,),
        ).fetchone()

        return dict(row) if row else None


def mark_lab_solved(workspace_id):
    """Record successful completion for a specific workspace."""

    with closing(get_connection()) as connection:
        with connection:
            connection.execute(
                """
                UPDATE lab_state
                SET
                    solved = 1,
                    solved_at = CURRENT_TIMESTAMP
                WHERE workspace_id = ?
                """,
                (workspace_id,),
            )


def reset_lab(workspace_id):
    """Reset completion status for a specific workspace."""

    with closing(get_connection()) as connection:
        with connection:
            connection.execute(
                """
                UPDATE lab_state
                SET
                    solved = 0,
                    solved_at = NULL,
                    reset_count = reset_count + 1,
                    last_reset_at = CURRENT_TIMESTAMP
                WHERE workspace_id = ?
                """,
                (workspace_id,),
            )
