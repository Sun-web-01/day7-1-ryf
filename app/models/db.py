"""SQLite 连接、增量迁移与权限基础数据初始化。"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager

from config.settings import DATABASE_PATH


VERSION = "3.0"


DEFAULT_FEATURES = (
    ("dashboard", "工作台", "/admin/", "layui-icon-console", "核心工作区", "系统运行概览与关键指标", 10, 1, 1),
    ("user_management", "用户管理", "/admin/users", "layui-icon-user", "核心工作区", "集中管理普通用户与管理员账号", 20, 1, 1),
    ("feature_management", "功能管理", "/admin/features", "layui-icon-component", "核心工作区", "维护系统功能及启用状态", 30, 1, 1),
    ("menu_management", "菜单管理", "/admin/menus", "layui-icon-cols", "核心工作区", "配置、排序并预览管理端菜单", 40, 1, 1),
    ("role_management", "角色管理", "/admin/roles", "layui-icon-auz", "核心工作区", "维护角色及其功能授权", 50, 1, 1),
    ("lookout_management", "瞭望管理", "/admin/modules/lookout", "layui-icon-chart-screen", "数据与智能", "汇聚城市运行指标与态势观察", 60, 1, 1),
    ("data_management", "数据仓库", "/admin/modules/data", "layui-icon-diamond", "数据与智能", "管理数据目录、文件与元数据", 70, 1, 1),
    ("collection_management", "采集管理", "/admin/modules/collect", "layui-icon-download-circle", "数据与智能", "配置数据采集任务", 80, 1, 1),
    ("digital_employees", "数字员工", "/admin/agents", "layui-icon-username", "数据与智能", "维护数字员工能力", 90, 1, 1),
    ("task_management", "任务管理", "/admin/tasks", "layui-icon-list", "数据与智能", "查看和管理问数任务", 95, 1, 1),
    ("model_engine", "模型引擎", "/admin/modules/models", "layui-icon-engine", "数据与智能", "配置模型服务与调用策略", 100, 1, 1),
    ("intelligence_screen", "数智大屏", "/admin/modules/intelligence", "layui-icon-chart", "数据与智能", "呈现核心业务指标", 110, 1, 1),
    ("opinion_screen", "舆情大屏", "/admin/modules/opinion", "layui-icon-fire", "数据与智能", "聚合热点事件与舆情趋势", 120, 1, 1),
    ("user_portal", "用户侧门户", "/index", "layui-icon-dialogue", "用户侧", "用户登录、问数与数字员工入口", 130, 1, 1),
)


def get_connection() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


@contextmanager
def connection_scope():
    """保证连接在事务完成后关闭，避免 Windows 文件锁。"""
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.close()


def _add_column_if_missing(connection, table: str, column: str, definition: str) -> None:
    columns = {
        row["name"]
        for row in connection.execute(f"PRAGMA table_info({table})").fetchall()
    }
    if column not in columns:
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _seed_permissions(connection) -> None:
    connection.executemany(
        """
        INSERT OR IGNORE INTO roles
            (code, name, description, access_scope, enabled, is_system)
        VALUES (?, ?, ?, ?, 1, 1)
        """,
        (
            ("user", "普通用户", "只能登录用户侧并使用已授权能力", "user"),
            ("admin", "系统管理员", "只能登录管理侧并维护系统配置", "admin"),
        ),
    )
    connection.executemany(
        """
        INSERT OR IGNORE INTO features
            (code, name, route, icon, category, description, sort_order, enabled, is_system)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        DEFAULT_FEATURES,
    )

    admin_role = connection.execute(
        "SELECT id FROM roles WHERE code = 'admin'"
    ).fetchone()
    user_role = connection.execute(
        "SELECT id FROM roles WHERE code = 'user'"
    ).fetchone()
    if admin_role:
        permission_count = connection.execute(
            "SELECT COUNT(*) AS count FROM role_features WHERE role_id = ?",
            (admin_role["id"],),
        ).fetchone()["count"]
        if permission_count == 0:
            connection.execute(
                """
                INSERT OR IGNORE INTO role_features (role_id, feature_id)
                SELECT ?, id FROM features WHERE route LIKE '/admin/%'
                """,
                (admin_role["id"],),
            )
    if user_role:
        connection.execute(
            """
            INSERT OR IGNORE INTO role_features (role_id, feature_id)
            SELECT ?, id FROM features WHERE code = 'user_portal'
            """,
            (user_role["id"],),
        )

    connection.execute(
        """
        INSERT OR IGNORE INTO menus
            (feature_id, title, icon, category, sort_order, enabled, is_system)
        SELECT id, name, icon, category, sort_order, 1, 1
        FROM features WHERE route LIKE '/admin/%'
        """
    )

    connection.executemany(
        """
        INSERT OR IGNORE INTO agents
            (code, name, type, description, icon, model_name, prompt_template,
             skill_codes, enable_crawl4ai, api_url, api_method, api_headers,
             api_params, api_auth_type, api_auth_config, response_template,
             sort_order, enabled)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ("weather", "天气查询", "api", "提供城市天气查询服务", "layui-icon-cloud",
             "", "", "", 0, "https://api.example.com/weather", "GET",
             '{"Content-Type":"application/json"}', '{"city":"{{city}}"}', "", "",
             '{"temperature":"{{temp}}"}', 10, 1),
            ("news", "新闻助手", "llm", "基于大语言模型的新闻摘要助手", "layui-icon-read",
             "qwen-2.5-7b", "请帮我总结以下新闻内容：\n{{news_content}}\n\n要求：提取关键信息并生成简短摘要",
             "summary,analysis", 1, "", "GET", "", "", "", "", "", 20, 1),
            ("data_collector", "采集专员", "llm", "用于深度数据采集任务的数字员工", "layui-icon-download-circle",
             "gpt-4o", "请执行以下数据采集任务：\n目标：{{target}}\n参数：{{params}}\n\n请返回结构化数据。",
             "crawler,parser,formatter", 1, "", "GET", "", "", "", "", "", 30, 1),
            ("ai_qa", "智能问答", "llm", "基于大语言模型的智能问答助手", "layui-icon-help-circle",
             "qwen-2.5-7b", "你是一个智能问答助手，请回答以下问题：\n\n{{question}}\n\n要求：答案准确，解释清晰，使用中文回答",
             "qa,knowledge", 0, "", "GET", "", "", "", "", "", 40, 1),
            ("copywriter", "文案编写", "llm", "基于大语言模型的文案生成助手", "layui-icon-edit",
             "qwen-2.5-7b", "请帮我撰写以下主题的文案：\n主题：{{topic}}\n要求：{{requirements}}\n字数：{{word_count}}字",
             "writing,creative", 0, "", "GET", "", "", "", "", "", 50, 1),
        ),
    )


def init_db() -> None:
    """建表并兼容早期仅包含 users.role 的数据库。"""
    with connection_scope() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                access_scope TEXT NOT NULL CHECK (access_scope IN ('user', 'admin')),
                enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
                is_system INTEGER NOT NULL DEFAULT 0 CHECK (is_system IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
                role_id INTEGER REFERENCES roles(id),
                status TEXT NOT NULL DEFAULT 'enabled' CHECK (status IN ('enabled', 'disabled')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS features (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                route TEXT NOT NULL UNIQUE,
                icon TEXT NOT NULL DEFAULT 'layui-icon-app',
                category TEXT NOT NULL DEFAULT '自定义功能',
                description TEXT NOT NULL DEFAULT '',
                enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
                sort_order INTEGER NOT NULL DEFAULT 100,
                is_system INTEGER NOT NULL DEFAULT 0 CHECK (is_system IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS role_features (
                role_id INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
                feature_id INTEGER NOT NULL REFERENCES features(id) ON DELETE CASCADE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (role_id, feature_id)
            );

            CREATE TABLE IF NOT EXISTS menus (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                feature_id INTEGER NOT NULL UNIQUE REFERENCES features(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                icon TEXT NOT NULL DEFAULT 'layui-icon-app',
                category TEXT NOT NULL DEFAULT '自定义功能',
                sort_order INTEGER NOT NULL DEFAULT 100,
                enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
                is_system INTEGER NOT NULL DEFAULT 0 CHECK (is_system IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS agents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                type TEXT NOT NULL CHECK (type IN ('llm', 'api')),
                description TEXT NOT NULL DEFAULT '',
                icon TEXT NOT NULL DEFAULT 'layui-icon-username',
                model_name TEXT NOT NULL DEFAULT '',
                prompt_template TEXT NOT NULL DEFAULT '',
                skill_codes TEXT NOT NULL DEFAULT '',
                enable_crawl4ai INTEGER NOT NULL DEFAULT 0 CHECK (enable_crawl4ai IN (0, 1)),
                api_url TEXT NOT NULL DEFAULT '',
                api_method TEXT NOT NULL DEFAULT 'GET' CHECK (api_method IN ('GET', 'POST', 'PUT', 'DELETE')),
                api_headers TEXT NOT NULL DEFAULT '',
                api_params TEXT NOT NULL DEFAULT '',
                api_auth_type TEXT NOT NULL DEFAULT '',
                api_auth_config TEXT NOT NULL DEFAULT '',
                response_template TEXT NOT NULL DEFAULT '',
                sort_order INTEGER NOT NULL DEFAULT 100,
                enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                question TEXT NOT NULL,
                agent_code TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'running', 'completed', 'failed')),
                result TEXT DEFAULT '',
                error TEXT DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS lookout_categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL DEFAULT '',
                sort_order INTEGER NOT NULL DEFAULT 100,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS lookout_indicators (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                category_id INTEGER REFERENCES lookout_categories(id),
                description TEXT NOT NULL DEFAULT '',
                unit TEXT NOT NULL DEFAULT '',
                data_type TEXT NOT NULL DEFAULT 'number' CHECK (data_type IN ('number', 'percentage', 'currency', 'text')),
                sort_order INTEGER NOT NULL DEFAULT 100,
                status TEXT NOT NULL DEFAULT 'enabled' CHECK (status IN ('enabled', 'disabled')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS lookout_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                indicator_id INTEGER NOT NULL REFERENCES lookout_indicators(id) ON DELETE CASCADE,
                value REAL NOT NULL,
                source TEXT NOT NULL DEFAULT 'system',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS data_catalogs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                parent_id INTEGER REFERENCES data_catalogs(id),
                description TEXT NOT NULL DEFAULT '',
                data_type TEXT NOT NULL DEFAULT 'dataset' CHECK (data_type IN ('dataset', 'table', 'api', 'file')),
                storage_type TEXT NOT NULL DEFAULT 'database' CHECK (storage_type IN ('database', 'file', 'cloud', 'api')),
                sort_order INTEGER NOT NULL DEFAULT 100,
                status TEXT NOT NULL DEFAULT 'enabled' CHECK (status IN ('enabled', 'disabled')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS data_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                file_name TEXT NOT NULL,
                catalog_id INTEGER REFERENCES data_catalogs(id),
                file_size INTEGER NOT NULL DEFAULT 0,
                file_type TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'uploaded' CHECK (status IN ('uploaded', 'processed', 'archived')),
                metadata TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS collection_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                catalog_id INTEGER REFERENCES data_catalogs(id),
                agent_code TEXT NOT NULL DEFAULT '',
                schedule_type TEXT NOT NULL DEFAULT 'manual' CHECK (schedule_type IN ('manual', 'cron', 'interval')),
                schedule_config TEXT NOT NULL DEFAULT '',
                source_url TEXT NOT NULL DEFAULT '',
                request_method TEXT NOT NULL DEFAULT 'GET' CHECK (request_method IN ('GET', 'POST', 'PUT', 'DELETE')),
                request_headers TEXT NOT NULL DEFAULT '',
                request_params TEXT NOT NULL DEFAULT '',
                parser_config TEXT NOT NULL DEFAULT '',
                sort_order INTEGER NOT NULL DEFAULT 100,
                enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
                status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'running', 'completed', 'failed', 'stopped')),
                last_message TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS collection_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL REFERENCES collection_tasks(id) ON DELETE CASCADE,
                status TEXT NOT NULL CHECK (status IN ('running', 'completed', 'failed')),
                message TEXT NOT NULL DEFAULT '',
                data_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS models (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                model_type TEXT NOT NULL DEFAULT 'llm' CHECK (model_type IN ('llm', 'embedding', 'image')),
                provider TEXT NOT NULL DEFAULT '',
                api_url TEXT NOT NULL DEFAULT '',
                api_key TEXT NOT NULL DEFAULT '',
                api_secret TEXT NOT NULL DEFAULT '',
                context_window INTEGER NOT NULL DEFAULT 4096,
                max_tokens INTEGER NOT NULL DEFAULT 2048,
                temperature REAL NOT NULL DEFAULT 0.7,
                description TEXT NOT NULL DEFAULT '',
                sort_order INTEGER NOT NULL DEFAULT 100,
                status TEXT NOT NULL DEFAULT 'enabled' CHECK (status IN ('enabled', 'disabled')),
                is_default INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS model_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                model_id INTEGER NOT NULL REFERENCES models(id) ON DELETE CASCADE,
                action TEXT NOT NULL,
                message TEXT NOT NULL DEFAULT '',
                duration_ms INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        _add_column_if_missing(connection, "users", "role_id", "INTEGER REFERENCES roles(id)")
        _add_column_if_missing(connection, "users", "status", "TEXT NOT NULL DEFAULT 'enabled'")
        _add_column_if_missing(connection, "users", "updated_at", "TEXT NOT NULL DEFAULT ''")
        _seed_permissions(connection)
        connection.execute(
            """
            UPDATE users
            SET role_id = (SELECT id FROM roles WHERE roles.code = users.role)
            WHERE role_id IS NULL
            """
        )
        connection.execute(
            "UPDATE users SET updated_at = created_at WHERE updated_at = ''"
        )
        connection.commit()
