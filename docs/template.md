# 开发模板规范

## Handler 模板

```python
class ExampleHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("example.html", title="示例")
```

Handler 只处理参数、权限和响应；SQL 放在 Repository，外部模型调用放在服务层。

管理端 Handler 必须声明功能编码：

```python
class AdminExampleHandler(AdminBaseHandler):
    required_feature = "example_management"

    def get(self):
        self.render_admin(
            "admin/example.html",
            title="示例管理 · 瞭望与问数系统",
            active_menu=self.required_feature,
        )
```

`AdminBaseHandler.prepare()` 会统一校验登录端、角色状态、功能授权和功能启用状态。

## Tornado 表单模板

```html
<form method="post" action="/example">
    {% raw xsrf_form_html() %}
    <input name="value" required>
</form>
```

## Repository 写入模板

```python
with connection_scope() as connection:
    connection.execute(
        "UPDATE example SET name = ? WHERE id = ?",
        (name, example_id),
    )
    connection.commit()
```

所有用户输入使用参数占位，写入后显式提交。角色、功能、菜单关系只能由 Repository 维护。

## 未来 WebSocket 模板

```python
class ExampleSocket(tornado.websocket.WebSocketHandler):
    def open(self):
        pass

    def on_message(self, message):
        self.write_message({"type": "ack"})
```

## 未来 SSE 模板

SSE Handler 设置 `Content-Type: text/event-stream`，按 `data: ...\n\n` 推送，并在客户端断开后停止生成。

## 未来 LLM 服务模板

服务层通过 `AsyncOpenAI` 接收配置层传入的模型、密钥和 Base URL，向 Controller 暴露普通异步方法或异步生成器。不得在模板、JavaScript 或 Controller 中嵌入 API Key。
