"""管理侧数智大屏模块控制器。"""

from __future__ import annotations

import random

import tornado.web

from app.controllers.base import AdminBaseHandler
from app.models.lookout import LookoutIndicatorRepository
from app.models.data import DataFileRepository
from app.models.task import TaskRepository


class AdminIntelligenceHandler(AdminBaseHandler):
    required_feature = "intelligence_screen"

    def get(self):
        indicators = LookoutIndicatorRepository.list_indicators("", None, "enabled")
        enabled_indicators = [i for i in indicators[:8]]
        
        for indicator in enabled_indicators:
            if indicator["data_type"] == "percentage":
                indicator["display_value"] = f"{random.randint(60, 98)}%"
            elif indicator["data_type"] == "currency":
                indicator["display_value"] = f"¥{random.randint(10000, 99999):,}"
            elif indicator["data_type"] == "number":
                indicator["display_value"] = f"{random.randint(100, 9999):,}"
            else:
                indicator["display_value"] = "N/A"
            indicator["trend"] = random.choice(["up", "down", "stable"])
            indicator["trend_value"] = f"{random.randint(1, 15)}{'%' if indicator['data_type'] == 'percentage' else ''}"

        file_stats = DataFileRepository.get_stats()
        task_counts = TaskRepository.count_by_status()
        today_tasks = TaskRepository.count_today()

        chart_data = {
            "categories": ["1月", "2月", "3月", "4月", "5月", "6月"],
            "sales": [1200, 1350, 1100, 1450, 1600, 1800],
            "visitors": [5200, 5800, 5100, 6200, 6800, 7200],
            "orders": [320, 380, 310, 420, 450, 510],
        }

        self.render_admin(
            "admin/intelligence.html",
            title="数智大屏 · 瞭望与问数系统",
            active_menu="intelligence_screen",
            indicators=enabled_indicators,
            file_stats=file_stats,
            task_counts=task_counts,
            today_tasks=today_tasks,
            chart_data=chart_data,
        )
