"""
编排器核心 - 任务路由和 Agent 协调
支持 GitHub Issue/Project 集成
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import asyncio
import redis.asyncio as redis
import json
import uuid
from datetime import datetime
import os
import httpx
from enum import Enum
import logging

from app.config.loader import get_config
from app.services.github_service import GitHubService, GitHubConfig

logger = logging.getLogger(__name__)

# 加载配置
config = get_config()

app = FastAPI(title="AI Company Orchestrator")

# Redis
redis_client: redis.Redis = None

# GitHub Service
github_service: GitHubService = None


async def get_github_service() -> Optional[GitHubService]:
    """获取 GitHub 服务实例"""
    global github_service

    # 从 Redis 获取配置
    redis_token = await redis_client.hget("config:git", "token")
    token = None
    if redis_token:
        token = redis_token.decode('utf-8').strip() if isinstance(redis_token, bytes) else redis_token.strip()

    if not token:
        token = config.github.token.strip() if config.github.token else None

    if not token or token.startswith("your_"):
        logger.warning("GitHub token not configured")
        return None

    redis_repo = await redis_client.hget("config:git", "repository")
    repository = None
    if redis_repo:
        repository = redis_repo.decode('utf-8').strip() if isinstance(redis_repo, bytes) else redis_repo.strip()

    if not repository:
        repository = config.github.repository

    if not repository:
        logger.warning("GitHub repository not configured")
        return None

    redis_project = await redis_client.hget("config:git", "project_id")
    project_id = None
    if redis_project:
        project_id = redis_project.decode('utf-8').strip() if isinstance(redis_project, bytes) else redis_project.strip()

    if not project_id:
        project_id = config.github.project_id

    return GitHubService(GitHubConfig(
        token=token,
        repository=repository,
        project_id=project_id
    ))

# 模型
class TaskStatus(str, Enum):
    PENDING = "pending"
    ANALYZING = "analyzing"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"  # 开发完成，待测试
    TESTING = "testing"
    TESTED = "tested"  # 测试通过
    COMPLETED = "completed"
    FAILED = "failed"


class RequirementStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    ANALYZING = "analyzing"
    ANALYZED = "analyzed"
    DEVELOPING = "developing"
    TESTING = "testing"
    COMPLETED = "completed"
    FAILED = "failed"

class TaskBase(BaseModel):
    title: str
    description: str
    type: Optional[str] = None
    priority: Optional[str] = "medium"
    context: Optional[Dict[str, Any]] = None

class Task(TaskBase):
    id: str
    status: TaskStatus
    assigned_agent: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class Requirement(BaseModel):
    title: str
    description: str
    priority: Optional[str] = "medium"
    attachments: Optional[List[str]] = None

# Agent 端点
AGENT_ENDPOINTS = {
    "architect": "http://localhost:8001",
    "backend": "http://localhost:8002",
    "frontend": "http://localhost:8003",
    "tester": "http://localhost:8004",
}

@app.on_event("startup")
async def startup():
    global redis_client
    redis_client = redis.from_url(config.database.redis_url)

@app.on_event("shutdown")
async def shutdown():
    if redis_client:
        await redis_client.close()

@app.get("/health")
async def health():
    # Also check Redis
    redis_ok = False
    try:
        if redis_client:
            await redis_client.ping()
            redis_ok = True
    except Exception as e:
        pass
    return {"status": "healthy", "service": "orchestrator", "redis": "connected" if redis_ok else "disconnected"}

# ==================== 任务路由 ====================

def determine_agent(task_type: str, description: str) -> str:
    """根据任务类型和描述确定负责的 Agent"""
    # 关键词映射
    description_lower = description.lower()
    keywords = {
        "architect": ["架构", "设计", "api", "系统", "architecture", "design", "方案"],
        "backend": ["后端", "接口", "数据库", "backend", "api", "database", "服务"],
        "frontend": ["前端", "页面", "ui", "frontend", "page", "component", "组件"],
        "tester": ["测试", "qa", "test", "验证", "bug", "质量"],
    }

    # 检查任务类型
    type_mapping = {
        "architecture": "architect",
        "api_design": "architect",
        "backend": "backend",
        "database": "backend",
        "frontend": "frontend",
        "ui": "frontend",
        "testing": "tester",
        "qa": "tester",
    }

    if task_type and task_type in type_mapping:
        return type_mapping[task_type]

    # 关键词匹配
    for agent, words in keywords.items():
        for word in words:
            if word in description_lower:
                return agent

    # 默认：架构师先分析
    return "architect"

async def publish_activity(activity: dict):
    """发布活动到 Redis"""
    await redis_client.lpush("activities:recent", json.dumps(activity))
    await redis_client.ltrim("activities:recent", 0, 999)
    await redis_client.publish("dashboard:updates", json.dumps(activity))

@app.post("/api/internal/tasks")
async def create_task(task: TaskBase, background_tasks: BackgroundTasks):
    """创建任务"""
    task_id = str(uuid.uuid4())
    now = datetime.utcnow()

    # 确定负责 Agent
    assigned_agent = determine_agent(task.type, task.description)

    task_data = {
        "id": task_id,
        "title": task.title,
        "description": task.description,
        "type": task.type,
        "priority": task.priority,
        "context": task.context,
        "status": TaskStatus.PENDING.value,
        "assigned_agent": assigned_agent,
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
    }

    # 存储到 Redis
    try:
        await redis_client.hset(f"task:{task_id}", mapping={
            k: json.dumps(v) if isinstance(v, (dict, list)) else str(v)
            for k, v in task_data.items()
        })
        print(f"✅ Task {task_id} stored in Redis")
    except Exception as e:
        print(f"❌ Failed to store task in Redis: {e}")

    # 更新统计
    await redis_client.incr("stats:total_tasks")
    await redis_client.incr("stats:active_tasks")

    # 发布活动
    await publish_activity({
        "type": "task_created",
        "task_id": task_id,
        "title": task.title,
        "assigned_agent": assigned_agent,
        "timestamp": now.isoformat(),
    })

    # 后台执行任务
    background_tasks.add_task(execute_task, task_id, task_data)

    return {"task_id": task_id, "status": "created", "assigned_agent": assigned_agent}

async def execute_task(task_id: str, task_data: dict):
    """执行任务（调用 Agent）"""
    agent = task_data["assigned_agent"]
    endpoint = AGENT_ENDPOINTS.get(agent)

    if not endpoint:
        await update_task_status(task_id, TaskStatus.FAILED, "Unknown agent")
        return

    try:
        await update_task_status(task_id, TaskStatus.IN_PROGRESS)

        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{endpoint}/api/task",
                json={
                    "task_id": task_id,
                    "title": task_data["title"],
                    "description": task_data["description"],
                    "context": task_data.get("context", {}),
                }
            )

            if response.status_code == 200:
                result = response.json()
                await update_task_status(task_id, TaskStatus.COMPLETED, result=result)
            else:
                await update_task_status(
                    task_id, TaskStatus.FAILED,
                    f"Agent returned {response.status_code}"
                )

    except Exception as e:
        await update_task_status(task_id, TaskStatus.FAILED, str(e))

async def update_task_status(
    task_id: str,
    status: TaskStatus,
    error: str = None,
    result: dict = None
):
    """更新任务状态"""
    now = datetime.utcnow()

    updates = {
        "status": status.value,
        "updated_at": now.isoformat(),
    }

    if error:
        updates["error"] = error
    if result:
        updates["result"] = json.dumps(result)

    await redis_client.hset(f"task:{task_id}", mapping=updates)

    if status == TaskStatus.COMPLETED:
        await redis_client.decr("stats:active_tasks")
        await redis_client.incr("stats:completed_tasks")
    elif status == TaskStatus.FAILED:
        await redis_client.decr("stats:active_tasks")
        await redis_client.incr("stats:failed_tasks")

    await publish_activity({
        "type": "task_updated",
        "task_id": task_id,
        "status": status.value,
        "timestamp": now.isoformat(),
    })

@app.get("/api/internal/tasks/{task_id}")
async def get_task(task_id: str):
    """获取任务详情"""
    data = await redis_client.hgetall(f"task:{task_id}")

    if not data:
        raise HTTPException(status_code=404, detail="Task not found")

    result = {}
    for k, v in data.items():
        # Convert bytes to string if needed
        if isinstance(k, bytes):
            k = k.decode('utf-8')
        if isinstance(v, bytes):
            v = v.decode('utf-8')

        # Try to parse JSON for complex types
        if v and isinstance(v, str) and v[0] in '{[':
            try:
                result[k] = json.loads(v)
            except json.JSONDecodeError:
                result[k] = v
        else:
            result[k] = v

    return result

# ==================== 需求处理 ====================

@app.post("/api/internal/requirements")
async def process_requirement(requirement: Requirement, background_tasks: BackgroundTasks):
    """处理需求：创建 GitHub Issue + 分配给架构师分析

    需求 ID 使用 GitHub Issue 编号
    """
    now = datetime.utcnow()

    # 先创建 GitHub Issue，获取 Issue 编号作为需求 ID
    gh_service = await get_github_service()
    issue_number = None
    issue_url = None
    branch_name = None

    if gh_service:
        # 创建 Issue
        issue_body = f"""## 需求描述
{requirement.description}

## 优先级
{requirement.priority}

---
*此 Issue 由 AI Company 系统自动创建*
"""
        priority_labels = {
            "high": ["priority: high"],
            "medium": ["priority: medium"],
            "low": ["priority: low"]
        }

        result = await gh_service.create_issue(
            title=f"[需求] {requirement.title}",
            body=issue_body,
            labels=priority_labels.get(requirement.priority, ["requirement"])
        )

        if result["success"]:
            issue_number = result["issue_number"]
            issue_id = result["issue_id"]
            issue_url = result["html_url"]

            # 添加到 Project
            if gh_service.config.project_id:
                project_result = await gh_service.add_issue_to_project(
                    gh_service.config.project_id,
                    issue_id
                )
                if project_result["success"]:
                    logger.info(f"Added requirement to GitHub Project")

            # 创建开发分支
            branch_name = GitHubService.generate_branch_name(
                "feature/req", issue_number, requirement.title
            )
            branch_result = await gh_service.create_branch(branch_name)
            if branch_result["success"]:
                logger.info(f"Created branch: {branch_name}")

    # 使用 Issue 编号作为需求 ID，如果创建失败则使用时间戳
    req_id = str(issue_number) if issue_number else datetime.utcnow().strftime("%Y%m%d%H%M%S")

    req_data = {
        "id": req_id,
        "title": requirement.title,
        "description": requirement.description,
        "priority": requirement.priority,
        "status": RequirementStatus.SUBMITTED.value,
        "created_at": now.isoformat(),
        "github_issue_number": issue_number,
        "github_url": issue_url,
        "branch": branch_name,
    }

    # 存储到 Redis
    await redis_client.hset(f"requirement:{req_id}", mapping={
        k: json.dumps(v) if isinstance(v, (dict, list)) else str(v)
        for k, v in req_data.items()
    })
    logger.info(f"[process_requirement] Stored requirement {req_id} in Redis (Issue #{issue_number})")

    await publish_activity({
        "type": "requirement_submitted",
        "requirement_id": req_id,
        "title": requirement.title,
        "timestamp": now.isoformat(),
    })

    # 后台执行分析
    background_tasks.add_task(analyze_requirement, req_id, requirement)

    return {"requirement_id": req_id, "issue_number": issue_number, "status": "submitted"}


async def analyze_requirement(req_id: str, requirement: Requirement):
    """分析需求，分解为任务"""
    print(f"[analyze_requirement] Starting analysis for requirement: {req_id}")
    logger.info(f"[analyze_requirement] Starting analysis for requirement: {req_id}")
    architect_url = AGENT_ENDPOINTS["architect"]

    try:
        # 更新状态为分析中
        await redis_client.hset(f"requirement:{req_id}", mapping={
            "status": RequirementStatus.ANALYZING.value
        })

        # 更新 GitHub Issue 状态（添加评论）
        gh_service = await get_github_service()
        req_data = await redis_client.hgetall(f"requirement:{req_id}")
        issue_number = None
        if req_data:
            issue_number_raw = req_data.get(b"github_issue_number" if isinstance(list(req_data.keys())[0], bytes) else "github_issue_number")
            if issue_number_raw:
                issue_number = int(issue_number_raw.decode('utf-8') if isinstance(issue_number_raw, bytes) else issue_number_raw)

        if gh_service and issue_number:
            await gh_service.add_issue_comment(
                issue_number,
                "🔄 **架构师正在分析需求...**\n\n检查项目结构并初始化..."
            )

        async with httpx.AsyncClient(timeout=300.0) as client:  # 增加超时时间
            response = await client.post(
                f"{architect_url}/api/task",
                json={
                    "task_id": f"req_{req_id}",
                    "title": f"分析需求: {requirement.title}",
                    "description": f"""
请分析以下需求并分解为具体任务：

需求标题: {requirement.title}
需求描述: {requirement.description}
优先级: {requirement.priority}

请按照架构师需求处理强制流进行分析：

## 1. MODELING (逻辑预演)
请明确建模三要素：
- **实体 (Entities)**：核心对象及其属性
- **状态 (States)**：业务流程中的状态变迁
- **边界 (Boundaries)**：后端与前端的责任划分

## 2. SCHEMA (数据驱动)
如果涉及数据变更，请定义数据模型。

## 3. CONTRACT (契约锁定)
如果涉及 API，请定义接口契约。

## 4. ISSUE (原子拆解)
请将需求拆解为具体任务，每个任务粒度 < 4 小时。
必须明确标注任务类型：[Backend]、[Frontend]、[Tester]

## 5. 风险评估
请指出潜在风险和替代方案。
""",
                    "context": {
                        "requirement_id": req_id,
                        "check_empty_project": True
                    }
                }
            )

            if response.status_code == 200:
                result = response.json()
                analysis = result.get("result", {})

                # 处理初始化结果
                init_result = analysis.get("initialization", {})
                if init_result.get("is_empty") and init_result.get("initialized"):
                    logger.info(f"Project initialized for requirement {req_id}")
                    if gh_service and issue_number:
                        await gh_service.add_issue_comment(
                            issue_number,
                            "📁 **项目结构已初始化**\n\n已创建 docs 目录结构和文档模板。"
                        )

                # 处理 Git 提交结果
                git_result = analysis.get("git_commit", {})
                if git_result.get("committed"):
                    logger.info(f"Documents committed to GitHub for requirement {req_id}")

                # 保存分析结果
                await redis_client.hset(
                    f"requirement:{req_id}",
                    mapping={
                        "status": RequirementStatus.ANALYZED.value,
                        "analysis": json.dumps(analysis),
                        "context_files": json.dumps(analysis.get("context_files", [])),
                    }
                )

                # 添加分析摘要评论
                if gh_service and issue_number:
                    issue_comment = analysis.get("issue_comment", "")
                    if issue_comment:
                        await gh_service.add_issue_comment(issue_number, issue_comment)
                    else:
                        analysis_text = analysis.get("analysis", "") if isinstance(analysis, dict) else str(analysis)
                        await gh_service.add_issue_comment(
                            issue_number,
                            f"✅ **需求分析完成**\n\n{analysis_text[:2000]}"
                        )

                await publish_activity({
                    "type": "requirement_analyzed",
                    "requirement_id": req_id,
                    "title": requirement.title,
                    "timestamp": datetime.utcnow().isoformat(),
                })

                # 使用架构师返回的任务列表创建子任务
                tasks_from_analysis = analysis.get("tasks", [])
                await create_subtasks_from_analysis(req_id, requirement, analysis, gh_service, tasks_from_analysis)

            else:
                await redis_client.hset(
                    f"requirement:{req_id}",
                    mapping={
                        "status": RequirementStatus.FAILED.value,
                        "error": f"Architect returned {response.status_code}"
                    }
                )

    except Exception as e:
        logger.error(f"分析需求失败: {e}")
        await redis_client.hset(
            f"requirement:{req_id}",
            mapping={
                "status": RequirementStatus.FAILED.value,
                "error": str(e)
            }
        )


async def create_subtasks_from_analysis(
    req_id: str,
    requirement: Requirement,
    analysis: dict,
    gh_service: Optional[GitHubService] = None,
    tasks_from_analysis: List[Dict] = None
):
    """根据架构师分析结果创建子任务，并同步到 GitHub

    工作流：
    1. Backend 任务：无依赖，立即开始
    2. Frontend 任务：依赖 Backend 完成（需要 API_READY 信号）
    3. Tester 任务：依赖 Backend + Frontend 完成 + Architect 审查通过

    Args:
        req_id: 需求 ID
        requirement: 需求对象
        analysis: 架构师分析结果
        gh_service: GitHub 服务实例
        tasks_from_analysis: 架构师返回的结构化任务列表（推荐）
    """
    analysis_text = analysis.get("analysis", "") if isinstance(analysis, dict) else str(analysis)
    context_files = analysis.get("context_files", []) if isinstance(analysis, dict) else []

    # 获取父需求的 GitHub 信息
    req_data = await redis_client.hgetall(f"requirement:{req_id}")
    parent_issue_number = None
    parent_branch = None

    if req_data:
        for k, v in req_data.items():
            key = k.decode('utf-8') if isinstance(k, bytes) else k
            value = v.decode('utf-8') if isinstance(v, bytes) else v
            if key == "github_issue_number":
                parent_issue_number = int(value)
            elif key == "branch":
                parent_branch = value
            elif key == "context_files":
                # 获取已保存的 context_files
                try:
                    context_files = json.loads(value) if value else []
                except:
                    pass

    created_tasks = []
    backend_task_ids = []
    frontend_task_ids = []
    tester_task_ids = []

    # 优先使用架构师返回的结构化任务列表
    if tasks_from_analysis and len(tasks_from_analysis) > 0:
        logger.info(f"Using structured tasks from architect: {len(tasks_from_analysis)} tasks")

        for task_info in tasks_from_analysis:
            task_title = task_info.get("title", "")
            task_type = task_info.get("type", "backend")

            # 根据任务标题中的标记确定类型
            if "[backend]" in task_title.lower() or "[后端]" in task_title:
                task_type = "backend"
            elif "[frontend]" in task_title.lower() or "[前端]" in task_title:
                task_type = "frontend"
            elif "[tester]" in task_title.lower() or "[测试]" in task_title:
                task_type = "tester"

            task_id = str(uuid.uuid4())
            now = datetime.utcnow()

            # 根据任务类型设置依赖和信号
            if task_type == "backend":
                # Backend 无依赖，立即开始
                dependencies = []
                signals_required = []
                signals_to_emit = ["Sync: API_READY"]
            elif task_type == "frontend":
                # Frontend 依赖 Backend 完成
                dependencies = backend_task_ids.copy()
                signals_required = ["Sync: API_READY"]
                signals_to_emit = ["Sync: FRONTEND_READY"]
            else:  # tester
                # Tester 依赖 Backend + Frontend 完成 + Architect 审查
                dependencies = backend_task_ids.copy() + frontend_task_ids.copy()
                signals_required = ["Sync: API_READY", "Sync: FRONTEND_READY", "Verdict: PASS"]
                signals_to_emit = ["Verdict: PASS"]

            task_data = {
                "id": task_id,
                "title": task_title if task_title else f"[{requirement.title}] {task_type.capitalize()} 任务",
                "description": f"需求: {requirement.description}\n\n架构师分析:\n{analysis_text}",
                "type": task_type,
                "priority": requirement.priority,
                "status": TaskStatus.PENDING.value,
                "assigned_agent": task_type,
                "parent_requirement": req_id,
                "dependencies": json.dumps(dependencies),
                "signals_required": json.dumps(signals_required),
                "signals_received": json.dumps([]),
                "signals_to_emit": json.dumps(signals_to_emit),
                "created_at": now.isoformat(),
                "updated_at": now.isoformat(),
            }

            # 存储到 Redis - dependencies 和 signals 已经是 JSON 字符串，不需要再次编码
            redis_mapping = {}
            for k, v in task_data.items():
                if k in ["dependencies", "signals_required", "signals_received", "signals_to_emit"]:
                    # 这些字段已经是 JSON 字符串
                    redis_mapping[k] = v
                elif isinstance(v, (dict, list)):
                    redis_mapping[k] = json.dumps(v)
                else:
                    redis_mapping[k] = str(v)
            await redis_client.hset(f"task:{task_id}", mapping=redis_mapping)

            # 记录各类型任务 ID
            if task_type == "backend":
                backend_task_ids.append(task_id)
            elif task_type == "frontend":
                frontend_task_ids.append(task_id)
            else:
                tester_task_ids.append(task_id)

            # 更新统计
            await redis_client.incr("stats:total_tasks")
            await redis_client.incr("stats:active_tasks")

            # 创建 GitHub Issue for task
            if gh_service and parent_issue_number:
                # 构建依赖信息
                dependencies_section = ""
                if dependencies:
                    dependencies_section = f"""
## 依赖关系
需要等待以下任务完成:
{chr(10).join([f"- Task: {d[:8]}..." for d in dependencies[:3]])}
"""
                if signals_required:
                    dependencies_section += f"""
## 触发信号
需要等待信号: {', '.join([f'`{s}`' for s in signals_required])}
"""

                # 构建文档引用
                context_files_section = ""
                if context_files:
                    context_files_section = f"""
## 📁 Context_Files
详细设计请查阅以下文档:
{chr(10).join([f"- [{f}]({f})" for f in context_files])}
"""

                task_issue_result = await gh_service.create_issue(
                    title=f"[{task_type.upper()}] {task_title}",
                    body=f"""## 任务描述
{task_title}

## 任务类型
`{task_type.upper()}`

## 父需求
#{parent_issue_number}
{dependencies_section}
{context_files_section}
---
*此 Issue 由 Architect-Agent 创建，请查看 Context_Files 获取详细设计*
""",
                    labels=[task_type, "task"]
                )

                if task_issue_result["success"]:
                    task_data["github_issue_number"] = task_issue_result["issue_number"]
                    task_data["github_url"] = task_issue_result["html_url"]

                    await redis_client.hset(f"task:{task_id}", mapping={
                        "github_issue_number": str(task_issue_result["issue_number"]),
                        "github_issue_id": task_issue_result["issue_id"],
                        "github_url": task_issue_result["html_url"]
                    })

                    # 创建任务分支
                    if parent_branch:
                        task_branch = f"{parent_branch}/{task_type}"
                        branch_result = await gh_service.create_branch(task_branch)
                        if branch_result["success"]:
                            await redis_client.hset(f"task:{task_id}", mapping={
                                "branch": task_branch
                            })

            # 发布活动
            await publish_activity({
                "type": "task_created",
                "task_id": task_id,
                "title": task_data["title"],
                "assigned_agent": task_type,
                "parent_requirement": req_id,
                "timestamp": now.isoformat(),
            })

            created_tasks.append(task_id)

    else:
        # 回退到关键词匹配方式
        logger.info("No structured tasks from architect, using keyword matching")

        # 解析任务类型
        task_patterns = {
            "backend": ["后端任务", "backend", "api", "数据库", "服务端"],
            "frontend": ["前端任务", "frontend", "页面", "ui", "组件"],
            "tester": ["测试任务", "test", "qa", "测试"],
        }

        for agent_type, keywords in task_patterns.items():
            # 检查分析结果中是否包含该类型的任务
            for keyword in keywords:
                if keyword.lower() in analysis_text.lower():
                    # 创建任务
                    task_id = str(uuid.uuid4())
                    now = datetime.utcnow()

                    task_data = {
                        "id": task_id,
                        "title": f"[{requirement.title}] {agent_type.capitalize()} 任务",
                        "description": f"需求: {requirement.description}\n\n架构师分析:\n{analysis_text}",
                        "type": agent_type,
                        "priority": requirement.priority,
                        "status": TaskStatus.PENDING.value,
                        "assigned_agent": agent_type,
                        "parent_requirement": req_id,
                        "created_at": now.isoformat(),
                        "updated_at": now.isoformat(),
                    }

                    # 存储到 Redis
                    await redis_client.hset(f"task:{task_id}", mapping={
                        k: json.dumps(v) if isinstance(v, (dict, list)) else str(v)
                        for k, v in task_data.items()
                    })

                    # 更新统计
                    await redis_client.incr("stats:total_tasks")
                    await redis_client.incr("stats:active_tasks")

                    # 创建 GitHub Issue for task
                    if gh_service and parent_issue_number:
                        # 构建文档引用
                        context_files_section = ""
                        if context_files:
                            context_files_section = f"""
## 📁 Context_Files
详细设计请查阅以下文档:
{chr(10).join([f"- [{f}]({f})" for f in context_files])}
"""

                        task_issue_result = await gh_service.create_issue(
                            title=f"[{agent_type.upper()}] {requirement.title}",
                            body=f"""## 任务描述
{agent_type.capitalize()} 开发任务

## 任务类型
`{agent_type.upper()}`

## 父需求
#{parent_issue_number}
{context_files_section}
---
*此 Issue 由 Architect-Agent 创建，请查看 Context_Files 获取详细设计*
""",
                            labels=[agent_type, "task"]
                        )

                        if task_issue_result["success"]:
                            task_data["github_issue_number"] = task_issue_result["issue_number"]
                            task_data["github_url"] = task_issue_result["html_url"]

                            await redis_client.hset(f"task:{task_id}", mapping={
                                "github_issue_number": str(task_issue_result["issue_number"]),
                                "github_issue_id": task_issue_result["issue_id"],
                                "github_url": task_issue_result["html_url"]
                            })

                            # 创建任务分支
                            if parent_branch:
                                task_branch = f"{parent_branch}/{agent_type}"
                                branch_result = await gh_service.create_branch(task_branch)
                                if branch_result["success"]:
                                    await redis_client.hset(f"task:{task_id}", mapping={
                                        "branch": task_branch
                                    })

                    # 发布活动
                    await publish_activity({
                        "type": "task_created",
                        "task_id": task_id,
                        "title": task_data["title"],
                        "assigned_agent": agent_type,
                        "parent_requirement": req_id,
                        "timestamp": now.isoformat(),
                    })

                    created_tasks.append(task_id)
                    break  # 每个 agent 类型只创建一个任务

    # 如果没有创建任何任务，创建默认任务
    if not created_tasks:
        task_id = str(uuid.uuid4())
        now = datetime.utcnow()

        task_data = {
            "id": task_id,
            "title": f"[{requirement.title}] 实现任务",
            "description": requirement.description,
            "type": "backend",
            "priority": requirement.priority,
            "status": TaskStatus.PENDING.value,
            "assigned_agent": "backend",
            "parent_requirement": req_id,
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
        }

        await redis_client.hset(f"task:{task_id}", mapping={
            k: json.dumps(v) if isinstance(v, (dict, list)) else str(v)
            for k, v in task_data.items()
        })

        await redis_client.incr("stats:total_tasks")
        await redis_client.incr("stats:active_tasks")

        await publish_activity({
            "type": "task_created",
            "task_id": task_id,
            "title": task_data["title"],
            "assigned_agent": "backend",
            "parent_requirement": req_id,
            "timestamp": now.isoformat(),
        })

        created_tasks.append(task_id)

    # 保存子任务列表到需求
    await redis_client.hset(
        f"requirement:{req_id}",
        mapping={
            "subtasks": json.dumps(created_tasks),
            "status": RequirementStatus.DEVELOPING.value
        }
    )

    logger.info(f"Created {len(created_tasks)} subtasks for requirement {req_id}")

    # 关闭父需求 Issue（分析完成，任务已拆解）
    if gh_service and parent_issue_number:
        close_comment = f"""✅ **需求分析完成**

## 📋 分析摘要
- 已创建 {len(created_tasks)} 个子任务
- 任务已分配给对应 Agent

## 🔗 子任务 Issue
请查看相关子任务 Issue 进行开发。

---
*此需求已关闭，具体实现请参考子任务 Issue*
"""
        await gh_service.close_issue(parent_issue_number, close_comment)
        logger.info(f"Closed parent requirement issue #{parent_issue_number}")

# ==================== Agent 管理 ====================

@app.get("/api/internal/agents")
async def list_agents():
    """列出所有 Agent"""
    agents = []

    for name, endpoint in AGENT_ENDPOINTS.items():
        status = await redis_client.hgetall(f"agent:{name}:status")
        agents.append({
            "name": name,
            "endpoint": endpoint,
            "status": status.get("status", "unknown") if status else "unknown",
            "last_heartbeat": status.get("last_heartbeat") if status else None,
        })

    return {"agents": agents}

@app.post("/api/internal/agents/{agent_name}/heartbeat")
async def agent_heartbeat(agent_name: str, status: dict):
    """Agent 心跳"""
    if agent_name not in AGENT_ENDPOINTS:
        raise HTTPException(status_code=400, detail="Unknown agent")

    now = datetime.utcnow()

    await redis_client.hset(f"agent:{agent_name}:status", mapping={
        "status": status.get("status", "idle"),
        "current_task": status.get("current_task", ""),
        "task_title": status.get("task_title", ""),
        "last_heartbeat": now.isoformat(),
    })

    # 如果状态变化，发布到 dashboard
    agent_status = status.get("status", "idle")
    task_title = status.get("task_title", "")
    current_task = status.get("current_task", "")

    if agent_status != "idle" and current_task:
        # Agent 正在工作，发布活动
        await publish_activity({
            "type": "agent_working",
            "agent": agent_name,
            "task_id": current_task,
            "task_title": task_title,
            "status": agent_status,
            "timestamp": now.isoformat(),
        })

    return {"received": True}


@app.post("/api/internal/work-reports")
async def create_work_report(report: dict):
    """创建工作简报"""
    now = datetime.utcnow()

    report_data = {
        "agent": report.get("agent"),
        "task_id": report.get("task_id"),
        "task_title": report.get("task_title", ""),
        "summary": report.get("summary", ""),
        "timestamp": report.get("timestamp", now.isoformat()),
    }

    # 存储到 Redis
    await redis_client.lpush("work_reports:recent", json.dumps(report_data))
    await redis_client.ltrim("work_reports:recent", 0, 99)  # 保留最近100条

    # 发布到 dashboard
    await publish_activity({
        "type": "work_report",
        **report_data
    })

    logger.info(f"Work report from {report_data['agent']}: {report_data['task_title']}")

    return {"received": True}


@app.get("/api/internal/work-reports")
async def list_work_reports(limit: int = 20):
    """获取工作简报列表"""
    reports = await redis_client.lrange("work_reports:recent", 0, limit - 1)

    result = []
    for report in reports:
        try:
            data = json.loads(report)
            result.append(data)
        except:
            pass

    return {"reports": result, "total": len(result)}

# ==================== 任务工作流 ====================

@app.get("/api/internal/tasks")
async def list_tasks(
    status: Optional[str] = None,
    assigned_agent: Optional[str] = None,
    limit: int = 50
):
    """列出任务"""
    keys = []
    async for key in redis_client.scan_iter(match="task:*"):
        keys.append(key)

    tasks = []
    for key in keys[:limit]:
        data = await redis_client.hgetall(key)
        if data:
            task = {}
            for k, v in data.items():
                key_str = k.decode('utf-8') if isinstance(k, bytes) else k
                val_str = v.decode('utf-8') if isinstance(v, bytes) else v
                # 尝试解析 JSON
                if val_str and val_str[0] in '{[':
                    try:
                        task[key_str] = json.loads(val_str)
                    except json.JSONDecodeError:
                        task[key_str] = val_str
                else:
                    task[key_str] = val_str

            # Filter
            if status and task.get("status") != status:
                continue
            if assigned_agent and task.get("assigned_agent") != assigned_agent:
                continue

            tasks.append(task)

    # 按创建时间倒序排列
    tasks.sort(key=lambda x: x.get('created_at', ''), reverse=True)

    return {"tasks": tasks, "total": len(tasks)}


@app.post("/api/internal/tasks/{task_id}/claim")
async def claim_task(task_id: str, agent_name: str):
    """Agent 领取任务"""
    task_data = await redis_client.hgetall(f"task:{task_id}")

    if not task_data:
        raise HTTPException(status_code=404, detail="Task not found")

    # 检查任务状态
    status = task_data.get(b"status" if isinstance(list(task_data.keys())[0], bytes) else "status")
    if isinstance(status, bytes):
        status = status.decode('utf-8')

    if status not in [TaskStatus.PENDING.value, TaskStatus.ASSIGNED.value]:
        raise HTTPException(status_code=400, detail=f"Task is not claimable (status: {status})")

    # 更新任务状态
    now = datetime.utcnow()
    await redis_client.hset(f"task:{task_id}", mapping={
        "status": TaskStatus.IN_PROGRESS.value,
        "assigned_agent": agent_name,
        "claimed_at": now.isoformat(),
        "updated_at": now.isoformat()
    })

    # 更新 GitHub Issue
    gh_service = await get_github_service()
    if gh_service:
        issue_number_raw = task_data.get(b"github_issue_number" if isinstance(list(task_data.keys())[0], bytes) else "github_issue_number")
        if issue_number_raw:
            issue_number = int(issue_number_raw.decode('utf-8') if isinstance(issue_number_raw, bytes) else issue_number_raw)
            await gh_service.add_issue_comment(
                issue_number,
                f"🚀 **{agent_name}** 已领取此任务，开始开发..."
            )
            await gh_service.update_issue(
                issue_number,
                labels=[agent_name, "in-progress"]
            )

    await publish_activity({
        "type": "task_claimed",
        "task_id": task_id,
        "agent": agent_name,
        "timestamp": now.isoformat()
    })

    return {"status": "claimed", "task_id": task_id}


@app.post("/api/internal/tasks/{task_id}/submit")
async def submit_task(task_id: str, pr_url: Optional[str] = None, summary: Optional[str] = None):
    """提交任务完成（创建 PR 后调用）"""
    task_data = await redis_client.hgetall(f"task:{task_id}")

    if not task_data:
        raise HTTPException(status_code=404, detail="Task not found")

    now = datetime.utcnow()
    updates = {
        "status": TaskStatus.SUBMITTED.value,
        "updated_at": now.isoformat(),
        "submitted_at": now.isoformat()
    }

    if pr_url:
        updates["pr_url"] = pr_url

    if summary:
        updates["summary"] = summary

    await redis_client.hset(f"task:{task_id}", mapping=updates)

    # 更新 GitHub Issue
    gh_service = await get_github_service()
    if gh_service:
        issue_number_raw = task_data.get(b"github_issue_number" if isinstance(list(task_data.keys())[0], bytes) else "github_issue_number")
        if issue_number_raw:
            issue_number = int(issue_number_raw.decode('utf-8') if isinstance(issue_number_raw, bytes) else issue_number_raw)

            comment = "✅ **任务开发完成**，等待测试验证..."
            if pr_url:
                comment += f"\n\n**Pull Request:** {pr_url}"
            if summary:
                comment += f"\n\n{summary}"

            await gh_service.add_issue_comment(issue_number, comment)

    await publish_activity({
        "type": "task_submitted",
        "task_id": task_id,
        "timestamp": now.isoformat()
    })

    return {"status": "submitted", "task_id": task_id}


@app.post("/api/internal/tasks/{task_id}/test")
async def start_testing_task(task_id: str):
    """开始测试任务"""
    task_data = await redis_client.hgetall(f"task:{task_id}")

    if not task_data:
        raise HTTPException(status_code=404, detail="Task not found")

    now = datetime.utcnow()
    await redis_client.hset(f"task:{task_id}", mapping={
        "status": TaskStatus.TESTING.value,
        "updated_at": now.isoformat()
    })

    # 调用测试 Agent
    tester_url = AGENT_ENDPOINTS["tester"]

    # 获取任务信息
    title_raw = task_data.get(b"title" if isinstance(list(task_data.keys())[0], bytes) else "title")
    title = title_raw.decode('utf-8') if isinstance(title_raw, bytes) else title_raw

    desc_raw = task_data.get(b"description" if isinstance(list(task_data.keys())[0], bytes) else "description")
    description = desc_raw.decode('utf-8') if isinstance(desc_raw, bytes) else desc_raw

    async with httpx.AsyncClient(timeout=120.0) as client:
        await client.post(
            f"{tester_url}/api/task",
            json={
                "task_id": task_id,
                "title": f"测试任务: {title}",
                "description": description,
                "context": {"task_id": task_id}
            }
        )

    await publish_activity({
        "type": "task_testing",
        "task_id": task_id,
        "timestamp": now.isoformat()
    })

    return {"status": "testing", "task_id": task_id}


@app.post("/api/internal/tasks/{task_id}/complete")
async def complete_task(task_id: str, test_passed: bool = True, test_report: Optional[str] = None):
    """完成任务（测试通过后）"""
    task_data = await redis_client.hgetall(f"task:{task_id}")

    if not task_data:
        raise HTTPException(status_code=404, detail="Task not found")

    now = datetime.utcnow()

    if test_passed:
        await redis_client.hset(f"task:{task_id}", mapping={
            "status": TaskStatus.TESTED.value,
            "updated_at": now.isoformat(),
            "tested_at": now.isoformat(),
            "test_report": test_report or ""
        })

        # 更新统计
        await redis_client.decr("stats:active_tasks")
        await redis_client.incr("stats:completed_tasks")

        # 关闭 GitHub Issue
        gh_service = await get_github_service()
        if gh_service:
            issue_number_raw = task_data.get(b"github_issue_number" if isinstance(list(task_data.keys())[0], bytes) else "github_issue_number")
            if issue_number_raw:
                issue_number = int(issue_number_raw.decode('utf-8') if isinstance(issue_number_raw, bytes) else issue_number_raw)

                # 关闭任务 Issue
                close_comment = f"""✅ **任务完成**

测试报告:
{test_report or '测试通过'}

---
*此 Issue 由 AI Company 系统自动关闭*"""

                await gh_service.close_issue(
                    issue_number,
                    comment=close_comment
                )

        await publish_activity({
            "type": "task_tested",
            "task_id": task_id,
            "timestamp": now.isoformat()
        })
    else:
        await redis_client.hset(f"task:{task_id}", mapping={
            "status": TaskStatus.IN_PROGRESS.value,  # 返回开发
            "updated_at": now.isoformat(),
            "test_report": test_report or ""
        })

        await publish_activity({
            "type": "task_test_failed",
            "task_id": task_id,
            "timestamp": now.isoformat()
        })

    return {"status": "tested" if test_passed else "reopened", "task_id": task_id}


# ==================== Signal 工作流 ====================

@app.post("/api/internal/signals")
async def emit_signal(signal: dict):
    """发送信号，触发依赖任务

    信号格式:
    {
        "signal": "Sync: API_READY",
        "task_id": "xxx",
        "requirement_id": "xxx",
        "agent": "backend"
    }
    """
    signal_name = signal.get("signal")
    from_task_id = signal.get("task_id")
    req_id = signal.get("requirement_id")
    from_agent = signal.get("agent")

    if not signal_name:
        raise HTTPException(status_code=400, detail="Signal name required")

    now = datetime.utcnow()

    # 存储信号到 Redis（按需求维度）
    if req_id:
        signal_key = f"signals:{req_id}"
        await redis_client.sadd(signal_key, signal_name)
        logger.info(f"Signal '{signal_name}' emitted for requirement {req_id}")

    # 更新发送任务的 signals_received
    if from_task_id:
        task_data = await redis_client.hgetall(f"task:{from_task_id}")
        if task_data:
            signals_received_raw = task_data.get(b"signals_received" if isinstance(list(task_data.keys())[0], bytes) else "signals_received")
            if signals_received_raw:
                signals_received = json.loads(signals_received_raw.decode('utf-8') if isinstance(signals_received_raw, bytes) else signals_received_raw)
            else:
                signals_received = []
            if signal_name not in signals_received:
                signals_received.append(signal_name)
                await redis_client.hset(f"task:{from_task_id}", mapping={
                    "signals_received": json.dumps(signals_received)
                })

    # 查找依赖此信号的任务并更新其 signals_received
    # 遍历同需求下的所有任务
    if req_id:
        req_data = await redis_client.hgetall(f"requirement:{req_id}")
        if req_data:
            subtasks_raw = req_data.get(b"subtasks" if isinstance(list(req_data.keys())[0], bytes) else "subtasks")
            if subtasks_raw:
                subtasks = json.loads(subtasks_raw.decode('utf-8') if isinstance(subtasks_raw, bytes) else subtasks_raw)
                for task_id in subtasks:
                    task_data = await redis_client.hgetall(f"task:{task_id}")
                    if task_data:
                        signals_required_raw = task_data.get(b"signals_required" if isinstance(list(task_data.keys())[0], bytes) else "signals_required")
                        if signals_required_raw:
                            signals_required = json.loads(signals_required_raw.decode('utf-8') if isinstance(signals_required_raw, bytes) else signals_required_raw)
                            if signal_name in signals_required:
                                # 更新 signals_received
                                signals_received_raw = task_data.get(b"signals_received" if isinstance(list(task_data.keys())[0], bytes) else "signals_received")
                                if signals_received_raw:
                                    signals_received = json.loads(signals_received_raw.decode('utf-8') if isinstance(signals_received_raw, bytes) else signals_received_raw)
                                else:
                                    signals_received = []
                                if signal_name not in signals_received:
                                    signals_received.append(signal_name)
                                    await redis_client.hset(f"task:{task_id}", mapping={
                                        "signals_received": json.dumps(signals_received)
                                    })
                                    logger.info(f"Task {task_id} received signal '{signal_name}'")

                                # 检查是否所有信号都已收到
                                if set(signals_required).issubset(set(signals_received)):
                                    # 更新任务状态为可领取
                                    await redis_client.hset(f"task:{task_id}", mapping={
                                        "ready": "true"
                                    })
                                    logger.info(f"Task {task_id} is now ready to be claimed")

    await publish_activity({
        "type": "signal_emitted",
        "signal": signal_name,
        "task_id": from_task_id,
        "requirement_id": req_id,
        "agent": from_agent,
        "timestamp": now.isoformat()
    })

    return {"status": "emitted", "signal": signal_name}


@app.get("/api/internal/tasks/{task_id}/ready")
async def check_task_ready(task_id: str):
    """检查任务是否可以开始（所有信号是否已收到）"""
    task_data = await redis_client.hgetall(f"task:{task_id}")

    if not task_data:
        raise HTTPException(status_code=404, detail="Task not found")

    signals_required_raw = task_data.get(b"signals_required" if isinstance(list(task_data.keys())[0], bytes) else "signals_required")
    signals_received_raw = task_data.get(b"signals_received" if isinstance(list(task_data.keys())[0], bytes) else "signals_received")

    signals_required = json.loads(signals_required_raw.decode('utf-8') if isinstance(signals_required_raw, bytes) else signals_required_raw) if signals_required_raw else []
    signals_received = json.loads(signals_received_raw.decode('utf-8') if isinstance(signals_received_raw, bytes) else signals_received_raw) if signals_received_raw else []

    # 检查依赖任务状态
    dependencies_raw = task_data.get(b"dependencies" if isinstance(list(task_data.keys())[0], bytes) else "dependencies")
    dependencies = json.loads(dependencies_raw.decode('utf-8') if isinstance(dependencies_raw, bytes) else dependencies_raw) if dependencies_raw else []

    dependencies_met = True
    pending_dependencies = []
    for dep_id in dependencies:
        dep_data = await redis_client.hgetall(f"task:{dep_id}")
        if dep_data:
            dep_status = dep_data.get(b"status" if isinstance(list(dep_data.keys())[0], bytes) else "status")
            if isinstance(dep_status, bytes):
                dep_status = dep_status.decode('utf-8')
            if dep_status not in [TaskStatus.COMPLETED.value, TaskStatus.TESTED.value]:
                dependencies_met = False
                pending_dependencies.append(dep_id)

    ready = dependencies_met and set(signals_required).issubset(set(signals_received))
    missing_signals = list(set(signals_required) - set(signals_received))

    return {
        "ready": ready,
        "signals_required": signals_required,
        "signals_received": signals_received,
        "missing_signals": missing_signals,
        "dependencies_met": dependencies_met,
        "pending_dependencies": pending_dependencies
    }


@app.post("/api/internal/tasks/{task_id}/complete-direct")
async def complete_task_direct(task_id: str, summary: Optional[str] = None):
    """直接完成任务（不需要测试）"""
    task_data = await redis_client.hgetall(f"task:{task_id}")

    if not task_data:
        raise HTTPException(status_code=404, detail="Task not found")

    now = datetime.utcnow()

    # 更新任务状态
    await redis_client.hset(f"task:{task_id}", mapping={
        "status": TaskStatus.COMPLETED.value,
        "updated_at": now.isoformat(),
        "completed_at": now.isoformat(),
        "summary": summary or ""
    })

    # 更新统计
    await redis_client.decr("stats:active_tasks")
    await redis_client.incr("stats:completed_tasks")

    # 关闭 GitHub Issue
    gh_service = await get_github_service()
    if gh_service:
        issue_number_raw = task_data.get(b"github_issue_number" if isinstance(list(task_data.keys())[0], bytes) else "github_issue_number")
        if issue_number_raw:
            issue_number = int(issue_number_raw.decode('utf-8') if isinstance(issue_number_raw, bytes) else issue_number_raw)

            close_comment = f"""✅ **任务完成**

{summary or '任务已完成'}

---
*此 Issue 由 AI Company 系统自动关闭*"""

            await gh_service.close_issue(
                issue_number,
                comment=close_comment
            )

    await publish_activity({
        "type": "task_completed",
        "task_id": task_id,
        "timestamp": now.isoformat()
    })

    return {"status": "completed", "task_id": task_id}


@app.post("/api/internal/requirements/{req_id}/merge")
async def merge_requirement(req_id: str):
    """合并需求的所有 PR 到主分支"""
    req_data = await redis_client.hgetall(f"requirement:{req_id}")

    if not req_data:
        raise HTTPException(status_code=404, detail="Requirement not found")

    # 获取所有子任务
    subtasks_raw = req_data.get(b"subtasks" if isinstance(list(req_data.keys())[0], bytes) else "subtasks")
    if not subtasks_raw:
        raise HTTPException(status_code=400, detail="No subtasks found")

    subtasks = json.loads(subtasks_raw.decode('utf-8') if isinstance(subtasks_raw, bytes) else subtasks_raw)

    gh_service = await get_github_service()
    merged_prs = []

    # 合并所有任务的 PR，并关闭任务 Issue
    for task_id in subtasks:
        task_data = await redis_client.hgetall(f"task:{task_id}")
        if not task_data:
            continue

        # 关闭任务 Issue（如果还没关闭）
        if gh_service:
            task_issue_number_raw = task_data.get(b"github_issue_number" if isinstance(list(task_data.keys())[0], bytes) else "github_issue_number")
            if task_issue_number_raw:
                task_issue_number = int(task_issue_number_raw.decode('utf-8') if isinstance(task_issue_number_raw, bytes) else task_issue_number_raw)
                # 检查任务状态，如果不是已完成的则关闭
                task_status = task_data.get(b"status" if isinstance(list(task_data.keys())[0], bytes) else "status")
                if task_status:
                    task_status = task_status.decode('utf-8') if isinstance(task_status, bytes) else task_status
                    if task_status != TaskStatus.COMPLETED.value:
                        await gh_service.close_issue(
                            task_issue_number,
                            f"✅ **任务已完成**\n\n需求已完成合并，自动关闭任务 Issue。"
                        )

        pr_number_raw = task_data.get(b"pr_number" if isinstance(list(task_data.keys())[0], bytes) else "pr_number")
        if pr_number_raw:
            pr_number = int(pr_number_raw.decode('utf-8') if isinstance(pr_number_raw, bytes) else pr_number_raw)

            if gh_service:
                result = await gh_service.merge_pull_request(
                    pr_number,
                    commit_title=f"Merge task #{task_id}",
                    merge_method="squash"
                )

                if result["success"]:
                    merged_prs.append(pr_number)

                    # 更新任务状态
                    await redis_client.hset(f"task:{task_id}", mapping={
                        "status": TaskStatus.COMPLETED.value,
                        "merged": "true"
                    })

    # 更新需求状态
    now = datetime.utcnow()
    await redis_client.hset(f"requirement:{req_id}", mapping={
        "status": RequirementStatus.COMPLETED.value,
        "completed_at": now.isoformat(),
        "merged_prs": json.dumps(merged_prs)
    })

    # 关闭 GitHub Issue
    if gh_service:
        issue_number_raw = req_data.get(b"github_issue_number" if isinstance(list(req_data.keys())[0], bytes) else "github_issue_number")
        if issue_number_raw:
            issue_number = int(issue_number_raw.decode('utf-8') if isinstance(issue_number_raw, bytes) else issue_number_raw)

            await gh_service.close_issue(
                issue_number,
                f"✅ **需求已完成**\n\n合并的 PRs: {', '.join(['#' + str(p) for p in merged_prs])}"
            )

    await publish_activity({
        "type": "requirement_completed",
        "requirement_id": req_id,
        "merged_prs": merged_prs,
        "timestamp": now.isoformat()
    })

    return {
        "status": "completed",
        "requirement_id": req_id,
        "merged_prs": merged_prs
    }


@app.get("/api/internal/requirements/{req_id}")
async def get_requirement(req_id: str):
    """获取需求详情"""
    data = await redis_client.hgetall(f"requirement:{req_id}")

    if not data:
        raise HTTPException(status_code=404, detail="Requirement not found")

    result = {}
    for k, v in data.items():
        key_str = k.decode('utf-8') if isinstance(k, bytes) else k
        val_str = v.decode('utf-8') if isinstance(v, bytes) else v
        if val_str and val_str[0] in '{[':
            try:
                result[key_str] = json.loads(val_str)
            except json.JSONDecodeError:
                result[key_str] = val_str
        else:
            result[key_str] = val_str

    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=config.orchestrator.host, port=config.orchestrator.port)