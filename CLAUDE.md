

## 文件功能：（搞懂下面12个文件，就能搞懂这个项目）
security.py — JWT token 生成、密码哈希
deps.py — 认证依赖链（验签、权限层级）
auth.py — 登录接口、API Key 生成
redirect.py — 短链接重定向 + BackgroundTasks
url.py — 短链接数据模型 + TTL 索引
user.py — 用户数据模型 + 登录验证
main.py — 应用入口、路由注册、CORS、异常处理
urls.py — 短链接 CRUD 接口

schemas/url.py | 请求/响应格式定义 | 定义了创建短链接时需要传什么字段、返回什么字段 |
| schemas/user.py | 用户请求/响应格式 | 同上，用户相关的字段定义 |

api/v1/endpoints/users.py | 用户管理接口 | 和 urls.py 写法一样，就是换成了用户的增删改查 |
db/init_db.py | 数据库初始化 | 连接 MongoDB + 创建默认管理员，启动时自动执行 |
core/config.py（所有配置项定义）

## 项目概述

Yang 是一个基于 FastAPI + MongoDB (Beanie ODM) + Redis 的短链接 RESTful API 服务，支持用户注册、JWT 认证、API Key 认证、短链接创建（含自定义 slug 和过期时间）、分页排序查询等功能。

## 环境配置

- Python 3.8+
- MongoDB 5.0+（通过 Docker 运行）
- 包管理：Poetry
- 所有配置通过 `.env` 文件注入，环境变量前缀为 `SHORTIFY_`
- 复制 `.env.example` 为 `.env` 即可使用默认配置
- 默认超级管理员：admin / 123456（见 `.env`）

## 启动方式

### Docker 启动（推荐）

```bash
# 需要先启动 Docker Desktop
docker-compose up --build
```

这会同时启动 MongoDB、Redis 和后端服务。首次启动会自动创建超级管理员账号。

### 本地开发启动

```bash
# 安装依赖
poetry install

# 需要本地 MongoDB 运行在 27017 端口，或修改 .env 中的 SHORTIFY_MONGODB_URI
poetry run python -m shortify
```

服务默认运行在 `http://localhost:8000`（`.env` 中 SHORTIFY_UVICORN_PORT 控制）。

API 文档：`http://localhost:8000/api/v1/docs`

## 开发命令

```bash
# 代码格式化
poetry run black shortify/
poetry run isort shortify/

# Lint 检查
poetry run ruff check shortify/

# 类型检查
poetry run mypy shortify/

# 全部检查（等同 CI）
./scripts/check
```

## 架构

全异步架构，所有数据库操作使用 `async/await`。

**路由层** (`app/api/`)：
- `v1/endpoints/auth.py` — 登录获取 JWT Token、生成 API Key
- `v1/endpoints/users.py` — 用户 CRUD、查看自己的短链接
- `v1/endpoints/urls.py` — 创建/查询/删除短链接
- `v1/deps.py` — 认证依赖链：支持 Bearer Token 和 API Key Query 两种方式，API Key 优先
- `redirect.py` — `GET /{ident}` 重定向，使用 BackgroundTasks 异步更新访问计数

**模型层** (`app/models/`)：
- Beanie Document 模型，直接映射 MongoDB collection
- `ShortUrl` 支持 ident（自动生成）和 slug（用户自定义）两种标识
- `expires_at` 字段利用 MongoDB TTL 索引自动过期删除

**核心** (`app/core/`)：
- `config.py` — Pydantic BaseSettings，从 `.env` 读取配置
- `security.py` — bcrypt 密码哈希 + JWT (HS256) + API Key 生成

**工具** (`app/utils/`)：
- `cbv.py` — 类视图装饰器，让同类接口共享 Depends 依赖
- `pagination.py` — 通用分页工具函数

**中间件** (`app/middlewares/`)：
- `correlation.py` — 请求追踪 ID（X-Request-ID），通过 ContextVar 传递到日志

## 认证流程

1. `POST /api/v1/auth/access-token`（用户名+密码）→ 返回 JWT
2. 后续请求 Header 带 `Authorization: Bearer <token>`
3. 或使用 Query 参数 `?api_key=<key>` 认证

权限分两级：`get_current_active_user`（普通用户）和 `get_current_active_superuser`（管理员）。

## 关键设计决策

- MongoDB 的 `expireAfterSeconds=0` TTL 索引用于自动清理过期短链接
- 重定向路由的访问计数通过 `BackgroundTasks` 异步执行，不阻塞 302 响应
- 短码生成基于 URL 的 MD5 哈希随机取字符，长度由 `URL_IDENT_LENGTH` 配置
- JSON 序列化使用 ORJSON 替代标准库 json，提升性能
- 日志使用 structlog，DEBUG 模式彩色输出，生产环境 JSON 格式
