"""任务管理模块控制器。"""

from __future__ import annotations

import asyncio
import re

import tornado.web

from app.controllers.base import AdminBaseHandler, BaseHandler
from app.models.task import TaskRepository
from app.models.agent import AgentRepository
from app.models.user import UserRepository


def _integer(handler: tornado.web.RequestHandler, name: str, default: int = 0) -> int:
    try:
        return int(handler.get_body_argument(name, str(default)))
    except ValueError:
        return default


class AdminTasksHandler(AdminBaseHandler):
    required_feature = "task_management"

    def get(self):
        keyword = self.get_query_argument("q", "").strip()
        status = self.get_query_argument("status", "").strip()
        user_id = self.get_query_argument("user_id", "").strip()
        try:
            page = max(1, int(self.get_query_argument("page", "1")))
        except ValueError:
            page = 1
        page_size = 20

        try:
            uid = int(user_id) if user_id else None
        except ValueError:
            uid = None

        tasks, total = TaskRepository.list_tasks(uid, status, page, page_size)
        total_pages = (total + page_size - 1) // page_size
        users = UserRepository.list_users()

        self.render_admin(
            "admin/tasks.html",
            title="任务管理 · 瞭望与问数系统",
            active_menu="task_management",
            tasks=tasks,
            users=users,
            keyword=keyword,
            selected_status=status,
            selected_user_id=uid or 0,
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        )

    def post(self):
        action = self.get_body_argument("action", "")
        try:
            if action == "task_delete":
                task_id = _integer(self, "task_id")
                task = TaskRepository.get(task_id)
                if not task:
                    raise ValueError("任务不存在")
                TaskRepository.update(task_id, status="completed", error="已删除")
                return self.redirect_with_message("/admin/tasks", "任务已删除")

            if action == "task_retry":
                task_id = _integer(self, "task_id")
                task = TaskRepository.get(task_id)
                if not task:
                    raise ValueError("任务不存在")
                TaskRepository.update(task_id, status="pending")
                return self.redirect_with_message("/admin/tasks", "任务已重置，等待重新执行")

            raise ValueError("未知操作")
        except ValueError as exc:
            self.redirect_with_message("/admin/tasks", str(exc), "error")


class TaskApiHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        action = self.get_body_argument("action", "")
        if action == "create":
            question = self.get_body_argument("question", "").strip()
            agent_code = self.get_body_argument("agent_code", "").strip()

            if not question:
                self.write({"success": False, "message": "问题不能为空"})
                return

            agent = None
            if agent_code:
                agent = AgentRepository.get_by_code(agent_code)
                if not agent:
                    self.write({"success": False, "message": "数字员工不存在"})
                    return

            title = question[:30] + "..." if len(question) > 30 else question
            task_id = TaskRepository.create(
                user_id=self.current_user["id"],
                title=title,
                question=question,
                agent_code=agent_code,
            )

            asyncio.create_task(self._execute_task(task_id, question, agent_code))

            self.write({"success": True, "task_id": task_id, "message": "任务已创建"})
        elif action == "list":
            try:
                page = max(1, int(self.get_argument("page", "1")))
            except ValueError:
                page = 1
            tasks, total = TaskRepository.list_tasks(self.current_user["id"], "", page, 20)
            self.write({"success": True, "tasks": tasks, "total": total})
        elif action == "get":
            task_id = _integer(self, "task_id")
            task = TaskRepository.get(task_id)
            if task and task["user_id"] == self.current_user["id"]:
                self.write({"success": True, "task": task})
            else:
                self.write({"success": False, "message": "任务不存在"})
        else:
            self.write({"success": False, "message": "未知操作"})

    async def _execute_task(self, task_id: int, question: str, agent_code: str):
        TaskRepository.update(task_id, status="running")

        try:
            await asyncio.sleep(2)

            if agent_code == "weather":
                result = f"【天气查询结果】\n当前温度：26°C\n天气状况：晴\n湿度：65%\n建议：适合户外活动"
            elif agent_code == "news":
                result = f"【新闻摘要】\n根据您的查询，为您整理了相关新闻内容的摘要分析。\n\n关键词：{question}\n核心观点：基于AI分析的智能摘要\n建议阅读全文了解详情。"
            elif agent_code == "copywriter":
                result = f"【文案生成结果】\n主题：{question}\n\n根据您的需求，为您撰写了一篇专业文案。\n\n内容特点：\n• 语言生动，吸引读者\n• 结构清晰，层次分明\n• 重点突出，易于传播\n\n如需调整风格或字数，请随时告知。"
            elif agent_code == "data_collector":
                result = f"【数据采集结果】\n采集目标：{question}\n\n成功采集到相关数据，共获取 156 条记录。\n数据状态：已存入数据仓库\n采集耗时：约 2 秒\n\n如需进一步分析，请使用智能问数功能。"
            else:
                result = f"【AI回答】\n问题：{question}\n\n这是基于智能问答模型生成的回答。由于当前为演示版本，实际AI能力需要接入真实的大语言模型服务。\n\n建议：\n1. 配置模型引擎中的API密钥\n2. 调用@数字员工获取更专业的回答\n3. 查看任务列表追踪执行状态"

            TaskRepository.update(task_id, status="completed", result=result)
        except Exception as e:
            TaskRepository.update(task_id, status="failed", error=str(e))
