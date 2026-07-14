"""管理侧舆情大屏模块控制器。"""

from __future__ import annotations

import random

import tornado.web

from app.controllers.base import AdminBaseHandler


class AdminOpinionHandler(AdminBaseHandler):
    required_feature = "opinion_screen"

    def get(self):
        hot_topics = [
            {"id": 1, "title": "城市交通拥堵治理方案出台", "heat": 98, "sentiment": "positive", "source": "新闻网"},
            {"id": 2, "title": "智能政务服务平台上线试运行", "heat": 92, "sentiment": "positive", "source": "政务网"},
            {"id": 3, "title": "新能源汽车补贴政策调整", "heat": 88, "sentiment": "neutral", "source": "财经报"},
            {"id": 4, "title": "夏季用电高峰期保障措施", "heat": 85, "sentiment": "positive", "source": "电力局"},
            {"id": 5, "title": "垃圾分类新规实施效果显著", "heat": 82, "sentiment": "positive", "source": "环保网"},
            {"id": 6, "title": "智慧医疗系统建设进展", "heat": 78, "sentiment": "neutral", "source": "健康报"},
            {"id": 7, "title": "教育数字化转型加速推进", "heat": 75, "sentiment": "positive", "source": "教育厅"},
            {"id": 8, "title": "城市绿化覆盖率创新高", "heat": 72, "sentiment": "positive", "source": "园林局"},
        ]

        sentiment_dist = {
            "positive": random.randint(60, 75),
            "neutral": random.randint(20, 30),
            "negative": random.randint(5, 15),
        }

        hourly_data = {
            "hours": ["00:00", "04:00", "08:00", "12:00", "16:00", "20:00"],
            "counts": [120, 80, 350, 480, 420, 380],
        }

        source_dist = [
            {"name": "新闻媒体", "value": 45},
            {"name": "社交媒体", "value": 30},
            {"name": "政务平台", "value": 15},
            {"name": "其他", "value": 10},
        ]

        self.render_admin(
            "admin/opinion.html",
            title="舆情大屏 · 瞭望与问数系统",
            active_menu="opinion_screen",
            hot_topics=hot_topics,
            sentiment_dist=sentiment_dist,
            hourly_data=hourly_data,
            source_dist=source_dist,
        )
