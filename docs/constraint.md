# 全局技术约束

## 1. 架构

- Python + Tornado，入口固定为 `app.py`，默认端口 `10010`。
- 采用 MVC：Controller 处理参数与响应，Repository 处理 SQL，Tornado Template 负责视图。
- 用户侧模板位于 `app/templates/`，管理侧位于 `app/templates/admin/`。
- 所有配置集中在 `config/`，Handler 中禁止写密钥或外部服务地址。

## 2. 权限模型

- 账号只归属一个角色；角色通过 `role_features` 获得多个功能。
- 功能是权限判定的唯一能力标识，Handler 通过 `required_feature` 声明所需功能。
- 菜单必须绑定功能，左侧导航按角色授权、功能状态、菜单状态三者交集生成。
- `access_scope=user` 只能登录用户侧，`access_scope=admin` 只能登录管理侧。
- 功能被禁用后，对应 Handler 返回 403，相关菜单不再显示。
- 内置数据禁止物理删除，允许停用；自定义数据删除时依靠外键级联清理映射。
- 禁止停用、降级或删除当前管理员，禁止删除最后一个可用管理员。

## 3. 前端

- Layui 2.9.8 为主要组件，Bootstrap 5.3.8 只做响应式辅助。
- 两套组件全部本地化在 `app/static/dist/`，禁止 CDN。
- 后台使用顶部状态栏、左侧权限菜单和右侧内容区；移动端菜单变为抽屉。
- 管理表格在窄屏允许横向滚动；弹窗表单可用键盘操作并具有明确焦点。

## 4. 安全

- Secure Cookie + HttpOnly + SameSite=Lax。
- 所有 POST 请求必须包含 XSRF Token。
- SQL 全部使用 `?` 参数占位，禁止拼接用户输入；仅固定白名单排序操作可拼接 SQL 关键字。
- 密码使用随机盐 + PBKDF2-SHA256 100,000 轮，不存明文。
- Cookie Secret 优先从环境变量读取，否则保存到不提交的运行时文件。
- 不信任表单中的 ID、角色、状态和路由，Controller 必须重新校验。

## 5. 未来通信能力

- WebSocket 规划路由 `/ws/...`，SSE 规划路由 `/sse/chat`。
- OpenAI SDK 只能由独立服务层封装，禁止 Controller 直连。
- v0.1 只保留接口说明，不实现或伪造实时通信。
