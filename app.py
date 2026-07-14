"""瞭望与问数系统 v3.0 的 Tornado 应用入口。"""

from __future__ import annotations

import socket

import tornado.ioloop
import tornado.web
from tornado.httpserver import HTTPServer

from app.controllers.auth import (
    AdminLoginHandler,
    AdminLogoutHandler,
    RegisterHandler,
    UserLoginHandler,
    UserLogoutHandler,
)
from app.controllers.home import AdminIndexHandler, UserIndexHandler
from app.controllers.admin import (
    AdminFeaturesHandler,
    AdminMenusHandler,
    AdminRolesHandler,
    AdminUsersHandler,
)
from app.controllers.agent import AdminAgentsHandler
from app.controllers.task import AdminTasksHandler, TaskApiHandler
from app.controllers.lookout import AdminLookoutHandler
from app.controllers.data import AdminDataHandler
from app.controllers.collect import AdminCollectHandler
from app.controllers.model import AdminModelHandler
from app.controllers.intelligence import AdminIntelligenceHandler
from app.controllers.opinion import AdminOpinionHandler
from app.models.db import VERSION, init_db
from app.models.user import UserRepository
from config.settings import (
    APP_PORT,
    BASE_DIR,
    COOKIE_SECRET,
    DEBUG,
)


def make_app() -> tornado.web.Application:
    """创建应用并集中声明路由、安全和资源配置。"""
    return tornado.web.Application(
        [
            (r"/", UserLoginHandler),
            (r"/login", UserLoginHandler),
            (r"/register", RegisterHandler),
            (r"/index", UserIndexHandler),
            (r"/logout", UserLogoutHandler),
            (r"/api/task", TaskApiHandler),
            (r"/admin/?", AdminIndexHandler),
            (r"/admin/login", AdminLoginHandler),
            (r"/admin/logout", AdminLogoutHandler),
            (r"/admin/users", AdminUsersHandler),
            (r"/admin/roles", AdminRolesHandler),
            (r"/admin/features", AdminFeaturesHandler),
            (r"/admin/menus", AdminMenusHandler),
            (r"/admin/agents", AdminAgentsHandler),
            (r"/admin/tasks", AdminTasksHandler),
            (r"/admin/modules/lookout", AdminLookoutHandler),
            (r"/admin/modules/data", AdminDataHandler),
            (r"/admin/modules/collect", AdminCollectHandler),
            (r"/admin/modules/models", AdminModelHandler),
            (r"/admin/modules/intelligence", AdminIntelligenceHandler),
            (r"/admin/modules/opinion", AdminOpinionHandler),
        ],
        template_path=str(BASE_DIR / "app" / "templates"),
        static_path=str(BASE_DIR / "app" / "static"),
        cookie_secret=COOKIE_SECRET,
        login_url="/",
        xsrf_cookies=True,
        debug=DEBUG,
        autoreload=DEBUG,
    )


def find_available_port(start_port: int = 10010, max_attempts: int = 10) -> int:
    """查找可用端口，从指定端口开始尝试。"""
    for port in range(start_port, start_port + max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("localhost", port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"无法在端口 {start_port}-{start_port + max_attempts - 1} 范围内找到可用端口")


def prepare_runtime() -> bool:
    """初始化数据库并确保课堂演示管理员存在。"""
    init_db()
    return UserRepository.ensure_admin("admin", "123456")


def main() -> None:
    admin_created = prepare_runtime()
    server = HTTPServer(make_app())
    try:
        server.listen(APP_PORT)
        port = APP_PORT
    except OSError:
        port = find_available_port(APP_PORT)
        server.listen(port)
        print(f"  端口 {APP_PORT} 被占用，自动切换到端口 {port}", flush=True)
    print("=" * 62, flush=True)
    print(f"  瞭望与问数系统 DataFinderAgentOS v{VERSION}", flush=True)
    print(f"  用户端: http://localhost:{port}/", flush=True)
    print(f"  管理端: http://localhost:{port}/admin/login", flush=True)
    if admin_created:
        print("  已创建演示管理员: admin / 123456", flush=True)
    print("=" * 62, flush=True)
    tornado.ioloop.IOLoop.current().start()


if __name__ == "__main__":
    main()
