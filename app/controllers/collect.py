"""管理侧采集管理模块控制器。"""

from __future__ import annotations

import re

import tornado.web

from app.controllers.base import AdminBaseHandler
from app.models.collect import CollectionTaskRepository
from app.models.data import DataCatalogRepository
from app.models.agent import AgentRepository

CODE_PATTERN = re.compile(r"^[a-z][a-z0-9_]{2,40}$")


def _integer(handler: tornado.web.RequestHandler, name: str, default: int = 0) -> int:
    try:
        return int(handler.get_body_argument(name, str(default)))
    except ValueError:
        return default


class AdminCollectHandler(AdminBaseHandler):
    required_feature = "collection_management"

    def get(self):
        keyword = self.get_query_argument("q", "").strip()
        catalog_id = self.get_query_argument("catalog_id", "").strip()
        status = self.get_query_argument("status", "").strip()
        try:
            cat_id = int(catalog_id) if catalog_id else None
        except ValueError:
            cat_id = None

        action = self.get_query_argument("action", "")
        if action == "get_task":
            task_id = _integer(self, "id")
            task = CollectionTaskRepository.get(task_id)
            self.write(task or {})
            return

        tasks = CollectionTaskRepository.list_tasks(keyword, cat_id, status)
        catalogs = DataCatalogRepository.list_catalogs()
        agents, _ = AgentRepository.list_agents("", "", 1, 50)

        self.render_admin(
            "admin/collect.html",
            title="采集管理 · 瞭望与问数系统",
            active_menu="collection_management",
            tasks=tasks,
            catalogs=catalogs,
            agents=agents,
            keyword=keyword,
            selected_catalog_id=cat_id or 0,
            selected_status=status,
        )

    def post(self):
        action = self.get_body_argument("action", "")
        try:
            if action == "task_create":
                code = self.get_body_argument("code", "").strip()
                name = self.get_body_argument("name", "").strip()
                description = self.get_body_argument("description", "").strip()
                catalog_id = _integer(self, "catalog_id") or None
                agent_code = self.get_body_argument("agent_code", "").strip()
                schedule_type = self.get_body_argument("schedule_type", "manual")
                schedule_config = self.get_body_argument("schedule_config", "").strip()
                source_url = self.get_body_argument("source_url", "").strip()
                request_method = self.get_body_argument("request_method", "GET")
                request_headers = self.get_body_argument("request_headers", "").strip()
                request_params = self.get_body_argument("request_params", "").strip()
                parser_config = self.get_body_argument("parser_config", "").strip()
                sort_order = _integer(self, "sort_order", 100)

                if not CODE_PATTERN.fullmatch(code):
                    raise ValueError("编码格式不正确")
                if not name:
                    raise ValueError("名称不能为空")
                if schedule_type not in {"manual", "cron", "interval"}:
                    raise ValueError("调度类型无效")
                if request_method not in {"GET", "POST", "PUT", "DELETE"}:
                    raise ValueError("请求方法无效")
                if not CollectionTaskRepository.create(code, name, description, catalog_id, agent_code, schedule_type, schedule_config, source_url, request_method, request_headers, request_params, parser_config, sort_order):
                    raise ValueError("创建失败，编码可能重复")
                return self.redirect_with_message("/admin/modules/collect", "采集任务创建成功")

            if action == "task_update":
                task_id = _integer(self, "task_id")
                name = self.get_body_argument("name", "").strip()
                description = self.get_body_argument("description", "").strip()
                catalog_id = _integer(self, "catalog_id") or None
                agent_code = self.get_body_argument("agent_code", "").strip()
                schedule_type = self.get_body_argument("schedule_type", "manual")
                schedule_config = self.get_body_argument("schedule_config", "").strip()
                source_url = self.get_body_argument("source_url", "").strip()
                request_method = self.get_body_argument("request_method", "GET")
                request_headers = self.get_body_argument("request_headers", "").strip()
                request_params = self.get_body_argument("request_params", "").strip()
                parser_config = self.get_body_argument("parser_config", "").strip()
                sort_order = _integer(self, "sort_order", 100)
                enabled = 1 if self.get_body_argument("enabled", "1") == "1" else 0
                status = self.get_body_argument("status", "pending")

                if not name:
                    raise ValueError("名称不能为空")
                if schedule_type not in {"manual", "cron", "interval"}:
                    raise ValueError("调度类型无效")
                if request_method not in {"GET", "POST", "PUT", "DELETE"}:
                    raise ValueError("请求方法无效")
                if status not in {"pending", "running", "completed", "failed", "stopped"}:
                    raise ValueError("状态无效")
                if not CollectionTaskRepository.update(task_id, name, description, catalog_id, agent_code, schedule_type, schedule_config, source_url, request_method, request_headers, request_params, parser_config, sort_order, enabled, status):
                    raise ValueError("更新失败")
                return self.redirect_with_message("/admin/modules/collect", "采集任务信息已更新")

            if action == "task_delete":
                task_id = _integer(self, "task_id")
                if not CollectionTaskRepository.delete(task_id):
                    raise ValueError("采集任务不存在")
                return self.redirect_with_message("/admin/modules/collect", "采集任务已删除")

            if action == "task_toggle":
                task_id = _integer(self, "task_id")
                task = CollectionTaskRepository.get(task_id)
                if not task:
                    raise ValueError("采集任务不存在")
                new_enabled = not bool(task["enabled"])
                CollectionTaskRepository.set_enabled(task_id, new_enabled)
                return self.redirect_with_message("/admin/modules/collect", "采集任务已启用" if new_enabled else "采集任务已停用")

            if action == "task_run":
                task_id = _integer(self, "task_id")
                task = CollectionTaskRepository.get(task_id)
                if not task:
                    raise ValueError("采集任务不存在")
                if not task["enabled"]:
                    raise ValueError("采集任务已停用，请先启用")
                CollectionTaskRepository.set_status(task_id, "running", "任务开始执行")
                CollectionTaskRepository.add_log(task_id, "running", "任务开始执行")
                return self.redirect_with_message("/admin/modules/collect", "采集任务已启动")

            if action == "task_stop":
                task_id = _integer(self, "task_id")
                task = CollectionTaskRepository.get(task_id)
                if not task:
                    raise ValueError("采集任务不存在")
                if task["status"] != "running":
                    raise ValueError("任务未在运行中")
                CollectionTaskRepository.set_status(task_id, "stopped", "任务已停止")
                CollectionTaskRepository.add_log(task_id, "completed", "任务已手动停止")
                return self.redirect_with_message("/admin/modules/collect", "采集任务已停止")

            raise ValueError("未知操作")
        except ValueError as exc:
            self.redirect_with_message("/admin/modules/collect", str(exc), "error")
