# AI Company - Multi-Agent AI Company System

基于 [nanobot](https://github.com/HKUDS/nanobot) 框架构建的多 Agent AI 公司系统。

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                      Dashboard (React)                       │
│                        端口: 3000                            │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      API Gateway                             │
│                        端口: 8000                            │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     Orchestrator                             │
│                        端口: 9000                            │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Architect   │    │   Backend    │    │   Frontend   │
│   端口:8001  │    │   端口:8002  │    │   端口:8003  │
└──────────────┘    └──────────────┘    └──────────────┘
                              │
                      ┌───────┴───────┐
                      ▼               ▼
              ┌──────────────┐  ┌──────────────┐
              │    Tester    │  │   GitHub     │
              │   端口:8004  │  │   Projects   │
              └──────────────┘  └──────────────┘
```

## Agent 角色

| Agent | 职责 | 端口 |
|-------|------|------|
| 架构师 | 系统设计、API 设计、技术选型 | 8001 |
| 后端开发 | API 实现、数据库设计、业务逻辑 | 8002 |
| 前端开发 | UI 组件、页面实现、交互设计 | 8003 |
| 测试工程师 | 测试用例、自动化测试、质量保证 | 8004 |

## 技术栈

- **框架**: nanobot + FastAPI
- **LLM**: OpenRouter (支持多种模型)
- **前端**: React + TypeScript + Tailwind CSS
- **数据库**: MySQL 8.0
- **缓存**: Redis
- **容器**: Docker + Docker Compose

## 快速开始

### 1. 环境准备

```bash
# 克隆项目
git clone <repo-url>
cd AICompany

# 安装 Python 依赖
pip install -e .

# 安装前端依赖
cd dashboard && npm install && cd ..
```

### 2. 配置

```bash
# 复制环境变量模板
cp config/.env.example config/.env

# 编辑配置文件
vim config/.env
```

必需的环境变量:
- `OPENROUTER_API_KEY`: OpenRouter API 密钥
- `GITHUB_TOKEN`: GitHub 个人访问令牌
- `MYSQL_PASSWORD`: MySQL 密码
- `REDIS_PASSWORD`: Redis 密码（可选）

### 3. 启动开发环境

```bash
# 启动 MySQL 和 Redis
docker-compose up -d

# 启动所有服务
chmod +x scripts/dev.sh
./scripts/dev.sh
```

### 4. 访问

- **Dashboard**: http://localhost:3000
- **API 文档**: http://localhost:8000/docs

## 项目结构

```
AICompany/
├── agents/                 # Agent 配置和技能
│   ├── architect/         # 架构师
│   │   ├── SOUL.md       # 灵魂定义
│   │   ├── AGENTS.md     # 角色定义
│   │   └── skills/       # 技能库
│   ├── backend/          # 后端开发
│   ├── frontend/         # 前端开发
│   ├── tester/           # 测试工程师
│   └── shared/           # 共享技能
├── app/                   # 应用代码
│   ├── gateway/          # API Gateway
│   ├── orchestrator/     # 编排器
│   └── agent/            # Agent 基类和实现
├── dashboard/             # React 前端
├── config/                # 配置文件
│   ├── company.yaml      # 主配置
│   └── .env.example      # 环境变量模板
├── database/              # 数据库脚本
├── docker-compose.yml     # 开发环境
├── docker-compose.prod.yml # 生产环境
└── scripts/               # 工具脚本
```

## Agent SOUL 机制

每个 Agent 通过 `SOUL.md` 定义其个性、价值观和工作准则：

```yaml
---
description: "架构师角色定义"
nanobot:
  always: true
---

# SOUL

## 核心价值观
- 简洁至上
- 可扩展性优先
- 文档驱动

## 工作准则
- 需求分析: 深入理解业务需求
- 架构设计: 选择合适的技术方案
- API 设计: RESTful 规范
```

## 技能系统

每个 Agent 可以拥有多个技能（`skills/` 目录下的 `SKILL.md` 文件）：

```yaml
---
description: "React 组件设计模式"
nanobot:
  always: true
---

# React Patterns

## 组件设计原则
...
```

## 生产部署

```bash
# 构建镜像
docker-compose -f docker-compose.prod.yml build

# 启动所有服务
docker-compose -f docker-compose.prod.yml up -d
```

## GitHub Projects 集成

系统支持与 GitHub Projects 集成：

1. 创建 GitHub Project
2. 配置 Project ID 到 `config/company.yaml`
3. Agent 可以自动创建和管理 Issues

## API 端点

### Gateway

| 端点 | 方法 | 描述 |
|------|------|------|
| `/api/v1/tasks` | POST | 创建任务 |
| `/api/v1/tasks/{id}` | GET | 获取任务状态 |
| `/api/v1/requirements` | POST | 提交需求 |
| `/api/v1/agents` | GET | 列出 Agent 状态 |
| `/api/v1/dashboard/stats` | GET | 仪表盘统计 |

### Agent

| 端点 | 方法 | 描述 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/api/task` | POST | 执行任务 |
| `/api/skills` | GET | 列出技能 |

## 许可证

MIT