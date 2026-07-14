# 瞭望与问数系统 DataFinderAgentOS v0.1

基于 Tornado + SQLite 的政务数据智能问数系统原型。本版本完成 MVC 框架、双端认证、用户侧问数演示、管理工作台，以及用户、角色、功能、菜单四个真实权限管理模块。

## 技术栈

- Python 3.12 / Tornado 6.5.7
- SQLite3 + Repository 模式
- Tornado Template
- Layui 2.9.8（主要组件）
- Bootstrap 5.3.8（响应式辅助）
- 原生 CSS / JavaScript / Canvas

Layui 和 Bootstrap 已放入 `app/static/dist/`，运行时不依赖 CDN。

## 快速开始

```powershell
cd DataFinderAgentOS
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

浏览器访问：

- 用户端：<http://localhost:10010/>
- 管理端：<http://localhost:10010/admin/login>
- 演示管理员：`admin / 123456`

首次启动会自动创建或迁移数据库，初始化权限基础数据、运行时 Cookie Secret 和演示管理员。运行密钥、数据库、虚拟环境及缓存不会进入提交源码包。

## 已实现功能

- 用户注册、登录、退出和已登录重定向
- 普通用户/管理员端侧隔离、角色校验和管理端保护
- PBKDF2-SHA256 密码加盐哈希
- Secure Cookie、XSRF 和 SQL 参数化
- 深蓝沉浸式用户问数界面及数字员工演示入口
- 管理工作台、真实用户数、趋势图、任务表和安全基线
- 用户管理：搜索、筛选、新增、编辑、停用、重置密码和删除
- 角色管理：默认角色、自定义角色、端侧限制与功能授权
- 功能管理：新增、编辑、启用、禁用及自定义功能删除
- 菜单管理：功能绑定、显示控制、排序、预览和动态侧边栏
- PC、平板和手机响应式布局
- 无网络环境下加载全部 UI 资源

## 项目结构

```text
DataFinderAgentOS/
├── app.py                    # Tornado 入口，端口 10010
├── requirements.txt
├── config/                   # 端口、数据库、Cookie、未来 LLM 配置
├── database/                 # 运行时 SQLite 数据
├── docs/                     # AI 协作开发文档
├── test/                     # 单元与 HTTP 集成测试
└── app/
    ├── controllers/          # base / auth / home / admin
    ├── models/               # db / user / rbac Repository
    ├── templates/            # 用户侧模板
    │   └── admin/            # 管理侧模板
    └── static/               # CSS / JS / 本地组件库
```

## 测试

```powershell
.\venv\Scripts\python.exe -m unittest discover -s test -v
```

测试覆盖注册登录、端侧隔离、XSRF、SQL 注入式输入、用户 CRUD，以及角色—功能—菜单权限链路。

## 配置

| 环境变量 | 默认值 | 说明 |
|---|---:|---|
| `DATAFINDER_PORT` | `10010` | HTTP 端口 |
| `DATAFINDER_DEBUG` | `0` | 设置为 `1` 开启调试 |
| `DATAFINDER_DB_PATH` | `database/finderos.db` | 数据库路径 |
| `DATAFINDER_COOKIE_SECRET` | 自动生成 | 可从环境注入 Cookie Secret |
| `OPENAI_API_KEY` | 空 | 未来 LLM 服务层使用 |

## 产品路线

v0.1 不调用真实大模型，也不连接真实数据源。OpenAI 服务层、SSE、WebSocket、真实数字员工、采集任务、报表导出和大屏数据接入属于后续版本，详细约束见 `docs/`。

课程作业：day5-1 · 零界 · 齐语林
