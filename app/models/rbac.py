"""角色、功能、菜单与授权关系的 Repository。"""

from __future__ import annotations

import sqlite3

from app.models.db import connection_scope


def _dict(row):
    return dict(row) if row is not None else None


class RoleRepository:
    @staticmethod
    def list_roles(keyword: str = "") -> list[dict]:
        pattern = f"%{keyword}%"
        with connection_scope() as connection:
            rows = connection.execute(
                """
                SELECT r.*,
                       COUNT(DISTINCT u.id) AS user_count,
                       COUNT(DISTINCT rf.feature_id) AS feature_count
                FROM roles r
                LEFT JOIN users u ON u.role_id = r.id
                LEFT JOIN role_features rf ON rf.role_id = r.id
                WHERE (? = '' OR r.name LIKE ? OR r.code LIKE ?)
                GROUP BY r.id
                ORDER BY r.is_system DESC, r.id
                """,
                (keyword, pattern, pattern),
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get(role_id: int):
        with connection_scope() as connection:
            return _dict(connection.execute("SELECT * FROM roles WHERE id = ?", (role_id,)).fetchone())

    @staticmethod
    def get_by_code(code: str):
        with connection_scope() as connection:
            return _dict(connection.execute("SELECT * FROM roles WHERE code = ?", (code,)).fetchone())

    @staticmethod
    def create(code: str, name: str, description: str, access_scope: str) -> bool:
        try:
            with connection_scope() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO roles (code, name, description, access_scope)
                    VALUES (?, ?, ?, ?)
                    """,
                    (code, name, description, access_scope),
                )
                if access_scope == "user":
                    connection.execute(
                        """
                        INSERT OR IGNORE INTO role_features (role_id, feature_id)
                        SELECT ?, id FROM features WHERE code = 'user_portal'
                        """,
                        (cursor.lastrowid,),
                    )
                elif access_scope == "admin":
                    connection.execute(
                        """
                        INSERT OR IGNORE INTO role_features (role_id, feature_id)
                        SELECT ?, id FROM features WHERE route LIKE '/admin/%'
                        """,
                        (cursor.lastrowid,),
                    )
                connection.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def update(role_id: int, name: str, description: str, access_scope: str, enabled: bool) -> bool:
        with connection_scope() as connection:
            row = connection.execute("SELECT is_system FROM roles WHERE id = ?", (role_id,)).fetchone()
            if row is None:
                return False
            if row["is_system"]:
                cursor = connection.execute(
                    """
                    UPDATE roles SET name = ?, description = ?, enabled = ?,
                                     updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (name, description, int(enabled), role_id),
                )
            else:
                cursor = connection.execute(
                    """
                    UPDATE roles SET name = ?, description = ?, access_scope = ?, enabled = ?,
                                     updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (name, description, access_scope, int(enabled), role_id),
                )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def delete(role_id: int) -> tuple[bool, str]:
        with connection_scope() as connection:
            row = connection.execute(
                """
                SELECT is_system, (SELECT COUNT(*) FROM users WHERE role_id = roles.id) AS user_count
                FROM roles WHERE id = ?
                """,
                (role_id,),
            ).fetchone()
            if row is None:
                return False, "角色不存在"
            if row["is_system"]:
                return False, "系统默认角色不能删除"
            if row["user_count"]:
                return False, "该角色仍有关联用户，不能删除"
            connection.execute("DELETE FROM roles WHERE id = ?", (role_id,))
            connection.commit()
        return True, "角色已删除"

    @staticmethod
    def feature_ids(role_id: int) -> set[int]:
        with connection_scope() as connection:
            rows = connection.execute(
                "SELECT feature_id FROM role_features WHERE role_id = ?", (role_id,)
            ).fetchall()
        return {int(row["feature_id"]) for row in rows}

    @staticmethod
    def set_features(role_id: int, feature_ids: list[int]) -> None:
        with connection_scope() as connection:
            valid_ids = {
                int(row["id"])
                for row in connection.execute("SELECT id FROM features").fetchall()
            }
            selected_ids = sorted(set(feature_ids) & valid_ids)
            connection.execute("DELETE FROM role_features WHERE role_id = ?", (role_id,))
            connection.executemany(
                "INSERT OR IGNORE INTO role_features (role_id, feature_id) VALUES (?, ?)",
                ((role_id, feature_id) for feature_id in selected_ids),
            )
            connection.commit()

    @staticmethod
    def has_feature(role_id: int, feature_code: str) -> bool:
        with connection_scope() as connection:
            row = connection.execute(
                """
                SELECT 1
                FROM role_features rf
                JOIN roles r ON r.id = rf.role_id AND r.enabled = 1
                JOIN features f ON f.id = rf.feature_id AND f.enabled = 1
                WHERE rf.role_id = ? AND f.code = ?
                """,
                (role_id, feature_code),
            ).fetchone()
        return row is not None


class FeatureRepository:
    @staticmethod
    def list_features(keyword: str = "", enabled: str = "") -> list[dict]:
        pattern = f"%{keyword}%"
        params: list[object] = [keyword, pattern, pattern, pattern]
        status_sql = ""
        if enabled in {"0", "1"}:
            status_sql = " AND f.enabled = ?"
            params.append(int(enabled))
        with connection_scope() as connection:
            rows = connection.execute(
                f"""
                SELECT f.*, COUNT(DISTINCT rf.role_id) AS role_count,
                       CASE WHEN m.id IS NULL THEN 0 ELSE 1 END AS has_menu
                FROM features f
                LEFT JOIN role_features rf ON rf.feature_id = f.id
                LEFT JOIN menus m ON m.feature_id = f.id
                WHERE (? = '' OR f.name LIKE ? OR f.code LIKE ? OR f.route LIKE ?)
                {status_sql}
                GROUP BY f.id
                ORDER BY f.sort_order, f.id
                """,
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get(feature_id: int):
        with connection_scope() as connection:
            return _dict(connection.execute("SELECT * FROM features WHERE id = ?", (feature_id,)).fetchone())

    @staticmethod
    def create(code: str, name: str, route: str, icon: str, category: str, description: str, sort_order: int) -> bool:
        try:
            with connection_scope() as connection:
                connection.execute(
                    """
                    INSERT INTO features (code, name, route, icon, category, description, sort_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (code, name, route, icon, category, description, sort_order),
                )
                connection.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def update(feature_id: int, name: str, route: str, icon: str, category: str, description: str, sort_order: int) -> bool:
        try:
            with connection_scope() as connection:
                cursor = connection.execute(
                    """
                    UPDATE features SET name = ?, route = ?, icon = ?, category = ?,
                                        description = ?, sort_order = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (name, route, icon, category, description, sort_order, feature_id),
                )
                connection.commit()
            return cursor.rowcount == 1
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def set_enabled(feature_id: int, enabled: bool) -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                "UPDATE features SET enabled = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (int(enabled), feature_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def delete(feature_id: int) -> tuple[bool, str]:
        with connection_scope() as connection:
            row = connection.execute("SELECT is_system FROM features WHERE id = ?", (feature_id,)).fetchone()
            if row is None:
                return False, "功能不存在"
            if row["is_system"]:
                return False, "内置功能不能删除，可以将其禁用"
            connection.execute("DELETE FROM features WHERE id = ?", (feature_id,))
            connection.commit()
        return True, "功能已删除"


class MenuRepository:
    @staticmethod
    def list_menus(keyword: str = "") -> list[dict]:
        pattern = f"%{keyword}%"
        with connection_scope() as connection:
            rows = connection.execute(
                """
                SELECT m.*, f.code AS feature_code, f.name AS feature_name,
                       f.route, f.enabled AS feature_enabled,
                       COUNT(DISTINCT rf.role_id) AS role_count
                FROM menus m
                JOIN features f ON f.id = m.feature_id
                LEFT JOIN role_features rf ON rf.feature_id = f.id
                WHERE (? = '' OR m.title LIKE ? OR f.name LIKE ? OR f.code LIKE ?)
                GROUP BY m.id
                ORDER BY m.sort_order, m.id
                """,
                (keyword, pattern, pattern, pattern),
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get(menu_id: int):
        with connection_scope() as connection:
            return _dict(connection.execute("SELECT * FROM menus WHERE id = ?", (menu_id,)).fetchone())

    @staticmethod
    def create(feature_id: int, title: str, icon: str, category: str, sort_order: int) -> bool:
        try:
            with connection_scope() as connection:
                connection.execute(
                    """
                    INSERT INTO menus (feature_id, title, icon, category, sort_order)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (feature_id, title, icon, category, sort_order),
                )
                connection.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def update(menu_id: int, title: str, icon: str, category: str, sort_order: int) -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                """
                UPDATE menus SET title = ?, icon = ?, category = ?, sort_order = ?,
                                 updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (title, icon, category, sort_order, menu_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def set_enabled(menu_id: int, enabled: bool) -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                "UPDATE menus SET enabled = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (int(enabled), menu_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def delete(menu_id: int) -> tuple[bool, str]:
        with connection_scope() as connection:
            row = connection.execute("SELECT is_system FROM menus WHERE id = ?", (menu_id,)).fetchone()
            if row is None:
                return False, "菜单不存在"
            if row["is_system"]:
                return False, "内置菜单不能删除，可以将其隐藏"
            connection.execute("DELETE FROM menus WHERE id = ?", (menu_id,))
            connection.commit()
        return True, "菜单已删除"

    @staticmethod
    def move(menu_id: int, direction: str) -> bool:
        with connection_scope() as connection:
            current = connection.execute("SELECT id, sort_order FROM menus WHERE id = ?", (menu_id,)).fetchone()
            if current is None:
                return False
            operator, order = ("<", "DESC") if direction == "up" else (">", "ASC")
            neighbor = connection.execute(
                f"SELECT id, sort_order FROM menus WHERE sort_order {operator} ? ORDER BY sort_order {order}, id {order} LIMIT 1",
                (current["sort_order"],),
            ).fetchone()
            if neighbor is None:
                return False
            connection.execute("UPDATE menus SET sort_order = ? WHERE id = ?", (neighbor["sort_order"], current["id"]))
            connection.execute("UPDATE menus SET sort_order = ? WHERE id = ?", (current["sort_order"], neighbor["id"]))
            connection.commit()
        return True

    @staticmethod
    def list_for_role(role_id: int) -> list[dict]:
        with connection_scope() as connection:
            rows = connection.execute(
                """
                SELECT m.id, m.title, m.icon, m.category, m.sort_order,
                       f.id AS feature_id, f.code, f.route
                FROM menus m
                JOIN features f ON f.id = m.feature_id AND f.enabled = 1
                JOIN role_features rf ON rf.feature_id = f.id AND rf.role_id = ?
                JOIN roles r ON r.id = rf.role_id AND r.enabled = 1
                WHERE m.enabled = 1
                ORDER BY m.sort_order, m.id
                """,
                (role_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def grouped_for_role(role_id: int) -> list[dict]:
        groups: list[dict] = []
        for item in MenuRepository.list_for_role(role_id):
            if not groups or groups[-1]["category"] != item["category"]:
                groups.append({"category": item["category"], "items": []})
            groups[-1]["items"].append(item)
        return groups
