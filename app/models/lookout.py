"""瞭望管理 Repository。"""

from __future__ import annotations

from app.models.db import connection_scope


class LookoutCategoryRepository:
    @staticmethod
    def list_categories(keyword: str = "") -> list:
        params = []
        if keyword:
            pattern = f"%{keyword}%"
            params.extend([pattern, pattern])
            where_clause = "WHERE name LIKE ? OR description LIKE ?"
        else:
            where_clause = ""
        with connection_scope() as connection:
            rows = connection.execute(
                f"""
                SELECT * FROM lookout_categories
                {where_clause}
                ORDER BY sort_order, id
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get(category_id: int):
        with connection_scope() as connection:
            row = connection.execute("SELECT * FROM lookout_categories WHERE id = ?", (category_id,)).fetchone()
        return dict(row) if row else None

    @staticmethod
    def create(name: str, description: str = "", sort_order: int = 100) -> bool:
        try:
            with connection_scope() as connection:
                connection.execute(
                    "INSERT INTO lookout_categories (name, description, sort_order) VALUES (?, ?, ?)",
                    (name, description, sort_order),
                )
                connection.commit()
            return True
        except Exception:
            return False

    @staticmethod
    def update(category_id: int, name: str, description: str = "", sort_order: int = 100) -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                "UPDATE lookout_categories SET name = ?, description = ?, sort_order = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (name, description, sort_order, category_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def delete(category_id: int) -> bool:
        with connection_scope() as connection:
            row = connection.execute("SELECT id FROM lookout_categories WHERE id = ?", (category_id,)).fetchone()
            if row is None:
                return False
            connection.execute("DELETE FROM lookout_categories WHERE id = ?", (category_id,))
            connection.commit()
        return True


class LookoutIndicatorRepository:
    @staticmethod
    def list_indicators(keyword: str = "", category_id: int = None, status: str = "") -> list:
        params = []
        clauses = []
        if keyword:
            pattern = f"%{keyword}%"
            clauses.append("(i.name LIKE ? OR i.code LIKE ?)")
            params.extend([pattern, pattern])
        if category_id:
            clauses.append("i.category_id = ?")
            params.append(category_id)
        if status:
            clauses.append("i.status = ?")
            params.append(status)
        where_clause = "WHERE " + " AND ".join(clauses) if clauses else ""
        with connection_scope() as connection:
            rows = connection.execute(
                f"""
                SELECT i.*, c.name AS category_name
                FROM lookout_indicators i
                LEFT JOIN lookout_categories c ON i.category_id = c.id
                {where_clause}
                ORDER BY i.sort_order, i.id
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get(indicator_id: int):
        with connection_scope() as connection:
            row = connection.execute(
                """
                SELECT i.*, c.name AS category_name
                FROM lookout_indicators i
                LEFT JOIN lookout_categories c ON i.category_id = c.id
                WHERE i.id = ?
                """,
                (indicator_id,),
            ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def create(code: str, name: str, category_id: int = None, description: str = "", unit: str = "", data_type: str = "number", sort_order: int = 100) -> bool:
        try:
            with connection_scope() as connection:
                connection.execute(
                    """
                    INSERT INTO lookout_indicators (code, name, category_id, description, unit, data_type, sort_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (code, name, category_id, description, unit, data_type, sort_order),
                )
                connection.commit()
            return True
        except Exception:
            return False

    @staticmethod
    def update(indicator_id: int, name: str, category_id: int = None, description: str = "", unit: str = "", data_type: str = "number", sort_order: int = 100, status: str = "enabled") -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                """
                UPDATE lookout_indicators SET
                    name = ?, category_id = ?, description = ?, unit = ?,
                    data_type = ?, sort_order = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (name, category_id, description, unit, data_type, sort_order, status, indicator_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def delete(indicator_id: int) -> bool:
        with connection_scope() as connection:
            row = connection.execute("SELECT id FROM lookout_indicators WHERE id = ?", (indicator_id,)).fetchone()
            if row is None:
                return False
            connection.execute("DELETE FROM lookout_indicators WHERE id = ?", (indicator_id,))
            connection.commit()
        return True

    @staticmethod
    def set_status(indicator_id: int, status: str) -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                "UPDATE lookout_indicators SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, indicator_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def add_snapshot(indicator_id: int, value: float, source: str = "system") -> None:
        with connection_scope() as connection:
            connection.execute(
                "INSERT INTO lookout_snapshots (indicator_id, value, source) VALUES (?, ?, ?)",
                (indicator_id, value, source),
            )
            connection.commit()

    @staticmethod
    def get_latest_snapshot(indicator_id: int):
        with connection_scope() as connection:
            row = connection.execute(
                "SELECT * FROM lookout_snapshots WHERE indicator_id = ? ORDER BY created_at DESC LIMIT 1",
                (indicator_id,),
            ).fetchone()
        return dict(row) if row else None
