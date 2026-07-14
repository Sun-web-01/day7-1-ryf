"""用户 Repository 与密码安全处理。"""

from __future__ import annotations

import hashlib
import secrets
import sqlite3

from app.models.db import connection_scope
from app.models.rbac import RoleRepository


PBKDF2_ITERATIONS = 100_000


def _hash_password(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    ).hex()


def _public_user(row):
    if row is None:
        return None
    return {
        "id": row["id"],
        "username": row["username"],
        "role": row["role_code"],
        "role_id": row["role_id"],
        "role_name": row["role_name"],
        "role_scope": row["role_scope"],
        "status": row["status"],
        "created_at": row["created_at"],
    }


USER_SELECT = """
    SELECT u.id, u.username, u.password_hash, u.salt, u.role_id, u.status,
           u.created_at, r.code AS role_code, r.name AS role_name,
           r.access_scope AS role_scope, r.enabled AS role_enabled
    FROM users u JOIN roles r ON r.id = u.role_id
"""


class UserRepository:
    @staticmethod
    def create_user(username: str, password: str, role: str = "user", role_id: int | None = None) -> bool:
        selected_role = RoleRepository.get(role_id) if role_id else RoleRepository.get_by_code(role)
        if not selected_role or not selected_role["enabled"]:
            return False
        salt = secrets.token_bytes(16)
        password_hash = _hash_password(password, salt)
        try:
            with connection_scope() as connection:
                connection.execute(
                    """
                    INSERT INTO users (username, password_hash, salt, role, role_id)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (username, password_hash, salt.hex(), selected_role["access_scope"], selected_role["id"]),
                )
                connection.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def authenticate(username: str, password: str):
        with connection_scope() as connection:
            row = connection.execute(
                USER_SELECT + " WHERE u.username = ? AND u.status = 'enabled' AND r.enabled = 1",
                (username,),
            ).fetchone()
        if row is None:
            return None
        computed = _hash_password(password, bytes.fromhex(row["salt"]))
        if not secrets.compare_digest(computed, row["password_hash"]):
            return None
        return _public_user(row)

    @staticmethod
    def get_user_by_id(user_id: int):
        with connection_scope() as connection:
            row = connection.execute(
                USER_SELECT + " WHERE u.id = ? AND u.status = 'enabled' AND r.enabled = 1",
                (user_id,),
            ).fetchone()
        return _public_user(row)

    @staticmethod
    def get_user_by_username(username: str):
        with connection_scope() as connection:
            row = connection.execute(USER_SELECT + " WHERE u.username = ?", (username,)).fetchone()
        return _public_user(row)

    @staticmethod
    def list_users(keyword: str = "", role_id: int | None = None, status: str = "") -> list[dict]:
        pattern = f"%{keyword}%"
        clauses = ["(? = '' OR u.username LIKE ?)"]
        params: list[object] = [keyword, pattern]
        if role_id:
            clauses.append("u.role_id = ?")
            params.append(role_id)
        if status in {"enabled", "disabled"}:
            clauses.append("u.status = ?")
            params.append(status)
        with connection_scope() as connection:
            rows = connection.execute(
                """
                SELECT u.id, u.username, u.role_id, u.status, u.created_at, u.updated_at,
                       r.code AS role_code, r.name AS role_name, r.access_scope AS role_scope
                FROM users u JOIN roles r ON r.id = u.role_id
                WHERE """ + " AND ".join(clauses) + " ORDER BY u.id DESC",
                params,
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def update_user(user_id: int, username: str, role_id: int, status: str, password: str = "") -> bool:
        selected_role = RoleRepository.get(role_id)
        if not selected_role or not selected_role["enabled"]:
            return False
        try:
            with connection_scope() as connection:
                if password:
                    salt = secrets.token_bytes(16)
                    cursor = connection.execute(
                        """
                        UPDATE users SET username = ?, role = ?, role_id = ?, status = ?,
                                         password_hash = ?, salt = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                        """,
                        (username, selected_role["access_scope"], role_id, status,
                         _hash_password(password, salt), salt.hex(), user_id),
                    )
                else:
                    cursor = connection.execute(
                        """
                        UPDATE users SET username = ?, role = ?, role_id = ?, status = ?,
                                         updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                        """,
                        (username, selected_role["access_scope"], role_id, status, user_id),
                    )
                connection.commit()
            return cursor.rowcount == 1
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def delete_user(user_id: int) -> bool:
        with connection_scope() as connection:
            cursor = connection.execute("DELETE FROM users WHERE id = ?", (user_id,))
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def is_enabled_admin(user_id: int) -> bool:
        with connection_scope() as connection:
            row = connection.execute(
                """
                SELECT 1 FROM users u JOIN roles r ON r.id = u.role_id
                WHERE u.id = ? AND u.status = 'enabled' AND r.enabled = 1
                      AND r.access_scope = 'admin'
                """,
                (user_id,),
            ).fetchone()
        return row is not None

    @staticmethod
    def count_enabled_admins() -> int:
        with connection_scope() as connection:
            row = connection.execute(
                """
                SELECT COUNT(*) AS count FROM users u JOIN roles r ON r.id = u.role_id
                WHERE u.status = 'enabled' AND r.enabled = 1 AND r.access_scope = 'admin'
                """
            ).fetchone()
        return int(row["count"])

    @staticmethod
    def count_users() -> int:
        with connection_scope() as connection:
            row = connection.execute("SELECT COUNT(*) AS count FROM users").fetchone()
        return int(row["count"])

    @staticmethod
    def ensure_admin(username: str, password: str) -> bool:
        """仅在管理员用户名不存在时创建，不重置已有密码。"""
        if UserRepository.get_user_by_username(username):
            return False
        return UserRepository.create_user(username, password, role="admin")
