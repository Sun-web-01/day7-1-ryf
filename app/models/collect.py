"""采集管理 Repository。"""

from __future__ import annotations

from app.models.db import connection_scope


class CollectionTaskRepository:
    @staticmethod
    def list_tasks(keyword: str = "", catalog_id: int = None, status: str = "") -> list:
        params = []
        clauses = []
        if keyword:
            pattern = f"%{keyword}%"
            clauses.append("(t.name LIKE ? OR t.code LIKE ?)")
            params.extend([pattern, pattern])
        if catalog_id:
            clauses.append("t.catalog_id = ?")
            params.append(catalog_id)
        if status:
            clauses.append("t.status = ?")
            params.append(status)
        where_clause = "WHERE " + " AND ".join(clauses) if clauses else ""
        with connection_scope() as connection:
            rows = connection.execute(
                f"""
                SELECT t.*, c.name AS catalog_name, a.name AS agent_name
                FROM collection_tasks t
                LEFT JOIN data_catalogs c ON t.catalog_id = c.id
                LEFT JOIN agents a ON t.agent_code = a.code
                {where_clause}
                ORDER BY t.sort_order, t.id
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get(task_id: int):
        with connection_scope() as connection:
            row = connection.execute(
                """
                SELECT t.*, c.name AS catalog_name, a.name AS agent_name
                FROM collection_tasks t
                LEFT JOIN data_catalogs c ON t.catalog_id = c.id
                LEFT JOIN agents a ON t.agent_code = a.code
                WHERE t.id = ?
                """,
                (task_id,),
            ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def create(code: str, name: str, description: str = "", catalog_id: int = None, agent_code: str = "", schedule_type: str = "manual", schedule_config: str = "", source_url: str = "", request_method: str = "GET", request_headers: str = "", request_params: str = "", parser_config: str = "", sort_order: int = 100) -> bool:
        try:
            with connection_scope() as connection:
                connection.execute(
                    """
                    INSERT INTO collection_tasks (code, name, description, catalog_id, agent_code,
                        schedule_type, schedule_config, source_url, request_method,
                        request_headers, request_params, parser_config, sort_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (code, name, description, catalog_id, agent_code, schedule_type, schedule_config, source_url, request_method, request_headers, request_params, parser_config, sort_order),
                )
                connection.commit()
            return True
        except Exception:
            return False

    @staticmethod
    def update(task_id: int, name: str, description: str = "", catalog_id: int = None, agent_code: str = "", schedule_type: str = "manual", schedule_config: str = "", source_url: str = "", request_method: str = "GET", request_headers: str = "", request_params: str = "", parser_config: str = "", sort_order: int = 100, enabled: int = 1, status: str = "pending") -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                """
                UPDATE collection_tasks SET
                    name = ?, description = ?, catalog_id = ?, agent_code = ?,
                    schedule_type = ?, schedule_config = ?, source_url = ?, request_method = ?,
                    request_headers = ?, request_params = ?, parser_config = ?, sort_order = ?,
                    enabled = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (name, description, catalog_id, agent_code, schedule_type, schedule_config, source_url, request_method, request_headers, request_params, parser_config, sort_order, enabled, status, task_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def delete(task_id: int) -> bool:
        with connection_scope() as connection:
            row = connection.execute("SELECT id FROM collection_tasks WHERE id = ?", (task_id,)).fetchone()
            if row is None:
                return False
            connection.execute("DELETE FROM collection_tasks WHERE id = ?", (task_id,))
            connection.commit()
        return True

    @staticmethod
    def set_status(task_id: int, status: str, message: str = "") -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                "UPDATE collection_tasks SET status = ?, last_message = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, message, task_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def set_enabled(task_id: int, enabled: bool) -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                "UPDATE collection_tasks SET enabled = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (int(enabled), task_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def add_log(task_id: int, status: str, message: str = "", data_count: int = 0) -> None:
        with connection_scope() as connection:
            connection.execute(
                "INSERT INTO collection_logs (task_id, status, message, data_count) VALUES (?, ?, ?, ?)",
                (task_id, status, message, data_count),
            )
            connection.commit()

    @staticmethod
    def get_logs(task_id: int, limit: int = 20) -> list:
        with connection_scope() as connection:
            rows = connection.execute(
                "SELECT * FROM collection_logs WHERE task_id = ? ORDER BY created_at DESC LIMIT ?",
                (task_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]
