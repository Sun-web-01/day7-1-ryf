"""管理侧数据仓库模块控制器。"""

from __future__ import annotations

import re

import tornado.web

from app.controllers.base import AdminBaseHandler
from app.models.data import DataCatalogRepository, DataFileRepository

CODE_PATTERN = re.compile(r"^[a-z][a-z0-9_]{2,40}$")


def _integer(handler: tornado.web.RequestHandler, name: str, default: int = 0) -> int:
    try:
        return int(handler.get_body_argument(name, str(default)))
    except ValueError:
        return default


class AdminDataHandler(AdminBaseHandler):
    required_feature = "data_management"

    def get(self):
        keyword = self.get_query_argument("q", "").strip()
        catalog_id = self.get_query_argument("catalog_id", "").strip()
        status = self.get_query_argument("status", "").strip()
        try:
            page = max(1, int(self.get_query_argument("page", "1")))
        except ValueError:
            page = 1
        page_size = 20

        try:
            cat_id = int(catalog_id) if catalog_id else None
        except ValueError:
            cat_id = None

        action = self.get_query_argument("action", "")
        if action == "get_catalog":
            catalog_id = _integer(self, "id")
            catalog = DataCatalogRepository.get(catalog_id)
            self.write(catalog or {})
            return
        if action == "get_file":
            file_id = _integer(self, "id")
            file = DataFileRepository.get(file_id)
            self.write(file or {})
            return

        catalogs = DataCatalogRepository.list_catalogs()
        tree = DataCatalogRepository.build_tree(catalogs)
        files, total = DataFileRepository.list_files(keyword, cat_id, status, page, page_size)
        total_pages = (total + page_size - 1) // page_size

        selected_catalog = None
        if cat_id:
            for cat in catalogs:
                if cat["id"] == cat_id:
                    selected_catalog = cat
                    break

        file_stats = DataFileRepository.get_stats()
        self.render_admin(
            "admin/data.html",
            title="数据仓库 · 瞭望与问数系统",
            active_menu="data_management",
            tree=tree,
            catalogs=catalogs,
            files=files,
            file_stats=file_stats,
            selected_catalog=selected_catalog,
            catalog_id=cat_id,
            keyword=keyword,
            selected_status=status,
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        )

    def post(self):
        action = self.get_body_argument("action", "")
        try:
            if action == "catalog_create":
                code = self.get_body_argument("code", "").strip()
                name = self.get_body_argument("name", "").strip()
                parent_id = _integer(self, "parent_id") or None
                description = self.get_body_argument("description", "").strip()
                data_type = self.get_body_argument("data_type", "dataset")
                storage_type = self.get_body_argument("storage_type", "database")
                sort_order = _integer(self, "sort_order", 100)

                if not CODE_PATTERN.fullmatch(code):
                    raise ValueError("编码格式不正确")
                if not name:
                    raise ValueError("名称不能为空")
                if data_type not in {"dataset", "table", "api", "file"}:
                    raise ValueError("数据类型无效")
                if storage_type not in {"database", "file", "cloud", "api"}:
                    raise ValueError("存储类型无效")
                if not DataCatalogRepository.create(code, name, parent_id, description, data_type, storage_type, sort_order):
                    raise ValueError("创建失败，编码可能重复")
                return self.redirect_with_message("/admin/modules/data", "目录创建成功")

            if action == "catalog_update":
                catalog_id = _integer(self, "catalog_id")
                name = self.get_body_argument("name", "").strip()
                parent_id = _integer(self, "parent_id") or None
                description = self.get_body_argument("description", "").strip()
                data_type = self.get_body_argument("data_type", "dataset")
                storage_type = self.get_body_argument("storage_type", "database")
                sort_order = _integer(self, "sort_order", 100)
                status = self.get_body_argument("status", "enabled")

                if not name:
                    raise ValueError("名称不能为空")
                if data_type not in {"dataset", "table", "api", "file"}:
                    raise ValueError("数据类型无效")
                if storage_type not in {"database", "file", "cloud", "api"}:
                    raise ValueError("存储类型无效")
                if status not in {"enabled", "disabled"}:
                    raise ValueError("状态无效")
                if not DataCatalogRepository.update(catalog_id, name, parent_id, description, data_type, storage_type, sort_order, status):
                    raise ValueError("更新失败")
                return self.redirect_with_message("/admin/modules/data", "目录信息已更新")

            if action == "catalog_delete":
                catalog_id = _integer(self, "catalog_id")
                if not DataCatalogRepository.delete(catalog_id):
                    raise ValueError("目录不存在")
                return self.redirect_with_message("/admin/modules/data", "目录已删除")

            if action == "catalog_toggle":
                catalog_id = _integer(self, "catalog_id")
                catalog = DataCatalogRepository.get(catalog_id)
                if not catalog:
                    raise ValueError("目录不存在")
                new_status = "disabled" if catalog["status"] == "enabled" else "enabled"
                DataCatalogRepository.set_status(catalog_id, new_status)
                return self.redirect_with_message("/admin/modules/data", "目录已启用" if new_status == "enabled" else "目录已停用")

            if action == "file_create":
                name = self.get_body_argument("name", "").strip()
                file_name = self.get_body_argument("file_name", "").strip() or name
                catalog_id = _integer(self, "catalog_id") or None
                file_type = self.get_body_argument("file_type", "").strip()
                status = self.get_body_argument("status", "uploaded")

                if not name:
                    raise ValueError("文件名不能为空")
                if status not in {"uploaded", "processed", "archived"}:
                    raise ValueError("状态无效")
                if not DataFileRepository.create(name, file_name, catalog_id, 0, file_type, status):
                    raise ValueError("创建失败")
                return self.redirect_with_message("/admin/modules/data", "文件创建成功")

            if action == "file_update":
                file_id = _integer(self, "file_id")
                name = self.get_body_argument("name", "").strip()
                catalog_id = _integer(self, "catalog_id") or None
                file_type = self.get_body_argument("file_type", "").strip()
                status = self.get_body_argument("status", "uploaded")

                if not name:
                    raise ValueError("文件名不能为空")
                if status not in {"uploaded", "processed", "archived"}:
                    raise ValueError("状态无效")
                if not DataFileRepository.update(file_id, name, catalog_id, file_type, status):
                    raise ValueError("更新失败")
                return self.redirect_with_message("/admin/modules/data", "文件信息已更新")

            if action == "file_delete":
                file_id = _integer(self, "file_id")
                if not DataFileRepository.delete(file_id):
                    raise ValueError("文件不存在")
                return self.redirect_with_message("/admin/modules/data", "文件已删除")

            raise ValueError("未知操作")
        except ValueError as exc:
            self.redirect_with_message("/admin/modules/data", str(exc), "error")
