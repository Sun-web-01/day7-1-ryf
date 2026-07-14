"""模型引擎 Repository。"""

from __future__ import annotations

from app.models.db import connection_scope


class ModelRepository:
    @staticmethod
    def list_models(keyword: str = "", model_type: str = "", status: str = "") -> list:
        params = []
        clauses = []
        if keyword:
            pattern = f"%{keyword}%"
            clauses.append("(m.name LIKE ? OR m.code LIKE ?)")
            params.extend([pattern, pattern])
        if model_type:
            clauses.append("m.model_type = ?")
            params.append(model_type)
        if status:
            clauses.append("m.status = ?")
            params.append(status)
        where_clause = "WHERE " + " AND ".join(clauses) if clauses else ""
        with connection_scope() as connection:
            rows = connection.execute(
                f"""
                SELECT * FROM models m
                {where_clause}
                ORDER BY m.sort_order, m.id
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get(model_id: int):
        with connection_scope() as connection:
            row = connection.execute("SELECT * FROM models WHERE id = ?", (model_id,)).fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_default():
        with connection_scope() as connection:
            row = connection.execute("SELECT * FROM models WHERE is_default = 1 AND status = 'enabled' LIMIT 1").fetchone()
        return dict(row) if row else None

    @staticmethod
    def create(code: str, name: str, model_type: str = "llm", provider: str = "", api_url: str = "", api_key: str = "", api_secret: str = "", context_window: int = 4096, max_tokens: int = 2048, temperature: float = 0.7, description: str = "", sort_order: int = 100) -> bool:
        try:
            with connection_scope() as connection:
                connection.execute(
                    """
                    INSERT INTO models (code, name, model_type, provider, api_url, api_key,
                        api_secret, context_window, max_tokens, temperature, description, sort_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (code, name, model_type, provider, api_url, api_key, api_secret, context_window, max_tokens, temperature, description, sort_order),
                )
                connection.commit()
            return True
        except Exception:
            return False

    @staticmethod
    def update(model_id: int, name: str, model_type: str = "llm", provider: str = "", api_url: str = "", api_key: str = "", api_secret: str = "", context_window: int = 4096, max_tokens: int = 2048, temperature: float = 0.7, description: str = "", sort_order: int = 100, status: str = "enabled", is_default: int = 0) -> bool:
        with connection_scope() as connection:
            if is_default:
                connection.execute("UPDATE models SET is_default = 0")
            cursor = connection.execute(
                """
                UPDATE models SET
                    name = ?, model_type = ?, provider = ?, api_url = ?, api_key = ?,
                    api_secret = ?, context_window = ?, max_tokens = ?, temperature = ?,
                    description = ?, sort_order = ?, status = ?, is_default = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (name, model_type, provider, api_url, api_key, api_secret, context_window, max_tokens, temperature, description, sort_order, status, is_default, model_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def delete(model_id: int) -> bool:
        with connection_scope() as connection:
            row = connection.execute("SELECT id FROM models WHERE id = ?", (model_id,)).fetchone()
            if row is None:
                return False
            connection.execute("DELETE FROM models WHERE id = ?", (model_id,))
            connection.commit()
        return True

    @staticmethod
    def set_status(model_id: int, status: str) -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                "UPDATE models SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, model_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def set_default(model_id: int) -> bool:
        with connection_scope() as connection:
            connection.execute("UPDATE models SET is_default = 0")
            cursor = connection.execute(
                "UPDATE models SET is_default = 1, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (model_id,),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def add_log(model_id: int, action: str, message: str = "", duration_ms: int = 0) -> None:
        with connection_scope() as connection:
            connection.execute(
                "INSERT INTO model_logs (model_id, action, message, duration_ms) VALUES (?, ?, ?, ?)",
                (model_id, action, message, duration_ms),
            )
            connection.commit()

    @staticmethod
    def get_logs(model_id: int, limit: int = 20) -> list:
        with connection_scope() as connection:
            rows = connection.execute(
                "SELECT * FROM model_logs WHERE model_id = ? ORDER BY created_at DESC LIMIT ?",
                (model_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]
