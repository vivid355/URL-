<div align="center">
<h1><a href="https://github.com/vivid355/URL-"><b>Yang</b></a></h1>
<a href="https://www.python.org">
    <img src="https://img.shields.io/badge/Python-3.8+-3776AB.svg?style=flat&logo=python&logoColor=white" alt="Python">
</a>
<a href="https://github.com/psf/black">
    <img src="https://img.shields.io/static/v1?label=code%20style&message=black&color=black&style=flat" alt="Code Style: black">
</a>
<a href="https://github.com/pre-commit/pre-commit">
    <img src="https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit&logoColor=white&style=flat" alt="pre-commit">
</a>
</div>

## 目录

- [简介](#简介)
- [功能特性](#功能特性)
- [环境要求](#环境要求)
- [快速开始](#快速开始)
    - [1. 克隆仓库](#1-克隆仓库)
    - [2. 安装依赖](#2-安装依赖)
    - [3. 配置环境变量](#3-配置环境变量)
        - [应用配置](#应用配置)
        - [日志配置](#日志配置)
        - [MongoDB 配置](#mongodb-配置)
        - [Redis 配置](#redis-配置)
        - [超级管理员配置](#超级管理员配置)
        - [认证配置](#认证配置)
        - [短链接配置](#短链接配置)
    - [4. 启动服务](#4-启动服务)
        - [Docker 启动（推荐）](#docker-启动推荐)
        - [手动启动](#手动启动)
- [API 文档](#api-文档)
- [项目结构](#项目结构)
    - [添加新的 API 路由](#添加新的-api-路由)
- [技术栈](#技术栈)
- [许可证](#许可证)

## 简介

**Yang** 是一个基于 Python + FastAPI 构建的高性能短链接 RESTful API 服务。全异步架构，支持用户注册、JWT 认证、API Key 认证、短链接创建与管理、访问统计等功能。使用 MongoDB 作为持久化存储，Redis 作为热数据缓存层。

## 功能特性

- 🐳 Docker 一键部署，开箱即用
- ⚡ 全异步非阻塞架构
- 🚀 Redis 缓存层，热点短链接毫秒级响应
- 🔐 OAuth2 JWT + API Key 双认证模式
- 📄 分页、排序、过滤支持
- 🌐 CORS 跨域支持
- 📝 结构化日志（structlog）
- 🔗 请求追踪 ID（X-Request-ID）
- 🏷️ 类视图装饰器，减少重复代码
- 📦 Poetry 依赖管理
- ✅ pre-commit 代码质量保障（black + isort + ruff + mypy）

## 环境要求

**Docker 部署：**
- [Docker] + [Docker-Compose]

**手动部署：**
- Python 3.8+
- [Poetry] 依赖管理工具
- 运行中的 [MongoDB] 实例
- 运行中的 Redis 实例（可选，可通过配置关闭）

## 快速开始

### 1. 克隆仓库

```bash
git clone https://github.com/vivid355/URL-.git
```

### 2. 安装依赖

> ⚠️ 如果使用 Docker 启动，可跳过此步骤。

```bash
poetry config --local virtualenvs.in-project true
poetry install
```

Linux 用户也可直接运行安装脚本：

```bash
chmod +x scripts/install
./scripts/install
```

### 3. 配置环境变量

所有环境变量通过 `.env` 文件注入，前缀为 `SHORTIFY_`。复制 `.env.example` 为 `.env` 后按需修改即可。

> 注意：所有环境变量**区分大小写**。

#### 应用配置

| 变量名 | 说明 | 默认值 | 类型 |
|--------|------|--------|------|
| `PROJECT_NAME` | 项目名称 | `Yang` | `string` |
| `PROJECT_VERSION` | 项目版本 | 当前版本号 | `string` |
| `API_V1_STR` | API 版本前缀 | `v1` | `string` |
| `DEBUG` | 调试模式 | `True` | `boolean` |
| `CORS_ORIGINS` | 允许的跨域来源列表 | `[]`（允许所有） | `list[string]` |
| `USE_CORRELATION_ID` | 启用请求追踪 ID | `True` | `boolean` |
| `UVICORN_HOST`* | Uvicorn 监听地址 | `-` | `string` |
| `UVICORN_PORT`* | Uvicorn 监听端口 | `-` | `integer` |

#### 日志配置

| 变量名 | 说明 | 默认值 | 类型 |
|--------|------|--------|------|
| `LOG_LEVEL` | 日志级别 | `INFO` | `string` |

#### MongoDB 配置

| 变量名 | 说明 | 默认值 | 类型 |
|--------|------|--------|------|
| `MONGODB_URI` | MongoDB 连接地址 | `mongodb://db:27017/` | `string` |
| `MONGODB_DB_NAME` | 数据库名称 | `shortify` | `string` |

#### Redis 配置

| 变量名 | 说明 | 默认值 | 类型 |
|--------|------|--------|------|
| `REDIS_URI` | Redis 连接地址 | `redis://redis:6379/0` | `string` |
| `REDIS_CACHE_ENABLE` | 启用缓存 | `True` | `boolean` |
| `REDIS_CACHE_TTL` | 缓存过期时间（秒） | `21600`（6小时） | `integer` |

#### 超级管理员配置

| 变量名 | 说明 | 默认值 | 类型 |
|--------|------|--------|------|
| `FIRST_SUPERUSER`* | 超级管理员用户名 | `-` | `string` |
| `FIRST_SUPERUSER_EMAIL`* | 超级管理员邮箱 | `-` | `string` |
| `FIRST_SUPERUSER_PASSWORD`* | 超级管理员密码 | `-` | `string` |

#### 认证配置

| 变量名 | 说明 | 默认值 | 类型 |
|--------|------|--------|------|
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT 过期时间（分钟） | `1440`（24小时） | `integer` |
| `SECRET_KEY` | JWT 签名密钥 | 随机 43 字符 | `string` |

#### 短链接配置

| 变量名 | 说明 | 默认值 | 类型 |
|--------|------|--------|------|
| `URL_IDENT_LENGTH` | 短码长度 | `7` | `integer` |

### 4. 启动服务

#### Docker 启动（推荐）

一条命令同时启动 MongoDB、Redis 和后端服务：

```bash
docker compose up -d
```

#### 手动启动

需要本地运行 MongoDB 和 Redis，并相应修改 `.env` 中的连接地址：

```bash
python -m shortify
```

服务默认运行在 `http://{UVICORN_HOST}:{UVICORN_PORT}`。

## API 文档

启动后访问 `/api/v1/docs` 即可查看 Swagger 交互式 API 文档。

### 核心接口

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|
| `POST` | `/api/v1/auth/access-token` | 登录获取 JWT | 用户名+密码 |
| `POST` | `/api/v1/users` | 注册用户 | 无 |
| `GET` | `/api/v1/users/me` | 查看当前用户信息 | JWT / API Key |
| `GET` | `/api/v1/users/me/urls` | 查看我的短链接 | JWT / API Key |
| `POST` | `/api/v1/urls` | 创建短链接 | JWT / API Key |
| `GET` | `/api/v1/urls` | 查询短链接列表 | JWT / API Key |
| `DELETE` | `/api/v1/urls/{ident}` | 删除短链接 | JWT / API Key |
| `GET` | `/{ident}` | 重定向到原始 URL（302） | 无 |

### 认证方式

支持两种认证方式，API Key 优先级更高：

1. **Bearer Token**：Header 中携带 `Authorization: Bearer <jwt_token>`
2. **API Key**：Query 参数 `?api_key=<your_api_key>`

权限分两级：
- `get_current_active_user` — 普通用户
- `get_current_active_superuser` — 管理员

## 项目结构

```
./shortify
│    __init__.py
│    __main__.py              # 开发服务器入口
├─── app                      # 主应用
│   │    main.py              # FastAPI 应用实例和生命周期
│   │    __init__.py          # 版本号
│   ├─── api                  # API 路由层
│   │   ├─── v1/endpoints     # 各模块接口（auth、users、urls）
│   │   ├─── v1/deps.py       # 认证依赖链
│   │   └─── redirect.py      # 短链接重定向 + 缓存
│   ├─── core                 # 核心配置
│   │   ├─── config.py        # 所有配置项
│   │   ├─── security.py      # JWT + 密码哈希
│   │   └─── logging.py       # 日志配置
│   ├─── db                   # 数据库层
│   │   ├─── init_db.py       # MongoDB 初始化
│   │   └─── redis.py         # Redis 连接和缓存工具
│   ├─── middlewares          # ASGI 中间件
│   ├─── models               # 数据模型（Beanie ODM）
│   ├─── schemas              # Pydantic 请求/响应模型
│   ├─── static               # 静态文件
│   └─── utils                # 工具函数
```

### 添加新的 API 路由

所有 v1 路由统一在 `shortify/app/api/v1/__init__.py` 中注册：

```python
# shortify/app/api/v1/__init__.py
from fastapi import APIRouter

from shortify.app.api.v1.endpoints import auth, urls, users
from shortify.app.core.config import settings

router = APIRouter(prefix=f"/{settings.API_V1_STR}")
router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
router.include_router(users.router, prefix="/users", tags=["Users"])
router.include_router(urls.router, prefix="/urls", tags=["URLs"])
```

添加新模块只需 3 步：

1. 在 `shortify/app/api/v1/endpoints/` 下新建模块文件
2. 创建 `APIRouter` 实例并定义路由
3. 在 `__init__.py` 中 `include_router` 注册

## 技术栈

| 组件 | 用途 |
|------|------|
| [FastAPI] | Web 框架 |
| [MongoDB] | 持久化数据库 |
| [Redis] | 缓存层 |
| [beanie] | MongoDB ODM |
| [structlog] | 结构化日志 |
| [Poetry] | 依赖管理 |
| [pre-commit] | Git 提交钩子 |
| [ruff] | Linter |
| [black] + [isort] | 代码格式化 |
| [mypy] | 类型检查 |

## 许可证

本项目基于 [GPL-3.0] 许可证开源。

<p align="center">&mdash; ⚡ &mdash;</p>

[FastAPI]: https://github.com/tiangolo/fastapi "高性能 Python Web 框架"
[MongoDB]: https://www.mongodb.com/ "通用文档型分布式数据库"
[Redis]: https://redis.io/ "内存键值数据库"
[Poetry]: https://python-poetry.org/ "Python 依赖管理与打包工具"
[pre-commit]: https://pre-commit.com/ "多语言预提交钩子管理框架"
[black]: https://github.com/psf/black "Python 代码格式化工具"
[GPL-3.0]: https://www.gnu.org/licenses/gpl-3.0.en.html "GNU 通用公共许可证 v3.0"
[structlog]: https://www.structlog.org/en/stable/ "Python 结构化日志"
[beanie]: https://github.com/roman-right/beanie "Python MongoDB ODM"
[isort]: https://github.com/PyCQA/isort "Python import 排序工具"
[mypy]: https://github.com/python/mypy "Python 静态类型检查"
[ruff]: https://github.com/charliermarsh/ruff "极速 Python Linter"
[Docker]: https://github.com/docker/
[Docker-Compose]: https://github.com/docker/compose "Docker 多容器编排工具"
