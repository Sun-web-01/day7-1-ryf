"""数据仓库 Repository。"""

from __future__ import annotations

from app.models.db import connection_scope


class DataCatalogRepository:
    @staticmethod
    def list_catalogs(keyword: str = "", status: str = "") -> list:
        params = []
        clauses = []
        if keyword:
            pattern = f"%{keyword}%"
            clauses.append("(c.name LIKE ? OR c.code LIKE ?)")
            params.extend([pattern, pattern])
        if status:
            clauses.append("c.status = ?")
            params.append(status)
        where_clause = "WHERE " + " AND ".join(clauses) if clauses else ""
        with connection_scope() as connection:
            rows = connection.execute(
                f"""
                SELECT c.*, p.name AS parent_name
                FROM data_catalogs c
                LEFT JOIN data_catalogs p ON c.parent_id = p.id
                {where_clause}
                ORDER BY c.sort_order, c.id
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get(catalog_id: int):
        with connection_scope() as connection:
            row = connection.execute(
                """
                SELECT c.*, p.name AS parent_name
                FROM data_catalogs c
                LEFT JOIN data_catalogs p ON c.parent_id = p.id
                WHERE c.id = ?
                """,
                (catalog_id,),
            ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def create(code: str, name: str, parent_id: int = None, description: str = "", data_type: str = "dataset", storage_type: str = "database", sort_order: int = 100) -> bool:
        try:
            with connection_scope() as connection:
                connection.execute(
                    """
                    INSERT INTO data_catalogs (code, name, parent_id, description, data_type, storage_type, sort_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (code, name, parent_id, description, data_type, storage_type, sort_order),
                )
                connection.commit()
            return True
        except Exception:
            return False

    @staticmethod
    def update(catalog_id: int, name: str, parent_id: int = None, description: str = "", data_type: str = "dataset", storage_type: str = "database", sort_order: int = 100, status: str = "enabled") -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                """
                UPDATE data_catalogs SET
                    name = ?, parent_id = ?, description = ?, data_type = ?,
                    storage_type = ?, sort_order = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (name, parent_id, description, data_type, storage_type, sort_order, status, catalog_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def delete(catalog_id: int) -> bool:
        with connection_scope() as connection:
            row = connection.execute("SELECT id FROM data_catalogs WHERE id = ?", (catalog_id,)).fetchone()
            if row is None:
                return False
            connection.execute("DELETE FROM data_catalogs WHERE id = ?", (catalog_id,))
            connection.commit()
        return True

    @staticmethod
    def set_status(catalog_id: int, status: str) -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                "UPDATE data_catalogs SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, catalog_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def build_tree(catalogs: list) -> list:
        catalog_map = {cat["id"]: cat for cat in catalogs}
        tree = []
        for cat in catalogs:
            cat["children"] = []
            if cat["parent_id"]:
                parent = catalog_map.get(cat["parent_id"])
                if parent:
                    parent["children"].append(cat)
            else:
                tree.append(cat)
        return tree


class DataFileRepository:
    @staticmethod
    def list_files(keyword: str = "", catalog_id: int = None, status: str = "", page: int = 1, page_size: int = 20):
        params = []
        clauses = []
        if keyword:
            pattern = f"%{keyword}%"
            clauses.append("f.name LIKE ?")
            params.append(pattern)
        if catalog_id:
            clauses.append("f.catalog_id = ?")
            params.append(catalog_id)
        if status:
            clauses.append("f.status = ?")
            params.append(status)
        params.extend([(page - 1) * page_size, page_size])
        where_clause = "WHERE " + " AND ".join(clauses) if clauses else ""
        with connection_scope() as connection:
            rows = connection.execute(
                f"""
                SELECT f.*, c.name AS catalog_name
                FROM data_files f
                LEFT JOIN data_catalogs c ON f.catalog_id = c.id
                {where_clause}
                ORDER BY f.created_at DESC
                LIMIT ? OFFSET ?
                """,
                params,
            ).fetchall()
            count_row = connection.execute(
                f"SELECT COUNT(*) AS count FROM data_files f {where_clause}",
                params[:-2],
            ).fetchone()
        return [dict(row) for row in rows], int(count_row["count"])

    @staticmethod
    def get(file_id: int):
        with connection_scope() as connection:
            row = connection.execute(
                """
                SELECT f.*, c.name AS catalog_name
                FROM data_files f
                LEFT JOIN data_catalogs c ON f.catalog_id = c.id
                WHERE f.id = ?
                """,
                (file_id,),
            ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def create(name: str, file_name: str, catalog_id: int = None, file_size: int = 0, file_type: str = "", status: str = "uploaded", metadata: str = "") -> bool:
        try:
            with connection_scope() as connection:
                connection.execute(
                    """
                    INSERT INTO data_files (name, file_name, catalog_id, file_size, file_type, status, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (name, file_name, catalog_id, file_size, file_type, status, metadata),
                )
                connection.commit()
            return True
        except Exception:
            return False

    @staticmethod
    def update(file_id: int, name: str, catalog_id: int = None, file_type: str = "", status: str = "uploaded", metadata: str = "") -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                """
                UPDATE data_files SET
                    name = ?, catalog_id = ?, file_type = ?, status = ?,
                    metadata = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (name, catalog_id, file_type, status, metadata, file_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def delete(file_id: int) -> bool:
        with connection_scope() as connection:
            row = connection.execute("SELECT id FROM data_files WHERE id = ?", (file_id,)).fetchone()
            if row is None:
                return False
            connection.execute("DELETE FROM data_files WHERE id = ?", (file_id,))
            connection.commit()
        return True

    @staticmethod
    def get_stats() -> dict:
        with connection_scope() as connection:
            rows = connection.execute("SELECT status, COUNT(*) AS count FROM data_files GROUP BY status").fetchall()
        stats = {"uploaded": 0, "processed": 0, "archived": 0}
        for row in rows:
            stats[row["status"]] = int(row["count"])
        return stats
