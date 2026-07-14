"""用户侧首页与管理端工作台。"""

from __future__ import annotations

import tornado.web

from app.controllers.base import AdminBaseHandler, BaseHandler
from app.models.agent import AgentRepository
from app.models.rbac import RoleRepository
from app.models.task import TaskRepository
from app.models.user import UserRepository


class UserIndexHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.current_user["role_scope"] != "user" or not RoleRepository.has_feature(
            self.current_user["role_id"], "user_portal"
        ):
            raise tornado.web.HTTPError(403)
        agents, _ = AgentRepository.list_agents("", "", 1, 50)
        enabled_agents = [a for a in agents if a["enabled"]]
        tasks, _ = TaskRepository.list_tasks(self.current_user["id"], "", 1, 10)
        self.render(
            "index.html",
            title="智能问数 · 瞭望与问数系统",
            user=self.current_user,
            agents=enabled_agents,
            tasks=tasks,
        )


class AdminIndexHandler(AdminBaseHandler):
    required_feature = "dashboard"

    def get(self):
        user_count = UserRepository.count_users()
        today_tasks = TaskRepository.count_today()
        task_counts = TaskRepository.count_by_status()
        agent_count = AgentRepository.count_agents()
        self.render_admin(
            "admin/index.html",
            title="管理工作台 · 瞭望与问数系统",
            active_menu="dashboard",
            user_count=user_count,
            today_tasks=today_tasks,
            task_counts=task_counts,
            agent_count=agent_count,
        )
