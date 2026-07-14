"""管理侧瞭望管理模块控制器。"""

from __future__ import annotations

import re

import tornado.web

from app.controllers.base import AdminBaseHandler
from app.models.lookout import LookoutCategoryRepository, LookoutIndicatorRepository

CODE_PATTERN = re.compile(r"^[a-z][a-z0-9_]{2,40}$")


def _integer(handler: tornado.web.RequestHandler, name: str, default: int = 0) -> int:
    try:
        return int(handler.get_body_argument(name, str(default)))
    except ValueError:
        return default


class AdminLookoutHandler(AdminBaseHandler):
    required_feature = "lookout_management"

    def get(self):
        keyword = self.get_query_argument("q", "").strip()
        category_id = self.get_query_argument("category_id", "").strip()
        status = self.get_query_argument("status", "").strip()
        try:
            cat_id = int(category_id) if category_id else None
        except ValueError:
            cat_id = None

        action = self.get_query_argument("action", "")
        if action == "get_category":
            category_id = _integer(self, "id")
            category = LookoutCategoryRepository.get(category_id)
            self.write(category or {})
            return
        if action == "get_indicator":
            indicator_id = _integer(self, "id")
            indicator = LookoutIndicatorRepository.get(indicator_id)
            self.write(indicator or {})
            return

        categories = LookoutCategoryRepository.list_categories()
        indicators = LookoutIndicatorRepository.list_indicators(keyword, cat_id, status)
        self.render_admin(
            "admin/lookout.html",
            title="瞭望管理 · 瞭望与问数系统",
            active_menu="lookout_management",
            categories=categories,
            indicators=indicators,
            keyword=keyword,
            selected_category_id=cat_id or 0,
            selected_status=status,
        )

    def post(self):
        action = self.get_body_argument("action", "")
        try:
            if action == "category_create":
                name = self.get_body_argument("name", "").strip()
                description = self.get_body_argument("description", "").strip()
                sort_order = _integer(self, "sort_order", 100)
                if not name:
                    raise ValueError("名称不能为空")
                if not LookoutCategoryRepository.create(name, description, sort_order):
                    raise ValueError("创建失败，名称可能重复")
                return self.redirect_with_message("/admin/modules/lookout", "类别创建成功")

            if action == "category_update":
                category_id = _integer(self, "category_id")
                name = self.get_body_argument("name", "").strip()
                description = self.get_body_argument("description", "").strip()
                sort_order = _integer(self, "sort_order", 100)
                if not name:
                    raise ValueError("名称不能为空")
                if not LookoutCategoryRepository.update(category_id, name, description, sort_order):
                    raise ValueError("更新失败")
                return self.redirect_with_message("/admin/modules/lookout", "类别信息已更新")

            if action == "category_delete":
                category_id = _integer(self, "category_id")
                if not LookoutCategoryRepository.delete(category_id):
                    raise ValueError("类别不存在")
                return self.redirect_with_message("/admin/modules/lookout", "类别已删除")

            if action == "indicator_create":
                code = self.get_body_argument("code", "").strip()
                name = self.get_body_argument("name", "").strip()
                category_id = _integer(self, "category_id") or None
                description = self.get_body_argument("description", "").strip()
                unit = self.get_body_argument("unit", "").strip()
                data_type = self.get_body_argument("data_type", "number")
                sort_order = _integer(self, "sort_order", 100)

                if not CODE_PATTERN.fullmatch(code):
                    raise ValueError("编码格式不正确")
                if not name:
                    raise ValueError("名称不能为空")
                if data_type not in {"number", "percentage", "currency", "text"}:
                    raise ValueError("数据类型无效")
                if not LookoutIndicatorRepository.create(code, name, category_id, description, unit, data_type, sort_order):
                    raise ValueError("创建失败，编码可能重复")
                return self.redirect_with_message("/admin/modules/lookout", "指标创建成功")

            if action == "indicator_update":
                indicator_id = _integer(self, "indicator_id")
                name = self.get_body_argument("name", "").strip()
                category_id = _integer(self, "category_id") or None
                description = self.get_body_argument("description", "").strip()
                unit = self.get_body_argument("unit", "").strip()
                data_type = self.get_body_argument("data_type", "number")
                sort_order = _integer(self, "sort_order", 100)
                status = self.get_body_argument("status", "enabled")

                if not name:
                    raise ValueError("名称不能为空")
                if data_type not in {"number", "percentage", "currency", "text"}:
                    raise ValueError("数据类型无效")
                if status not in {"enabled", "disabled"}:
                    raise ValueError("状态无效")
                if not LookoutIndicatorRepository.update(indicator_id, name, category_id, description, unit, data_type, sort_order, status):
                    raise ValueError("更新失败")
                return self.redirect_with_message("/admin/modules/lookout", "指标信息已更新")

            if action == "indicator_delete":
                indicator_id = _integer(self, "indicator_id")
                if not LookoutIndicatorRepository.delete(indicator_id):
                    raise ValueError("指标不存在")
                return self.redirect_with_message("/admin/modules/lookout", "指标已删除")

            if action == "indicator_toggle":
                indicator_id = _integer(self, "indicator_id")
                indicator = LookoutIndicatorRepository.get(indicator_id)
                if not indicator:
                    raise ValueError("指标不存在")
                new_status = "disabled" if indicator["status"] == "enabled" else "enabled"
                LookoutIndicatorRepository.set_status(indicator_id, new_status)
                return self.redirect_with_message("/admin/modules/lookout", "指标已启用" if new_status == "enabled" else "指标已停用")

            raise ValueError("未知操作")
        except ValueError as exc:
            self.redirect_with_message("/admin/modules/lookout", str(exc), "error")
