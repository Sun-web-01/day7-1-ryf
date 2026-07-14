"""任务 Repository。"""

from __future__ import annotations

from app.models.db import connection_scope


class TaskRepository:
    @staticmethod
    def count_today() -> int:
        with connection_scope() as connection:
            row = connection.execute(
                """
                SELECT COUNT(*) AS count FROM tasks
                WHERE DATE(created_at) = DATE('now')
                """
            ).fetchone()
        return int(row["count"]) if row else 0

    @staticmethod
    def count_by_status() -> dict:
        with connection_scope() as connection:
            rows = connection.execute(
                """
                SELECT status, COUNT(*) AS count FROM tasks
                GROUP BY status
                """
            ).fetchall()
        return {row["status"]: int(row["count"]) for row in rows}

    @staticmethod
    def list_tasks(user_id: int = None, status: str = "", page: int = 1, page_size: int = 20):
        params = []
        clauses = []
        if user_id:
            clauses.append("user_id = ?")
            params.append(user_id)
        if status:
            clauses.append("status = ?")
            params.append(status)
        params.extend([(page - 1) * page_size, page_size])
        where_clause = " AND ".join(clauses) if clauses else "1=1"
        with connection_scope() as connection:
            rows = connection.execute(
                f"""
                SELECT * FROM tasks
                WHERE {where_clause}
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                params,
            ).fetchall()
            count_row = connection.execute(
                f"SELECT COUNT(*) AS count FROM tasks WHERE {where_clause}",
                params[:-2],
            ).fetchone()
        return [dict(row) for row in rows], int(count_row["count"])

    @staticmethod
    def create(user_id: int, title: str, question: str, agent_code: str = ""):
        with connection_scope() as connection:
            connection.execute(
                """
                INSERT INTO tasks (user_id, title, question, agent_code)
                VALUES (?, ?, ?, ?)
                """,
                (user_id, title, question, agent_code),
            )
            connection.commit()
            return connection.execute("SELECT last_insert_rowid()").fetchone()[0]

    @staticmethod
    def update(task_id: int, **kwargs):
        if not kwargs:
            return
        fields = ", ".join(f"{k} = ?" for k in kwargs)
        values = list(kwargs.values()) + [task_id]
        with connection_scope() as connection:
            connection.execute(
                f"UPDATE tasks SET {fields}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                values,
            )
            connection.commit()

    @staticmethod
    def get(task_id: int):
        with connection_scope() as connection:
            row = connection.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row) if row else None
