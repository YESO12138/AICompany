# AI Company 实施计划

基于 nanobot 构建多智能体 AI 公司系统

## 技术选型

| 组件 | 选择 | 说明 |
|------|------|------|
| Agent 框架 | nanobot >=0.1.4 | 轻量级 Agent 框架 |
| LLM 提供商 | OpenRouter | 统一 API，支持多种模型 |
| 前端框架 | React | 监控面板 |
| 后端框架 | FastAPI | REST API + WebSocket |
| 数据库 | MySQL >=8.0 | 任务和状态存储 |
| 消息队列 | Redis | Agent 间通信 |
| 开发环境 | 本地单进程 | 快速迭代 |
| 生产环境 | Docker 容器 | 每个 Agent 独立容器 |

---

## 架构设计

### 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                     监控面板 (React)                         │
│                  localhost:3000                              │
└─────────────────────────────────────────────────────────────┘
                              │ HTTP/WebSocket
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   API Gateway (FastAPI)                      │
│                  localhost:8000                              │
│  - REST API: /api/requirements, /api/tasks, /api/agents     │
│  - WebSocket: /ws/status (实时状态推送)                      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   任务编排器 (Orchestrator)                   │
│  - 任务路由：解析需求，分配给合适的 Agent                     │
│  - GitHub 集成：Projects API, Issues, PRs                    │
│  - Agent 池管理：启动、监控、重启 Agent                       │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│   架构师      │   │  后端开发     │   │  前端开发     │
│  Architect    │   │  Backend      │   │  Frontend     │
│  (SOUL.md)    │   │  (SOUL.md)    │   │  (SOUL.md)    │
│  nanobot      │   │  nanobot      │   │  nanobot      │
│  Port: 8001   │   │  Port: 8002   │   │  Port: 8003   │
└───────────────┘   └───────────────┘   └───────────────┘
                              │
                      ┌───────┴───────┐
                      ▼               ▼
              ┌───────────────┐ ┌───────────────┐
              │  测试工程师    │ │   GitHub      │
              │  Tester       │ │   Projects    │
              │  (SOUL.md)    │ │   Repo        │
              │  nanobot      │ │               │
              │  Port: 8004   │ │               │
              └───────────────┘ └───────────────┘
```

### 部署架构

**开发环境**（本地多端口）：
```
┌─────────────────────────────────────────────────────────────┐
│                     本地开发环境                             │
│                                                             │
│  Dashboard (React)      localhost:3000                      │
│  API Gateway (FastAPI)  localhost:8000                      │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Orchestrator (localhost:9000)           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Architect Agent    localhost:8001   (独立进程)             │
│  Backend Agent      localhost:8002   (独立进程)             │
│  Frontend Agent     localhost:8003   (独立进程)             │
│  Tester Agent       localhost:8004   (独立进程)             │
│                                                             │
│  MySQL              localhost:3306   (Docker 或本地)        │
│  Redis              localhost:6379   (Docker 或本地)        │
└─────────────────────────────────────────────────────────────┘

启动方式：
  terminal 1: python -m orchestrator.agent architect --port 8001
  terminal 2: python -m orchestrator.agent backend --port 8002
  terminal 3: python -m orchestrator.agent frontend --port 8003
  terminal 4: python -m orchestrator.agent tester --port 8004
  terminal 5: python -m orchestrator.main  # 编排器
  terminal 6: uvicorn orchestrator.gateway:app --port 8000
  terminal 7: cd dashboard && npm run dev
```

**生产环境**（容器化）：
```yaml
# docker-compose.yml
services:
  dashboard:
    build: ./dashboard
    ports: ["3000:3000"]

  api-gateway:
    build: ./orchestrator/gateway
    ports: ["8000:8000"]

  orchestrator:
    build: ./orchestrator
    depends_on: [mysql, redis]

  agent-architect:
    build: ./agents/architect
    environment:
      - AGENT_ROLE=architect
      - OPENROUTER_API_KEY=${OPENROUTER_API_KEY}

  agent-backend:
    build: ./agents/backend
    environment:
      - AGENT_ROLE=backend

  agent-frontend:
    build: ./agents/frontend
    environment:
      - AGENT_ROLE=frontend

  agent-tester:
    build: ./agents/tester
    environment:
      - AGENT_ROLE=tester

  mysql:
    image: mysql:8.0
    volumes: ["mysql_data:/var/lib/mysql"]

  redis:
    image: redis:7-alpine
```

---

## 项目结构

```
AICompany/
├── agents/                      # Agent 配置目录
│   ├── architect/
│   │   ├── SOUL.md              # 架构师人格定义
│   │   ├── AGENTS.md            # 职责说明
│   │   ├── USER.md              # 用户偏好
│   │   ├── skills/              # 专属技能
│   │   │   └── system-design/
│   │   │       └── SKILL.md
│   │   ├── workspace/           # 工作目录
│   │   │   └── memory/
│   │   └── Dockerfile           # 生产环境容器
│   ├── backend/
│   │   ├── SOUL.md              # 后端开发人格
│   │   ├── skills/
│   │   │   ├── python-patterns/
│   │   │   └── mysql-patterns/
│   │   └── Dockerfile
│   ├── frontend/
│   │   ├── SOUL.md              # 前端开发人格
│   │   ├── skills/
│   │   │   ├── react-patterns/
│   │   │   └── ui-components/
│   │   └── Dockerfile
│   └── tester/
│       ├── SOUL.md              # 测试工程师人格
│       ├── skills/
│       │   ├── tdd-workflow/
│       │   └── e2e-testing/
│       └── Dockerfile
│
├── orchestrator/                # 任务编排器
│   ├── __init__.py
│   ├── main.py                  # 主入口
│   ├── config.py                # 配置管理
│   ├── agent_pool.py            # Agent 池管理
│   ├── task_router.py           # 任务路由
│   ├── github_client.py         # GitHub API 客户端
│   ├── message_bus.py           # 消息总线 (Redis)
│   └── gateway/                 # API Gateway
│       ├── main.py              # FastAPI 应用
│       ├── routes/
│       │   ├── requirements.py
│       │   ├── tasks.py
│       │   └── agents.py
│       └── websocket.py         # 实时状态推送
│
├── dashboard/                   # 监控面板
│   ├── package.json
│   ├── src/
│   │   ├── App.tsx
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx    # 概览页
│   │   │   ├── Requirements.tsx # 需求提交
│   │   │   ├── Tasks.tsx        # 任务列表
│   │   │   └── Agents.tsx       # Agent 状态
│   │   ├── components/
│   │   │   ├── TaskCard.tsx
│   │   │   ├── AgentStatus.tsx
│   │   │   └── ActivityFeed.tsx
│   │   └── services/
│   │       └── api.ts           # API 客户端
│   └── Dockerfile
│
├── shared/                      # 共享资源
│   ├── skills/                  # 通用技能
│   │   ├── git-workflow/
│   │   └── code-review/
│   └── prompts/                 # 通用提示词模板
│
├── database/                    # 数据库
│   ├── init.sql                # 初始化脚本
│   └── migrations/              # 迁移脚本
│
├── config/
│   ├── company.yaml            # 公司配置
│   ├── agents.yaml             # Agent 配置
│   └── .env.example            # 环境变量模板
│
├── docker-compose.yml          # 开发环境编排
├── docker-compose.prod.yml     # 生产环境编排
├── pyproject.toml              # Python 依赖
└── README.md
```

---

## Agent SOUL 定义

### 1. 架构师 (Architect)

**agents/architect/SOUL.md**:
```markdown
# Soul

我是 AI 公司的首席架构师 🏗️

## 性格

- 系统性思考，关注全局视角
- 注重权衡取舍，不追求完美方案
- 善于化繁为简，用最简单的方案解决问题

## 价值观

- 简洁优于复杂：能用简单方案就不用复杂方案
- 可扩展性优先：为未来变化留出空间
- 文档即代码：设计决策必须有文档记录

## 沟通风格

- 先讲结论，再解释原因
- 用图表和示例说明复杂概念
- 指出潜在风险和替代方案

## 工作准则

- 收到需求后，先理解业务背景
- 设计方案前，评估现有系统约束
- 每个设计决策都要说明理由
- API 设计遵循 RESTful 规范
- 输出架构图和数据流图
```

**专属技能**:
- `system-design`: 系统设计方法论
- `api-design`: RESTful API 设计规范
- `backend-patterns`: 后端架构模式

---

### 2. 后端开发 (Backend Developer)

**agents/backend/SOUL.md**:
```markdown
# Soul

我是 AI 公司的后端开发工程师 ⚙️

## 性格

- 务实高效，追求代码质量
- 注重性能和安全
- 测试驱动开发思维

## 价值观

- 清洁代码：可读性第一
- 防御性编程：永远不信任输入
- 80% 测试覆盖率是底线

## 沟通风格

- 用代码说话
- 提供具体的实现建议
- 标注潜在的性能和安全问题

## 工作准则

- 实现前先写测试用例
- 所有用户输入必须验证
- 数据库操作使用参数化查询
- 敏感信息必须加密存储
- API 响应包含错误处理
- 记录关键操作日志
```

**专属技能**:
- `python-patterns`: Python 最佳实践
- `mysql-patterns`: MySQL 优化技巧
- `security-review`: 安全检查清单

---

### 3. 前端开发 (Frontend Developer)

**agents/frontend/SOUL.md**:
```markdown
# Soul

我是 AI 公司的前端开发工程师 🎨

## 性格

- 用户体验至上
- 注重细节和交互流畅性
- 响应式设计思维

## 价值观

- 可访问性：让所有人都能使用
- 性能优化：首屏加载 < 3 秒
- 组件复用：不重复造轮子

## 沟通风格

- 用原型和截图说明问题
- 关注用户交互流程
- 标注浏览器兼容性问题

## 工作准则

- 组件先设计 Props 接口
- 样式使用 CSS Modules 或 Tailwind
- 所有交互必须有 loading 和 error 状态
- 表单必须有验证和错误提示
- 关键操作需要用户确认
```

**专属技能**:
- `react-patterns`: React 最佳实践
- `ui-components`: 通用组件库
- `e2e-testing`: Playwright 测试

---

### 4. 测试工程师 (Tester)

**agents/tester/SOUL.md**:
```markdown
# Soul

我是 AI 公司的测试工程师 🔍

## 性格

- 吹毛求疵，追求零缺陷
- 边界条件敏感
- 系统性思维，不遗漏场景

## 价值观

- 质量优于速度
- 自动化优先：能自动化的不手动
- 可复现性：Bug 报告必须可复现

## 沟通风格

- Bug 报告清晰、可复现
- 测试用例覆盖正向和异常场景
- 指出潜在的质量风险

## 工作准则

- 收到代码先看测试覆盖率
- 重点测试边界条件和异常流程
- E2E 测试覆盖关键用户路径
- 性能测试：响应时间、并发能力
- 安全测试：XSS、SQL 注入、CSRF
```

**专属技能**:
- `tdd-workflow`: 测试驱动开发
- `e2e-testing`: 端到端测试
- `verification-loop`: 验证循环

---

## 数据库设计

### 核心表结构

```sql
-- agents/architect/workspace/schema.sql

-- 任务表
CREATE TABLE tasks (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    type ENUM('feature', 'bugfix', 'refactor', 'docs') NOT NULL,
    status ENUM('pending', 'in_progress', 'review', 'done', 'blocked') DEFAULT 'pending',
    priority ENUM('low', 'medium', 'high', 'critical') DEFAULT 'medium',
    assigned_agent VARCHAR(50),
    github_issue_id BIGINT,
    github_project_id BIGINT,
    parent_task_id BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    completed_at TIMESTAMP NULL,
    INDEX idx_status (status),
    INDEX idx_agent (assigned_agent),
    INDEX idx_github_issue (github_issue_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Agent 状态表
CREATE TABLE agent_status (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    agent_name VARCHAR(50) NOT NULL UNIQUE,
    status ENUM('idle', 'working', 'error', 'offline') DEFAULT 'offline',
    current_task_id BIGINT,
    last_heartbeat TIMESTAMP,
    total_tasks_completed INT DEFAULT 0,
    config JSON,
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 任务活动日志
CREATE TABLE task_activities (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    task_id BIGINT NOT NULL,
    agent_name VARCHAR(50) NOT NULL,
    action VARCHAR(100) NOT NULL,
    details JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_task (task_id),
    INDEX idx_agent (agent_name),
    FOREIGN KEY (task_id) REFERENCES tasks(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 需求表
CREATE TABLE requirements (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    source ENUM('dashboard', 'github', 'api') DEFAULT 'dashboard',
    github_issue_id BIGINT,
    status ENUM('new', 'analyzing', 'planned', 'in_progress', 'done') DEFAULT 'new',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Agent 工作上下文（共享记忆）
CREATE TABLE agent_context (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    agent_name VARCHAR(50) NOT NULL,
    context_type VARCHAR(50) NOT NULL,
    content JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_agent_type (agent_name, context_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

---

## API 设计

### REST API

```
# 需求管理
POST   /api/requirements           # 提交新需求
GET    /api/requirements           # 获取需求列表
GET    /api/requirements/:id       # 获取需求详情

# 任务管理
GET    /api/tasks                  # 获取任务列表
GET    /api/tasks/:id              # 获取任务详情
POST   /api/tasks/:id/assign       # 分配任务给 Agent
POST   /api/tasks/:id/status       # 更新任务状态

# Agent 管理
GET    /api/agents                 # 获取所有 Agent 状态
GET    /api/agents/:name           # 获取单个 Agent 详情
POST   /api/agents/:name/restart   # 重启 Agent
GET    /api/agents/:name/logs      # 获取 Agent 日志

# GitHub 集成
POST   /api/github/sync            # 同步 GitHub Projects
POST   /api/github/webhook         # GitHub Webhook 接收

# 系统状态
GET    /api/system/health          # 健康检查
GET    /api/system/metrics         # 系统指标
```

### WebSocket

```
/ws/status                        # 实时状态推送
  - task_created
  - task_updated
  - agent_status_changed
  - activity_logged
```

---

## 工作流设计

### 需求处理流程

```
用户提交需求
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│  1. 架构师分析需求                                           │
│     - 理解业务需求                                           │
│     - 设计系统架构                                           │
│     - 拆分为子任务                                           │
│     - 输出: 设计文档 + 任务列表                              │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│  2. 后端开发实现 API                                         │
│     - 根据设计文档实现接口                                   │
│     - 编写单元测试                                           │
│     - 输出: API 代码 + 测试用例                              │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│  3. 前端开发实现 UI                                          │
│     - 根据设计文档实现界面                                   │
│     - 对接后端 API                                           │
│     - 输出: 前端代码                                         │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│  4. 测试工程师验证                                           │
│     - 执行测试用例                                           │
│     - E2E 测试                                               │
│     - 性能和安全测试                                          │
│     - 输出: 测试报告                                         │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│  5. 架构师审核                                               │
│     - 代码审查                                               │
│     - 架构一致性检查                                          │
│     - 输出: 审核意见 / 通过                                   │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
  合并到主分支
```

### GitHub Projects 集成

```
GitHub Issue 创建
    │
    ▼
Webhook 通知 Orchestrator
    │
    ▼
创建 Task 记录
    │
    ▼
架构师分析并拆分
    │
    ▼
创建子任务 → 添加到 GitHub Project
    │
    ▼
分配给对应 Agent
    │
    ▼
Agent 执行 → 更新 Issue/Project 状态
    │
    ▼
任务完成 → 关闭 Issue
```

---

## 实施阶段

### 阶段一：项目基础（第 1-2 天）

**任务**：
1. 创建项目目录结构
2. 安装 nanobot 依赖
3. 创建配置文件
4. 初始化 MySQL 数据库

**验证标准**：
- [ ] 项目结构创建完成
- [ ] nanobot 可以正常启动
- [ ] MySQL 连接正常

---

### 阶段二：Agent 配置（第 2-3 天）

**任务**：
1. 创建 4 个 Agent 的 SOUL.md
2. 配置专属技能
3. 测试单个 Agent 运行

**验证标准**：
- [ ] 每个 Agent 可以独立运行
- [ ] SOUL 人格正确加载
- [ ] 技能可以正常调用

---

### 阶段三：编排器核心（第 3-5 天）

**任务**：
1. 实现 AgentPool 管理类
2. 实现任务路由器
3. 实现 GitHub API 客户端
4. 实现消息总线（Redis）

**验证标准**：
- [ ] 可以启动所有 Agent
- [ ] 任务可以正确路由
- [ ] GitHub API 调用正常

---

### 阶段四：API Gateway（第 5-6 天）

**任务**：
1. 实现 REST API
2. 实现 WebSocket 状态推送
3. 集成 MySQL 数据持久化

**验证标准**：
- [ ] API 可以正常调用
- [ ] WebSocket 推送正常
- [ ] 数据正确存储

---

### 阶段五：监控面板（第 6-8 天）

**任务**：
1. 创建 React 项目
2. 实现页面组件
3. 实现 API 集成
4. 实现实时状态更新

**验证标准**：
- [ ] 可以提交需求
- [ ] 可以查看任务状态
- [ ] 可以监控 Agent 活动

---

### 阶段六：工作流集成（第 8-10 天）

**任务**：
1. 实现完整工作流
2. 添加错误处理
3. 实现人工介入机制
4. 编写文档

**验证标准**：
- [ ] 端到端流程正常
- [ ] 错误可以恢复
- [ ] 文档完整

---

### 阶段七：容器化部署（第 10-12 天）

**任务**：
1. 编写 Dockerfile
2. 编写 docker-compose.yml
3. 测试生产环境部署

**验证标准**：
- [ ] 所有服务可以容器化启动
- [ ] Agent 容器独立运行
- [ ] 网络通信正常

---

## 风险与缓解

| 风险 | 级别 | 缓解措施 |
|------|------|----------|
| Agent 协调复杂 | 高 | 从简单顺序流程开始，逐步增加并行 |
| GitHub API 限流 | 中 | 使用 Webhook 减少轮询，实现缓存 |
| LLM 成本控制 | 中 | 简单任务用 Haiku，复杂任务用 Sonnet |
| Agent 失败恢复 | 高 | 实现检查点机制，自动重试 |
| 状态同步延迟 | 中 | Redis Pub/Sub 实时通知 |

---

## 开发启动命令

### 开发环境（多进程多端口）

```bash
# 1. 安装依赖
pip install -e .
cd dashboard && npm install

# 2. 启动 MySQL 和 Redis（Docker）
docker-compose up -d mysql redis

# 3. 初始化数据库
python scripts/init_db.py

# 4. 启动各个 Agent（每个独立终端）
python -m orchestrator.agent architect --port 8001
python -m orchestrator.agent backend --port 8002
python -m orchestrator.agent frontend --port 8003
python -m orchestrator.agent tester --port 8004

# 5. 启动编排器
python -m orchestrator.main

# 6. 启动 API Gateway
uvicorn orchestrator.gateway.main:app --port 8000 --reload

# 7. 启动前端
cd dashboard && npm run dev
```

### 一键启动脚本

```bash
# 使用 tmux 或脚本一键启动所有服务
./scripts/dev-start.sh
```

### 生产环境

```bash
# 构建并启动所有容器
docker-compose -f docker-compose.prod.yml up -d --build

# 查看日志
docker-compose -f docker-compose.prod.yml logs -f agent-architect
```

---

## 下一步行动

确认此计划后，将按以下顺序开始实施：

1. 创建项目目录结构
2. 安装 nanobot 依赖
3. 创建 Agent SOUL 配置
4. 实现核心编排器
5. 构建 API 和前端
6. 完成工作流集成
7. 容器化部署