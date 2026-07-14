"""管理侧数字员工模块控制器。"""

from __future__ import annotations

import re

import tornado.web

from app.controllers.base import AdminBaseHandler
from app.models.agent import AgentRepository

CODE_PATTERN = re.compile(r"^[a-z][a-z0-9_]{2,40}$")
ICON_PATTERN = re.compile(r"^layui-icon-[a-z0-9-]+$")


def _integer(handler: tornado.web.RequestHandler, name: str, default: int = 0) -> int:
    try:
        return int(handler.get_body_argument(name, str(default)))
    except ValueError as exc:
        raise ValueError(f"{name} 必须是整数") from exc


def _validate_text(value: str, label: str, minimum: int = 1, maximum: int = 40) -> str:
    value = value.strip()
    if not minimum <= len(value) <= maximum:
        raise ValueError(f"{label}长度需为 {minimum}—{maximum} 个字符")
    return value


class AdminAgentsHandler(AdminBaseHandler):
    required_feature = "digital_employees"

    def get(self):
        keyword = self.get_query_argument("q", "").strip()
        agent_type = self.get_query_argument("type", "").strip()
        try:
            page = max(1, int(self.get_query_argument("page", "1")))
        except ValueError:
            page = 1
        try:
            page_size = max(1, min(50, int(self.get_query_argument("page_size", "12"))))
        except ValueError:
            page_size = 12
        agents, total = AgentRepository.list_agents(keyword, agent_type, page, page_size)
        total_pages = (total + page_size - 1) // page_size
        self.render_admin(
            "admin/agents.html",
            title="数字员工 · 瞭望与问数系统",
            active_menu="digital_employees",
            agents=agents,
            keyword=keyword,
            selected_type=agent_type,
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        )

    def post(self):
        action = self.get_body_argument("action", "")
        try:
            if action == "create":
                code = self.get_body_argument("code", "").strip()
                name = _validate_text(self.get_body_argument("name", ""), "数字员工名称", 2, 30)
                agent_type = self.get_body_argument("type", "llm")
                description = self.get_body_argument("description", "").strip()[:200]
                icon = self.get_body_argument("icon", "layui-icon-username").strip()
                model_name = self.get_body_argument("model_name", "").strip()
                prompt_template = self.get_body_argument("prompt_template", "").strip()
                skill_codes = self.get_body_argument("skill_codes", "").strip()
                enable_crawl4ai = 1 if self.get_body_argument("enable_crawl4ai", "0") == "1" else 0
                api_url = self.get_body_argument("api_url", "").strip()
                api_method = self.get_body_argument("api_method", "GET")
                api_headers = self.get_body_argument("api_headers", "").strip()
                api_params = self.get_body_argument("api_params", "").strip()
                api_auth_type = self.get_body_argument("api_auth_type", "")
                api_auth_config = self.get_body_argument("api_auth_config", "").strip()
                response_template = self.get_body_argument("response_template", "").strip()
                sort_order = _integer(self, "sort_order", 100)
                enabled = 1 if self.get_body_argument("enabled", "1") == "1" else 0

                if not CODE_PATTERN.fullmatch(code):
                    raise ValueError("数字员工编码格式不正确，需以小写字母开头，3-40位小写字母、数字或下划线")
                if agent_type not in {"llm", "api"}:
                    raise ValueError("数字员工类型无效")
                if not ICON_PATTERN.fullmatch(icon):
                    raise ValueError("图标格式不正确")
                if agent_type == "llm" and not model_name:
                    raise ValueError("基于LLM的数字员工必须指定模型")
                if agent_type == "api" and not api_url:
                    raise ValueError("基于API的数字员工必须指定API地址")
                if api_method not in {"GET", "POST", "PUT", "DELETE"}:
                    raise ValueError("API方法无效")

                if not AgentRepository.create(
                    code, name, agent_type, description, icon,
                    model_name, prompt_template, skill_codes, enable_crawl4ai,
                    api_url, api_method, api_headers, api_params,
                    api_auth_type, api_auth_config, response_template,
                    sort_order, enabled,
                ):
                    raise ValueError("数字员工编码已存在")
                return self.redirect_with_message("/admin/agents", "数字员工创建成功")

            agent_id = _integer(self, "agent_id")
            agent = AgentRepository.get(agent_id)
            if not agent:
                raise ValueError("数字员工不存在")

            if action == "update":
                name = _validate_text(self.get_body_argument("name", ""), "数字员工名称", 2, 30)
                description = self.get_body_argument("description", "").strip()[:200]
                icon = self.get_body_argument("icon", "layui-icon-username").strip()
                model_name = self.get_body_argument("model_name", "").strip()
                prompt_template = self.get_body_argument("prompt_template", "").strip()
                skill_codes = self.get_body_argument("skill_codes", "").strip()
                enable_crawl4ai = 1 if self.get_body_argument("enable_crawl4ai", "0") == "1" else 0
                api_url = self.get_body_argument("api_url", "").strip()
                api_method = self.get_body_argument("api_method", "GET")
                api_headers = self.get_body_argument("api_headers", "").strip()
                api_params = self.get_body_argument("api_params", "").strip()
                api_auth_type = self.get_body_argument("api_auth_type", "")
                api_auth_config = self.get_body_argument("api_auth_config", "").strip()
                response_template = self.get_body_argument("response_template", "").strip()
                sort_order = _integer(self, "sort_order", 100)
                enabled = 1 if self.get_body_argument("enabled", "1") == "1" else 0

                if not ICON_PATTERN.fullmatch(icon):
                    raise ValueError("图标格式不正确")
                if agent["type"] == "llm" and not model_name:
                    raise ValueError("基于LLM的数字员工必须指定模型")
                if agent["type"] == "api" and not api_url:
                    raise ValueError("基于API的数字员工必须指定API地址")
                if api_method not in {"GET", "POST", "PUT", "DELETE"}:
                    raise ValueError("API方法无效")

                if not AgentRepository.update(
                    agent_id, name, description, icon,
                    model_name, prompt_template, skill_codes, enable_crawl4ai,
                    api_url, api_method, api_headers, api_params,
                    api_auth_type, api_auth_config, response_template,
                    sort_order, enabled,
                ):
                    raise ValueError("保存失败")
                return self.redirect_with_message("/admin/agents", "数字员工信息已更新")

            if action == "delete":
                ok, message = AgentRepository.delete(agent_id)
                return self.redirect_with_message("/admin/agents", message, "success" if ok else "error")

            if action == "toggle":
                enabled = not bool(agent["enabled"])
                AgentRepository.set_enabled(agent_id, enabled)
                return self.redirect_with_message("/admin/agents", "数字员工已启用" if enabled else "数字员工已停用")

            if action in {"up", "down"}:
                moved = AgentRepository.move(agent_id, action)
                return self.redirect_with_message("/admin/agents", "顺序已调整" if moved else "已经到达边界")

            raise ValueError("未知操作")
        except ValueError as exc:
            self.redirect_with_message("/admin/agents", str(exc), "error")