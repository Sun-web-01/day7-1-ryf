"""数字员工 Repository 与数据模型。"""

from __future__ import annotations

import sqlite3

from app.models.db import connection_scope


def _dict(row):
    return dict(row) if row is not None else None


class AgentRepository:
    @staticmethod
    def list_agents(keyword: str = "", agent_type: str = "", page: int = 1, page_size: int = 12) -> tuple[list[dict], int]:
        params: list[object] = []
        clauses = []
        if keyword:
            pattern = f"%{keyword}%"
            clauses.append("(a.name LIKE ? OR a.code LIKE ?)")
            params.extend([pattern, pattern])
        if agent_type in {"llm", "api"}:
            clauses.append("a.type = ?")
            params.append(agent_type)
        params.extend([(page - 1) * page_size, page_size])
        where_clause = " AND ".join(clauses) if clauses else "1=1"
        with connection_scope() as connection:
            rows = connection.execute(
                f"""
                SELECT a.*
                FROM agents a
                WHERE {where_clause}
                ORDER BY a.sort_order, a.id DESC
                LIMIT ? OFFSET ?
                """,
                params,
            ).fetchall()
            count_row = connection.execute(
                f"""
                SELECT COUNT(*) AS count FROM agents a
                WHERE {where_clause}
                """,
                params[:-2],
            ).fetchone()
        return [dict(row) for row in rows], int(count_row["count"])

    @staticmethod
    def get(agent_id: int):
        with connection_scope() as connection:
            return _dict(connection.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone())

    @staticmethod
    def get_by_code(code: str):
        with connection_scope() as connection:
            return _dict(connection.execute("SELECT * FROM agents WHERE code = ?", (code,)).fetchone())

    @staticmethod
    def create(
        code: str,
        name: str,
        agent_type: str,
        description: str = "",
        icon: str = "layui-icon-username",
        model_name: str = "",
        prompt_template: str = "",
        skill_codes: str = "",
        enable_crawl4ai: int = 0,
        api_url: str = "",
        api_method: str = "GET",
        api_headers: str = "",
        api_params: str = "",
        api_auth_type: str = "",
        api_auth_config: str = "",
        response_template: str = "",
        sort_order: int = 100,
        enabled: int = 1,
    ) -> bool:
        try:
            with connection_scope() as connection:
                connection.execute(
                    """
                    INSERT INTO agents (
                        code, name, type, description, icon,
                        model_name, prompt_template, skill_codes, enable_crawl4ai,
                        api_url, api_method, api_headers, api_params,
                        api_auth_type, api_auth_config, response_template,
                        sort_order, enabled
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        code, name, agent_type, description, icon,
                        model_name, prompt_template, skill_codes, enable_crawl4ai,
                        api_url, api_method, api_headers, api_params,
                        api_auth_type, api_auth_config, response_template,
                        sort_order, enabled,
                    ),
                )
                connection.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def update(
        agent_id: int,
        name: str,
        description: str = "",
        icon: str = "layui-icon-username",
        model_name: str = "",
        prompt_template: str = "",
        skill_codes: str = "",
        enable_crawl4ai: int = 0,
        api_url: str = "",
        api_method: str = "GET",
        api_headers: str = "",
        api_params: str = "",
        api_auth_type: str = "",
        api_auth_config: str = "",
        response_template: str = "",
        sort_order: int = 100,
        enabled: int = 1,
    ) -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                """
                UPDATE agents SET
                    name = ?, description = ?, icon = ?,
                    model_name = ?, prompt_template = ?, skill_codes = ?, enable_crawl4ai = ?,
                    api_url = ?, api_method = ?, api_headers = ?, api_params = ?,
                    api_auth_type = ?, api_auth_config = ?, response_template = ?,
                    sort_order = ?, enabled = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    name, description, icon,
                    model_name, prompt_template, skill_codes, enable_crawl4ai,
                    api_url, api_method, api_headers, api_params,
                    api_auth_type, api_auth_config, response_template,
                    sort_order, enabled, agent_id,
                ),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def delete(agent_id: int) -> tuple[bool, str]:
        with connection_scope() as connection:
            row = connection.execute("SELECT id FROM agents WHERE id = ?", (agent_id,)).fetchone()
            if row is None:
                return False, "数字员工不存在"
            connection.execute("DELETE FROM agents WHERE id = ?", (agent_id,))
            connection.commit()
        return True, "数字员工已删除"

    @staticmethod
    def set_enabled(agent_id: int, enabled: bool) -> bool:
        with connection_scope() as connection:
            cursor = connection.execute(
                "UPDATE agents SET enabled = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (int(enabled), agent_id),
            )
            connection.commit()
        return cursor.rowcount == 1

    @staticmethod
    def count_agents() -> int:
        with connection_scope() as connection:
            row = connection.execute("SELECT COUNT(*) AS count FROM agents").fetchone()
        return int(row["count"])

    @staticmethod
    def move(agent_id: int, direction: str) -> bool:
        with connection_scope() as connection:
            current = connection.execute("SELECT id, sort_order FROM agents WHERE id = ?", (agent_id,)).fetchone()
            if current is None:
                return False
            operator, order = ("<", "DESC") if direction == "up" else (">", "ASC")
            neighbor = connection.execute(
                f"SELECT id, sort_order FROM agents WHERE sort_order {operator} ? ORDER BY sort_order {order}, id {order} LIMIT 1",
                (current["sort_order"],),
            ).fetchone()
            if neighbor is None:
                return False
            connection.execute("UPDATE agents SET sort_order = ? WHERE id = ?", (neighbor["sort_order"], current["id"]))
            connection.execute("UPDATE agents SET sort_order = ? WHERE id = ?", (current["sort_order"], neighbor["id"]))
            connection.commit()
        return True