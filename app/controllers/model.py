"""管理侧模型引擎模块控制器。"""

from __future__ import annotations

import re

import tornado.web

from app.controllers.base import AdminBaseHandler
from app.models.model import ModelRepository

CODE_PATTERN = re.compile(r"^[a-z][a-z0-9_]{2,40}$")


def _integer(handler: tornado.web.RequestHandler, name: str, default: int = 0) -> int:
    try:
        return int(handler.get_body_argument(name, str(default)))
    except ValueError:
        return default


def _float(handler: tornado.web.RequestHandler, name: str, default: float = 0.7) -> float:
    try:
        return float(handler.get_body_argument(name, str(default)))
    except ValueError:
        return default


class AdminModelHandler(AdminBaseHandler):
    required_feature = "model_engine"

    def get(self):
        keyword = self.get_query_argument("q", "").strip()
        model_type = self.get_query_argument("type", "").strip()
        status = self.get_query_argument("status", "").strip()

        action = self.get_query_argument("action", "")
        if action == "get_model":
            model_id = _integer(self, "id")
            model = ModelRepository.get(model_id)
            self.write(model or {})
            return

        models = ModelRepository.list_models(keyword, model_type, status)
        self.render_admin(
            "admin/models.html",
            title="模型引擎 · 瞭望与问数系统",
            active_menu="model_engine",
            models=models,
            keyword=keyword,
            selected_type=model_type,
            selected_status=status,
        )

    def post(self):
        action = self.get_body_argument("action", "")
        try:
            if action == "model_create":
                code = self.get_body_argument("code", "").strip()
                name = self.get_body_argument("name", "").strip()
                model_type = self.get_body_argument("model_type", "llm")
                provider = self.get_body_argument("provider", "").strip()
                api_url = self.get_body_argument("api_url", "").strip()
                api_key = self.get_body_argument("api_key", "").strip()
                api_secret = self.get_body_argument("api_secret", "").strip()
                context_window = _integer(self, "context_window", 4096)
                max_tokens = _integer(self, "max_tokens", 2048)
                temperature = _float(self, "temperature", 0.7)
                description = self.get_body_argument("description", "").strip()
                sort_order = _integer(self, "sort_order", 100)

                if not CODE_PATTERN.fullmatch(code):
                    raise ValueError("编码格式不正确")
                if not name:
                    raise ValueError("名称不能为空")
                if model_type not in {"llm", "embedding", "image"}:
                    raise ValueError("模型类型无效")
                if temperature < 0 or temperature > 2:
                    raise ValueError("温度参数需在0-2之间")
                if not ModelRepository.create(code, name, model_type, provider, api_url, api_key, api_secret, context_window, max_tokens, temperature, description, sort_order):
                    raise ValueError("创建失败，编码可能重复")
                return self.redirect_with_message("/admin/modules/models", "模型创建成功")

            if action == "model_update":
                model_id = _integer(self, "model_id")
                name = self.get_body_argument("name", "").strip()
                model_type = self.get_body_argument("model_type", "llm")
                provider = self.get_body_argument("provider", "").strip()
                api_url = self.get_body_argument("api_url", "").strip()
                api_key = self.get_body_argument("api_key", "").strip()
                api_secret = self.get_body_argument("api_secret", "").strip()
                context_window = _integer(self, "context_window", 4096)
                max_tokens = _integer(self, "max_tokens", 2048)
                temperature = _float(self, "temperature", 0.7)
                description = self.get_body_argument("description", "").strip()
                sort_order = _integer(self, "sort_order", 100)
                status = self.get_body_argument("status", "enabled")
                is_default = 1 if self.get_body_argument("is_default", "0") == "1" else 0

                if not name:
                    raise ValueError("名称不能为空")
                if model_type not in {"llm", "embedding", "image"}:
                    raise ValueError("模型类型无效")
                if temperature < 0 or temperature > 2:
                    raise ValueError("温度参数需在0-2之间")
                if status not in {"enabled", "disabled"}:
                    raise ValueError("状态无效")
                if not ModelRepository.update(model_id, name, model_type, provider, api_url, api_key, api_secret, context_window, max_tokens, temperature, description, sort_order, status, is_default):
                    raise ValueError("更新失败")
                return self.redirect_with_message("/admin/modules/models", "模型信息已更新")

            if action == "model_delete":
                model_id = _integer(self, "model_id")
                if not ModelRepository.delete(model_id):
                    raise ValueError("模型不存在")
                return self.redirect_with_message("/admin/modules/models", "模型已删除")

            if action == "model_toggle":
                model_id = _integer(self, "model_id")
                model = ModelRepository.get(model_id)
                if not model:
                    raise ValueError("模型不存在")
                new_status = "disabled" if model["status"] == "enabled" else "enabled"
                ModelRepository.set_status(model_id, new_status)
                return self.redirect_with_message("/admin/modules/models", "模型已启用" if new_status == "enabled" else "模型已停用")

            if action == "model_default":
                model_id = _integer(self, "model_id")
                if not ModelRepository.set_default(model_id):
                    raise ValueError("设置默认模型失败")
                return self.redirect_with_message("/admin/modules/models", "已设为默认模型")

            raise ValueError("未知操作")
        except ValueError as exc:
            self.redirect_with_message("/admin/modules/models", str(exc), "error")
