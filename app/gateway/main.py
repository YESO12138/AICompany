"""
API Gateway - 统一入口
负责请求路由、认证、限流
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from pathlib import Path
import httpx
import os
import asyncio
import redis.asyncio as redis
import json
import copy
import logging

from app.config.loader import get_config, reload_config
from app.config.persistence import (
    load_runtime_config,
    save_runtime_config,
    update_runtime_section,
    get_runtime_section
)

logger = logging.getLogger(__name__)

# 加载配置
config = get_config()

app = FastAPI(
    title="AI Company Gateway",
    description="Multi-Agent Orchestration Gateway",
    version="0.1.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis 连接
redis_client: Optional[redis.Redis] = None


async def _load_persisted_config():
    """从 runtime.json 加载持久化配置到 Redis"""
    runtime_config = load_runtime_config()
    if not runtime_config:
        logger.info("没有找到运行时配置文件，跳过加载")
        return

    logger.info("正在从 runtime.json 加载持久化配置...")

    # 加载 Git 配置
    if "git" in runtime_config:
        git_config = runtime_config["git"]
        for key, value in git_config.items():
            if value:  # 只保存非空值
                await redis_client.hset("config:git", key, str(value))
        logger.info(f"已加载 Git 配置: {list(git_config.keys())}")

    # 加载 Provider 配置
    if "providers" in runtime_config:
        for provider_name, provider_config in runtime_config["providers"].items():
            if provider_config:
                await redis_client.hset(
                    f"config:provider:{provider_name}",
                    mapping={k: str(v) for k, v in provider_config.items() if v}
                )
        logger.info(f"已加载 Provider 配置: {list(runtime_config['providers'].keys())}")

    # 加载 Agent 配置
    if "agents" in runtime_config:
        for agent_name, agent_config in runtime_config["agents"].items():
            if agent_config:
                await redis_client.hset(
                    f"config:agent:{agent_name}",
                    mapping={k: json.dumps(v) if isinstance(v, dict) else str(v) for k, v in agent_config.items() if v is not None}
                )
        logger.info(f"已加载 Agent 配置: {list(runtime_config['agents'].keys())}")

    # 加载 Agent 端点配置
    if "agent_endpoints" in runtime_config:
        endpoints = runtime_config["agent_endpoints"]
        if endpoints:
            await redis_client.hset("config:agent_endpoints", mapping={k: str(v) for k, v in endpoints.items()})
        logger.info(f"已加载 Agent 端点配置: {list(endpoints.keys())}")

    # 加载默认配置
    if "defaults" in runtime_config:
        defaults = runtime_config["defaults"]
        if defaults:
            await redis_client.hset("config:defaults", mapping={k: str(v) for k, v in defaults.items() if v is not None})
        logger.info("已加载默认配置")

    logger.info("运行时配置加载完成")

@app.on_event("startup")
async def startup():
    global redis_client
    redis_client = redis.from_url(config.database.redis_url)

    # 从 runtime.json 加载持久化配置到 Redis
    await _load_persisted_config()

@app.on_event("shutdown")
async def shutdown():
    if redis_client:
        await redis_client.close()

# Agent 端点映射
DEFAULT_AGENT_ENDPOINTS = {
    "architect": "http://localhost:8001",
    "backend": "http://localhost:8002",
    "frontend": "http://localhost:8003",
    "tester": "http://localhost:8004",
}

async def get_agent_endpoints():
    """获取 Agent 端点（支持运行时配置）"""
    if not redis_client:
        return DEFAULT_AGENT_ENDPOINTS.copy()

    endpoints = {}
    for name, default_endpoint in DEFAULT_AGENT_ENDPOINTS.items():
        custom_endpoint = await redis_client.hget("config:agent_endpoints", name)
        if custom_endpoint:
            endpoints[name] = custom_endpoint.decode('utf-8') if isinstance(custom_endpoint, bytes) else custom_endpoint
        else:
            endpoints[name] = default_endpoint
    return endpoints

# 使用 localhost 连接，避免 0.0.0.0 作为客户端地址的问题
ORCHESTRATOR_URL = f"http://localhost:{config.orchestrator.port}"

@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "healthy", "service": "gateway"}

@app.get("/api/v1/agents")
async def list_agents():
    """列出所有 Agent 状态"""
    agent_endpoints = await get_agent_endpoints()
    async with httpx.AsyncClient() as client:
        statuses = {}
        for name, endpoint in agent_endpoints.items():
            try:
                resp = await client.get(f"{endpoint}/health", timeout=2.0)

                # 从 Redis 获取详细的 agent 状态
                agent_status_data = await redis_client.hgetall(f"agent:{name}:status")

                task_title = ""
                current_task = ""
                work_status = "idle"

                if agent_status_data:
                    for k, v in agent_status_data.items():
                        key = k.decode('utf-8') if isinstance(k, bytes) else k
                        value = v.decode('utf-8') if isinstance(v, bytes) else v
                        if key == "task_title":
                            task_title = value
                        elif key == "current_task":
                            current_task = value
                        elif key == "status":
                            work_status = value

                statuses[name] = {
                    "status": "online" if resp.status_code == 200 else "error",
                    "endpoint": endpoint,
                    "work_status": work_status,
                    "current_task": current_task,
                    "task_title": task_title
                }
            except Exception as e:
                statuses[name] = {
                    "status": "offline",
                    "error": str(e),
                    "endpoint": endpoint,
                    "work_status": "offline",
                    "current_task": "",
                    "task_title": ""
                }
        return {"agents": statuses}

@app.post("/api/v1/tasks")
async def create_task(request: Request):
    """创建任务，路由到编排器"""
    body = await request.json()

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{ORCHESTRATOR_URL}/api/internal/tasks",
            json=body,
            timeout=30.0
        )
        return resp.json()

@app.get("/api/v1/tasks")
async def list_tasks(
    status: Optional[str] = None,
    assigned_agent: Optional[str] = None,
    limit: int = 50
):
    """列出任务"""
    params = {"limit": limit}
    if status:
        params["status"] = status
    if assigned_agent:
        params["assigned_agent"] = assigned_agent

    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{ORCHESTRATOR_URL}/api/internal/tasks",
            params=params,
            timeout=10.0
        )
        return resp.json()

@app.get("/api/v1/tasks/{task_id}")
async def get_task(task_id: str):
    """获取任务状态"""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{ORCHESTRATOR_URL}/api/internal/tasks/{task_id}",
            timeout=10.0
        )
        return resp.json()

@app.get("/api/v1/work-reports")
async def list_work_reports(limit: int = 20):
    """获取工作简报列表"""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{ORCHESTRATOR_URL}/api/internal/work-reports",
            params={"limit": limit},
            timeout=10.0
        )
        return resp.json()

@app.post("/api/v1/requirements")
async def submit_requirement(request: Request):
    """提交需求（用户入口）"""
    body = await request.json()

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{ORCHESTRATOR_URL}/api/internal/requirements",
                json=body,
                timeout=60.0
            )

            if resp.status_code != 200:
                logger.error(f"Orchestrator returned {resp.status_code}: {resp.text}")
                raise HTTPException(status_code=resp.status_code, detail=f"Orchestrator error: {resp.text}")

            return resp.json()
    except httpx.RequestError as e:
        logger.error(f"Failed to connect to orchestrator: {e}")
        raise HTTPException(status_code=503, detail=f"Cannot connect to orchestrator at {ORCHESTRATOR_URL}")
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON response from orchestrator: {e}")
        raise HTTPException(status_code=500, detail="Invalid response from orchestrator")


@app.get("/api/v1/requirements")
async def list_requirements(limit: int = 50, offset: int = 0):
    """列出需求列表"""
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis not available")

    # 从 Redis 获取所有需求键
    keys = []
    async for key in redis_client.scan_iter(match="requirement:*"):
        keys.append(key)

    requirements = []
    for key in keys[offset:offset + limit]:
        data = await redis_client.hgetall(key)
        if data:
            req = {}
            for k, v in data.items():
                key_str = k.decode('utf-8') if isinstance(k, bytes) else k
                val_str = v.decode('utf-8') if isinstance(v, bytes) else v
                # 尝试解析 JSON
                if val_str and val_str[0] in '{[':
                    try:
                        req[key_str] = json.loads(val_str)
                    except json.JSONDecodeError:
                        req[key_str] = val_str
                else:
                    req[key_str] = val_str
            requirements.append(req)

    # 按创建时间倒序排列
    requirements.sort(key=lambda x: x.get('created_at', ''), reverse=True)

    return {"requirements": requirements, "total": len(keys)}


@app.get("/api/v1/work-reports")
async def list_work_reports(limit: int = 50):
    """列出工作报告"""
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis not available")

    # 从 Redis 获取工作报告
    reports_raw = await redis_client.lrange("work_reports:recent", 0, limit - 1)

    reports = []
    for report in reports_raw:
        try:
            reports.append(json.loads(report))
        except json.JSONDecodeError:
            pass

    return {"reports": reports}


@app.get("/api/v1/dashboard/stats")
async def dashboard_stats():
    """仪表盘统计数据"""
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis not available")

    # 从 Redis 获取统计数据
    stats = {
        "total_tasks": await redis_client.get("stats:total_tasks") or 0,
        "active_tasks": await redis_client.get("stats:active_tasks") or 0,
        "completed_tasks": await redis_client.get("stats:completed_tasks") or 0,
        "failed_tasks": await redis_client.get("stats:failed_tasks") or 0,
    }

    # 获取 Agent 状态
    agent_endpoints = await get_agent_endpoints()
    agent_status = {}
    for name in agent_endpoints.keys():
        status = await redis_client.hgetall(f"agent:{name}:status")
        agent_status[name] = status or {"status": "unknown"}

    return {
        "stats": {k: int(v) if isinstance(v, bytes) else v for k, v in stats.items()},
        "agents": agent_status
    }

@app.get("/api/v1/dashboard/activities")
async def recent_activities(limit: int = 50):
    """最近活动"""
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis not available")

    activities = await redis_client.lrange("activities:recent", 0, limit - 1)
    return {
        "activities": [json.loads(a) for a in activities]
    }

@app.get("/api/v1/logs/{agent}")
async def get_agent_logs(agent: str, limit: int = 100):
    """获取 Agent 运行日志"""
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis not available")

    if agent == "all":
        logs = await redis_client.lrange("logs:all", 0, limit - 1)
    else:
        logs = await redis_client.lrange(f"logs:{agent}", 0, limit - 1)

    return {
        "agent": agent,
        "logs": [json.loads(log) for log in logs]
    }

@app.get("/api/v1/logs")
async def get_all_logs(limit: int = 200):
    """获取所有 Agent 运行日志"""
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis not available")

    logs = await redis_client.lrange("logs:all", 0, limit - 1)
    return {
        "logs": [json.loads(log) for log in logs]
    }

@app.get("/api/v1/config/providers")
async def list_providers():
    """列出所有 LLM 供应商配置"""
    providers = []
    provider_names = ["openrouter", "anthropic", "openai", "deepseek", "zhipu", "dashscope", "ollama", "custom"]

    for name in provider_names:
        provider = getattr(config.providers, name, None)
        if provider:
            # 检查是否已配置（有 API key）
            api_key = provider.api_key or ""
            has_key = bool(api_key and api_key != "your_" + name + "_api_key_here")

            providers.append({
                "name": name,
                "api_key": api_key[:8] + "..." if len(api_key) > 8 else api_key,  # 脱敏显示
                "api_base": provider.api_base,
                "has_key": has_key,
                "extra_headers": provider.extra_headers
            })

    return {"providers": providers}


# ==================== 配置管理 API ====================

class AgentConfigUpdate(BaseModel):
    model: Optional[str] = None
    provider: Optional[str] = None
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    temperature: Optional[float] = None
    reasoning_effort: Optional[str] = None
    max_tokens: Optional[int] = None

class ProviderConfigUpdate(BaseModel):
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    extra_headers: Optional[Dict[str, str]] = None

class DefaultsConfigUpdate(BaseModel):
    workspace: Optional[str] = None
    model: Optional[str] = None
    provider: Optional[str] = None
    max_tokens: Optional[int] = None
    context_window_tokens: Optional[int] = None
    temperature: Optional[float] = None
    max_tool_iterations: Optional[int] = None
    reasoning_effort: Optional[str] = None


@app.get("/api/v1/config/agents")
async def get_agent_configs():
    """获取所有 Agent 配置"""
    agent_names = ["defaults", "architect", "backend", "frontend", "tester"]
    agents = {}

    for name in agent_names:
        if name == "defaults":
            cfg = config.agents.defaults
            agents[name] = {
                "workspace": cfg.workspace,
                "model": cfg.model,
                "provider": cfg.provider,
                "api_key": None,
                "api_base": None,
                "max_tokens": cfg.max_tokens,
                "context_window_tokens": cfg.context_window_tokens,
                "temperature": cfg.temperature,
                "max_tool_iterations": cfg.max_tool_iterations,
                "reasoning_effort": cfg.reasoning_effort
            }
        else:
            cfg = getattr(config.agents, name, None)
            merged = config.get_agent_config(name) if cfg else {}

            # 从 Redis 获取运行时配置
            runtime_cfg = {}
            if redis_client:
                data = await redis_client.hgetall(f"config:agent:{name}")
                if data:
                    for k, v in data.items():
                        key = k.decode('utf-8') if isinstance(k, bytes) else k
                        value = v.decode('utf-8') if isinstance(v, bytes) else v
                        if value and value[0] in '{[':
                            try:
                                runtime_cfg[key] = json.loads(value)
                            except json.JSONDecodeError:
                                runtime_cfg[key] = value
                        else:
                            runtime_cfg[key] = value

            agents[name] = {
                "model": runtime_cfg.get("model") or merged.get("model"),
                "provider": runtime_cfg.get("provider") or merged.get("provider"),
                "api_key": runtime_cfg.get("api_key"),
                "api_base": runtime_cfg.get("api_base"),
                "temperature": runtime_cfg.get("temperature") or merged.get("temperature"),
                "max_tokens": runtime_cfg.get("max_tokens") or merged.get("max_tokens"),
                "reasoning_effort": runtime_cfg.get("reasoning_effort") or merged.get("reasoning_effort"),
                "context_window_tokens": merged.get("context_window_tokens"),
            }

    return {"agents": agents}


@app.put("/api/v1/config/agents/{agent_name}")
async def update_agent_config(agent_name: str, update: AgentConfigUpdate):
    """更新 Agent 配置"""
    if agent_name not in ["architect", "backend", "frontend", "tester"]:
        raise HTTPException(status_code=400, detail="Invalid agent name")

    # 存储到 Redis（运行时覆盖）
    updates = {k: v for k, v in update.model_dump().items() if v is not None}
    if updates:
        await redis_client.hset(f"config:agent:{agent_name}", mapping={
            k: json.dumps(v) if isinstance(v, dict) else str(v)
            for k, v in updates.items()
        })

        # 持久化到 runtime.json（不保存 api_key）
        runtime_config = load_runtime_config()
        if "agents" not in runtime_config:
            runtime_config["agents"] = {}
        if agent_name not in runtime_config["agents"]:
            runtime_config["agents"][agent_name] = {}
        # 保存配置，但排除 api_key
        safe_updates = {k: v for k, v in updates.items() if k != "api_key"}
        runtime_config["agents"][agent_name].update(safe_updates)
        save_runtime_config(runtime_config)

    return {"status": "updated", "agent": agent_name, "changes": {k: "***" if k == "api_key" else v for k, v in updates.items()}}


@app.put("/api/v1/config/defaults")
async def update_defaults_config(update: DefaultsConfigUpdate):
    """更新默认配置"""
    updates = {k: v for k, v in update.model_dump().items() if v is not None}
    if updates:
        await redis_client.hset("config:defaults", mapping={
            k: json.dumps(v) if isinstance(v, dict) else str(v)
            for k, v in updates.items()
        })

        # 持久化到 runtime.json
        runtime_config = load_runtime_config()
        if "defaults" not in runtime_config:
            runtime_config["defaults"] = {}
        runtime_config["defaults"].update(updates)
        save_runtime_config(runtime_config)

    return {"status": "updated", "changes": updates}


# ==================== Agent 端点配置 API ====================

class AgentEndpointUpdate(BaseModel):
    architect: Optional[str] = None
    backend: Optional[str] = None
    frontend: Optional[str] = None
    tester: Optional[str] = None


@app.get("/api/v1/config/agent-endpoints")
async def get_agent_endpoint_configs():
    """获取所有 Agent 端点配置"""
    endpoints = await get_agent_endpoints()
    return {"endpoints": endpoints}


@app.put("/api/v1/config/agent-endpoints")
async def update_agent_endpoint_configs(update: AgentEndpointUpdate):
    """更新 Agent 端点配置"""
    updates = {k: v for k, v in update.model_dump().items() if v is not None}
    if updates:
        await redis_client.hset("config:agent_endpoints", mapping={
            k: str(v) for k, v in updates.items()
        })

        # 持久化到 runtime.json
        runtime_config = load_runtime_config()
        if "agent_endpoints" not in runtime_config:
            runtime_config["agent_endpoints"] = {}
        runtime_config["agent_endpoints"].update(updates)
        save_runtime_config(runtime_config)

    return {"status": "updated", "changes": updates}


@app.get("/api/v1/config/providers/full")
async def get_provider_configs():
    """获取所有供应商配置（脱敏）- 合并静态配置和运行时配置"""
    provider_names = ["openrouter", "anthropic", "openai", "deepseek", "zhipu", "dashscope", "ollama", "custom"]
    providers = {}

    for name in provider_names:
        provider = getattr(config.providers, name, None)

        # 从静态配置获取默认值
        static_api_key = provider.api_key if provider else ""
        static_api_base = provider.api_base if provider else None

        # 从 Redis 获取运行时配置
        runtime_api_key = None
        runtime_api_base = None

        if redis_client:
            data = await redis_client.hgetall(f"config:provider:{name}")
            if data:
                for k, v in data.items():
                    key = k.decode('utf-8') if isinstance(k, bytes) else k
                    value = v.decode('utf-8') if isinstance(v, bytes) else v
                    if key == "api_key":
                        runtime_api_key = value
                    elif key == "api_base":
                        runtime_api_base = value

        # 合并配置：运行时优先
        final_api_key = runtime_api_key or static_api_key
        final_api_base = runtime_api_base or static_api_base

        providers[name] = {
            "api_key_masked": final_api_key[:8] + "****" if len(final_api_key) > 8 else "****",
            "api_key_set": bool(final_api_key and not final_api_key.startswith("your_")),
            "api_base": final_api_base or "",
            "extra_headers": provider.extra_headers if provider else None
        }

    return {"providers": providers}


@app.put("/api/v1/config/providers/{provider_name}")
async def update_provider_config(provider_name: str, update: ProviderConfigUpdate):
    """更新供应商配置"""
    if provider_name not in ["openrouter", "anthropic", "openai", "deepseek", "zhipu", "dashscope", "ollama", "custom"]:
        raise HTTPException(status_code=400, detail="Invalid provider name")

    updates = {k: v for k, v in update.model_dump().items() if v is not None}
    if updates:
        await redis_client.hset(f"config:provider:{provider_name}", mapping={
            k: json.dumps(v) if isinstance(v, dict) else str(v)
            for k, v in updates.items()
        })

        # 持久化到 runtime.json
        runtime_config = load_runtime_config()
        if "providers" not in runtime_config:
            runtime_config["providers"] = {}
        if provider_name not in runtime_config["providers"]:
            runtime_config["providers"][provider_name] = {}
        runtime_config["providers"][provider_name].update({
            k: v for k, v in updates.items() if k != "api_key" or v  # 保存 api_key
        })
        save_runtime_config(runtime_config)

    return {"status": "updated", "provider": provider_name, "changes": {k: "***" if k == "api_key" else v for k, v in updates.items()}}


class ProviderTestRequest(BaseModel):
    """供应商测试请求"""
    model: Optional[str] = None


@app.post("/api/v1/config/providers/{provider_name}/test")
async def test_provider_config(provider_name: str, request: Optional[ProviderTestRequest] = None):
    """测试供应商配置是否有效

    Args:
        provider_name: 供应商名称
        request: 可选的请求体，包含要测试的模型名称
    """
    # 获取模型参数
    model = request.model if request else None
    if provider_name not in ["openrouter", "anthropic", "openai", "deepseek", "zhipu", "dashscope", "ollama", "custom"]:
        raise HTTPException(status_code=400, detail="Invalid provider name")

    # 获取配置
    provider = getattr(config.providers, provider_name, None)

    # 从 Redis 获取运行时配置
    runtime_config = {}
    if redis_client:
        data = await redis_client.hgetall(f"config:provider:{provider_name}")
        if data:
            for k, v in data.items():
                key = k.decode('utf-8') if isinstance(k, bytes) else k
                value = v.decode('utf-8') if isinstance(v, bytes) else v
                runtime_config[key] = value

    # 合并配置
    api_key = runtime_config.get("api_key") or (provider.api_key if provider else None)
    api_base = runtime_config.get("api_base") or (provider.api_base if provider else None)

    if not api_key:
        return {"success": False, "error": "未配置 API Key"}

    # 设置默认 API 端点
    if not api_base:
        if provider_name == "openrouter":
            api_base = "https://openrouter.ai/api/v1"
        elif provider_name == "anthropic":
            api_base = "https://api.anthropic.com/v1"
        elif provider_name == "openai":
            api_base = "https://api.openai.com/v1"
        elif provider_name == "deepseek":
            api_base = "https://api.deepseek.com/v1"
        elif provider_name == "zhipu":
            api_base = "https://open.bigmodel.cn/api/paas/v4"
        elif provider_name == "dashscope":
            api_base = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        else:
            return {"success": False, "error": "未配置 API Base URL"}

    # 测试调用
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    if provider_name == "openrouter":
        headers.setdefault("HTTP-Referer", "https://ai-company.local")
        headers.setdefault("X-Title", "AI Company Test")

    # 使用用户配置的模型或默认测试模型
    if model:
        test_model = model
    else:
        # 根据 provider 选择默认测试模型
        default_models = {
            "openrouter": "openai/gpt-3.5-turbo",
            "anthropic": "claude-3-haiku-20240307",
            "openai": "gpt-3.5-turbo",
            "deepseek": "deepseek-chat",
            "zhipu": "glm-4-flash",
            "dashscope": "qwen-turbo",
            "ollama": "llama2",
            "custom": "gpt-3.5-turbo",
        }
        test_model = default_models.get(provider_name, "gpt-3.5-turbo")

    test_payload = {
        "model": test_model,
        "messages": [{"role": "user", "content": "Say 'OK'"}],
        "max_tokens": 5,
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{api_base}/chat/completions",
                headers=headers,
                json=test_payload
            )

            if response.status_code == 200:
                return {"success": True, "message": "连接成功，配置有效"}
            else:
                # 解析错误信息
                error_msg = "未知错误"
                try:
                    error_data = response.json()
                    # 处理不同格式的错误响应
                    if isinstance(error_data, dict):
                        if "error" in error_data:
                            err = error_data["error"]
                            if isinstance(err, dict):
                                error_msg = err.get("message", str(err))
                            else:
                                error_msg = str(err)
                        elif "message" in error_data:
                            error_msg = error_data["message"]
                        else:
                            error_msg = str(error_data)
                    else:
                        error_msg = str(error_data)
                except Exception:
                    error_msg = response.text[:200] if response.text else f"HTTP {response.status_code}"
                return {"success": False, "error": f"API 错误 ({response.status_code}): {error_msg}"}

    except httpx.TimeoutException:
        return {"success": False, "error": "连接超时，请检查网络或 API Base URL"}
    except Exception as e:
        return {"success": False, "error": f"连接失败: {str(e)}"}


@app.get("/api/v1/config/models")
async def list_available_models():
    """列出可用的模型"""
    models = {
        "openrouter": [
            {"id": "anthropic/claude-opus-4-5", "name": "Claude Opus 4.5", "provider": "openrouter"},
            {"id": "anthropic/claude-sonnet-4-5", "name": "Claude Sonnet 4.5", "provider": "openrouter"},
            {"id": "anthropic/claude-sonnet-4-6", "name": "Claude Sonnet 4.6", "provider": "openrouter"},
            {"id": "openai/gpt-4o", "name": "GPT-4o", "provider": "openrouter"},
            {"id": "google/gemini-pro-1.5", "name": "Gemini Pro 1.5", "provider": "openrouter"},
        ],
        "anthropic": [
            {"id": "claude-opus-4-5-20250219", "name": "Claude Opus 4.5", "provider": "anthropic"},
            {"id": "claude-sonnet-4-5-20250219", "name": "Claude Sonnet 4.5", "provider": "anthropic"},
        ],
        "openai": [
            {"id": "gpt-4o", "name": "GPT-4o", "provider": "openai"},
            {"id": "gpt-4-turbo", "name": "GPT-4 Turbo", "provider": "openai"},
            {"id": "gpt-3.5-turbo", "name": "GPT-3.5 Turbo", "provider": "openai"},
        ],
        "deepseek": [
            {"id": "deepseek-chat", "name": "DeepSeek Chat", "provider": "deepseek"},
            {"id": "deepseek-reasoner", "name": "DeepSeek Reasoner", "provider": "deepseek"},
        ],
        "zhipu": [
            {"id": "glm-4-plus", "name": "GLM-4 Plus", "provider": "zhipu"},
            {"id": "glm-4-flash", "name": "GLM-4 Flash", "provider": "zhipu"},
        ],
        "dashscope": [
            {"id": "qwen-max", "name": "Qwen Max", "provider": "dashscope"},
            {"id": "qwen-plus", "name": "Qwen Plus", "provider": "dashscope"},
        ],
        "ollama": [
            {"id": "llama3", "name": "Llama 3", "provider": "ollama"},
            {"id": "qwen2", "name": "Qwen 2", "provider": "ollama"},
        ]
    }

    return {"models": models}


# ==================== Git/GitHub 配置 API ====================

class GitConfigUpdate(BaseModel):
    token: Optional[str] = None
    project_id: Optional[str] = None
    repository: Optional[str] = None


class WebhookConfigUpdate(BaseModel):
    secret: Optional[str] = None
    enabled: Optional[bool] = None


@app.get("/api/v1/config/git")
async def get_git_config():
    """获取 Git/GitHub 配置"""
    github_config = config.github

    # 检查 Redis 中是否有运行时覆盖
    redis_overrides_raw = await redis_client.hgetall("config:git") or {}
    # 转换 bytes 键为字符串
    redis_overrides = {}
    for k, v in redis_overrides_raw.items():
        key = k.decode('utf-8') if isinstance(k, bytes) else k
        value = v.decode('utf-8') if isinstance(v, bytes) else v
        redis_overrides[key] = value

    token = redis_overrides.get("token") or github_config.token
    if token:
        token = token.strip()

    project_id = redis_overrides.get("project_id") or github_config.project_id
    if project_id:
        project_id = project_id.strip()

    repository = redis_overrides.get("repository") or github_config.repository
    if repository:
        repository = repository.strip()

    return {
        "git": {
            "token_masked": token[:8] + "****" if token and len(token) > 8 else "****",
            "token_set": bool(token and not token.startswith("your_") and token != ""),
            "project_id": project_id or "",
            "repository": repository or ""
        }
    }


@app.put("/api/v1/config/git")
async def update_git_config(update: GitConfigUpdate):
    """更新 Git/GitHub 配置"""
    updates = {k: v.strip() if isinstance(v, str) else v for k, v in update.model_dump().items() if v is not None}

    if updates:
        await redis_client.hset("config:git", mapping={
            k: str(v) for k, v in updates.items()
        })

        # 持久化到 runtime.json
        runtime_config = load_runtime_config()
        if "git" not in runtime_config:
            runtime_config["git"] = {}
        runtime_config["git"].update(updates)
        save_runtime_config(runtime_config)

    return {
        "status": "updated",
        "changes": {k: "***" if k == "token" else v for k, v in updates.items()}
    }


@app.get("/api/v1/config/git/repos")
async def list_git_repos():
    """列出用户可访问的 GitHub 仓库"""
    # 从 Redis 获取 token
    redis_token = await redis_client.hget("config:git", "token")
    token = None
    if redis_token:
        if isinstance(redis_token, bytes):
            token = redis_token.decode('utf-8').strip()
        else:
            token = redis_token.strip()

    if not token:
        token = config.github.token.strip() if config.github.token else None

    if not token or token.startswith("your_"):
        return {"repos": [], "error": "GitHub token not configured"}

    try:
        import httpx
        async with httpx.AsyncClient() as client:
            # 获取用户仓库列表
            resp = await client.get(
                "https://api.github.com/user/repos",
                headers={
                    "Authorization": f"token {token.strip()}",
                    "Accept": "application/vnd.github.v3+json"
                },
                params={"per_page": 100, "sort": "updated"},
                timeout=10.0
            )

            if resp.status_code == 200:
                repos = resp.json()
                return {
                    "repos": [
                        {"id": r["id"], "name": r["full_name"], "url": r["html_url"]}
                        for r in repos
                    ]
                }
            elif resp.status_code == 401:
                return {"repos": [], "error": "Invalid GitHub token"}
            else:
                return {"repos": [], "error": f"GitHub API error: {resp.status_code}"}
    except Exception as e:
        return {"repos": [], "error": str(e)}


@app.get("/api/v1/config/git/projects")
async def list_git_projects():
    """列出 GitHub Projects"""
    redis_token = await redis_client.hget("config:git", "token")
    token = None
    if redis_token:
        if isinstance(redis_token, bytes):
            token = redis_token.decode('utf-8').strip()
        else:
            token = redis_token.strip()

    if not token:
        token = config.github.token.strip() if config.github.token else None

    if not token or token.startswith("your_"):
        return {"projects": [], "error": "GitHub token not configured"}

    repository = config.github.repository
    redis_repo = await redis_client.hget("config:git", "repository")
    if redis_repo:
        if isinstance(redis_repo, bytes):
            repository = redis_repo.decode('utf-8').strip()
        else:
            repository = redis_repo.strip()

    if not repository:
        return {"projects": [], "error": "Repository not configured"}

    try:
        import httpx
        async with httpx.AsyncClient() as client:
            # GraphQL 查询获取 Projects
            query = """
            query($owner: String!, $name: String!) {
                repository(owner: $owner, name: $name) {
                    projectsV2(first: 20) {
                        nodes {
                            id
                            title
                            number
                            url
                        }
                    }
                }
            }
            """
            owner, name = repository.split("/") if "/" in repository else ("", "")

            resp = await client.post(
                "https://api.github.com/graphql",
                headers={
                    "Authorization": f"bearer {token.strip()}",
                    "Content-Type": "application/json"
                },
                json={"query": query, "variables": {"owner": owner, "name": name}},
                timeout=10.0
            )

            if resp.status_code == 200:
                data = resp.json()
                projects = data.get("data", {}).get("repository", {}).get("projectsV2", {}).get("nodes", [])
                return {
                    "projects": [
                        {"id": p["id"], "title": p["title"], "number": p["number"], "url": p["url"]}
                        for p in projects
                    ]
                }
            else:
                return {"projects": [], "error": f"GitHub API error: {resp.status_code}"}
    except Exception as e:
        return {"projects": [], "error": str(e)}


@app.post("/api/v1/config/git/test")
async def test_git_connection():
    """测试 GitHub 连接"""
    redis_token = await redis_client.hget("config:git", "token")
    token = None
    if redis_token:
        if isinstance(redis_token, bytes):
            token = redis_token.decode('utf-8').strip()
        else:
            token = redis_token.strip()

    if not token:
        token = config.github.token.strip() if config.github.token else None

    if not token or token.startswith("your_"):
        return {"success": False, "error": "GitHub token not configured"}

    try:
        import httpx
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://api.github.com/user",
                headers={
                    "Authorization": f"token {token.strip()}",
                    "Accept": "application/vnd.github.v3+json"
                },
                timeout=10.0
            )

            if resp.status_code == 200:
                user = resp.json()
                return {
                    "success": True,
                    "user": {
                        "login": user.get("login"),
                        "name": user.get("name"),
                        "avatar_url": user.get("avatar_url")
                    }
                }
            elif resp.status_code == 401:
                return {"success": False, "error": "Invalid token"}
            else:
                return {"success": False, "error": f"GitHub API error: {resp.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


# ==================== Webhook 配置 API ====================

@app.get("/api/v1/config/webhook")
async def get_webhook_config():
    """获取 Webhook 配置"""
    # 从 Redis 获取 webhook 配置
    redis_config = await redis_client.hgetall("config:webhook") or {}

    # 转换 bytes 键为字符串
    config_data = {}
    for k, v in redis_config.items():
        key = k.decode('utf-8') if isinstance(k, bytes) else k
        value = v.decode('utf-8') if isinstance(v, bytes) else v
        config_data[key] = value

    secret = config_data.get("secret", "")
    enabled = config_data.get("enabled", "true").lower() == "true"

    # 生成 webhook URL
    import socket
    try:
        host = socket.gethostbyname(socket.gethostname())
    except:
        host = "localhost"

    webhook_url = f"http://{host}:{config.gateway.port}/api/v1/webhook/github"

    return {
        "webhook": {
            "secret_masked": secret[:4] + "****" if secret and len(secret) > 4 else "****",
            "secret_set": bool(secret),
            "enabled": enabled,
            "webhook_url": webhook_url
        }
    }


@app.put("/api/v1/config/webhook")
async def update_webhook_config(update: WebhookConfigUpdate):
    """更新 Webhook 配置"""
    updates = {k: v for k, v in update.model_dump().items() if v is not None}

    if updates:
        await redis_client.hset("config:webhook", mapping={
            k: str(v) for k, v in updates.items()
        })

        # 持久化到 runtime.json
        runtime_config = load_runtime_config()
        if "webhook" not in runtime_config:
            runtime_config["webhook"] = {}
        runtime_config["webhook"].update({
            k: v for k, v in updates.items() if k != "secret" or v  # 保存 secret
        })
        save_runtime_config(runtime_config)

    return {
        "status": "updated",
        "changes": {k: "***" if k == "secret" else v for k, v in updates.items()}
    }


import hmac
import hashlib

@app.post("/api/v1/webhook/github")
async def github_webhook(request: Request):
    """接收 GitHub Webhook 事件"""
    # 获取签名
    signature = request.headers.get("X-Hub-Signature-256", "")
    event_type = request.headers.get("X-GitHub-Event", "")

    # 获取请求体
    body = await request.body()

    # 验证签名
    redis_config = await redis_client.hgetall("config:webhook") or {}
    secret = redis_config.get(b"secret" if isinstance(list(redis_config.keys())[0] if redis_config else b"", bytes) else "secret", b"").decode('utf-8') if redis_config else ""

    if secret:
        expected_signature = "sha256=" + hmac.new(
            secret.encode('utf-8'),
            body,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(signature, expected_signature):
            logger.warning("Webhook signature verification failed")
            raise HTTPException(status_code=401, detail="Invalid signature")

    # 解析事件
    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    logger.info(f"Received GitHub webhook event: {event_type}")

    # 处理不同类型的事件
    if event_type == "push":
        # 处理 push 事件
        repo = payload.get("repository", {}).get("full_name", "")
        ref = payload.get("ref", "")
        commits = payload.get("commits", [])

        await redis_client.lpush("webhook:events", json.dumps({
            "type": "push",
            "repository": repo,
            "ref": ref,
            "commits": len(commits),
            "timestamp": payload.get("head_commit", {}).get("timestamp", "")
        }))
        await redis_client.ltrim("webhook:events", 0, 99)

        # 发布活动通知
        await redis_client.publish("dashboard:updates", json.dumps({
            "type": "github_push",
            "repository": repo,
            "branch": ref.replace("refs/heads/", ""),
            "commits": len(commits)
        }))

    elif event_type == "issues":
        # 处理 issues 事件
        action = payload.get("action", "")
        issue = payload.get("issue", {})
        repo = payload.get("repository", {}).get("full_name", "")

        await redis_client.lpush("webhook:events", json.dumps({
            "type": "issue",
            "action": action,
            "repository": repo,
            "issue_number": issue.get("number"),
            "issue_title": issue.get("title"),
            "timestamp": issue.get("updated_at", "")
        }))
        await redis_client.ltrim("webhook:events", 0, 99)

    elif event_type == "pull_request":
        # 处理 PR 事件
        action = payload.get("action", "")
        pr = payload.get("pull_request", {})
        repo = payload.get("repository", {}).get("full_name", "")

        await redis_client.lpush("webhook:events", json.dumps({
            "type": "pull_request",
            "action": action,
            "repository": repo,
            "pr_number": pr.get("number"),
            "pr_title": pr.get("title"),
            "timestamp": pr.get("updated_at", "")
        }))
        await redis_client.ltrim("webhook:events", 0, 99)

    elif event_type == "project_cards" or event_type == "projects_v2_item":
        # 处理 Project 事件
        action = payload.get("action", "")

        await redis_client.lpush("webhook:events", json.dumps({
            "type": "project",
            "action": action,
            "timestamp": payload.get("sender", {}).get("login", "")
        }))
        await redis_client.ltrim("webhook:events", 0, 99)

    return {"status": "received", "event": event_type}


@app.get("/api/v1/webhook/events")
async def list_webhook_events(limit: int = 20):
    """列出最近的 Webhook 事件"""
    events_raw = await redis_client.lrange("webhook:events", 0, limit - 1)

    events = []
    for event in events_raw:
        try:
            events.append(json.loads(event))
        except json.JSONDecodeError:
            pass

    return {"events": events}


# ==================== GitHub API Endpoints ====================

from app.services.github_service import GitHubService, GitHubConfig


async def get_github_service() -> GitHubService:
    """获取 GitHub 服务实例"""
    # 从 Redis 获取配置
    redis_token = await redis_client.hget("config:git", "token")
    token = None
    if redis_token:
        token = redis_token.decode('utf-8').strip() if isinstance(redis_token, bytes) else redis_token.strip()

    if not token:
        token = config.github.token.strip() if config.github.token else None

    if not token or token.startswith("your_"):
        raise HTTPException(status_code=400, detail="GitHub token not configured")

    redis_repo = await redis_client.hget("config:git", "repository")
    repository = None
    if redis_repo:
        repository = redis_repo.decode('utf-8').strip() if isinstance(redis_repo, bytes) else redis_repo.strip()

    if not repository:
        repository = config.github.repository

    if not repository:
        raise HTTPException(status_code=400, detail="GitHub repository not configured")

    redis_project = await redis_client.hget("config:git", "project_id")
    project_id = None
    if redis_project:
        project_id = redis_project.decode('utf-8').strip() if isinstance(redis_project, bytes) else redis_project.strip()

    if not project_id:
        project_id = config.github.project_id

    github_config = GitHubConfig(
        token=token,
        repository=repository,
        project_id=project_id
    )

    return GitHubService(github_config)


class CreateIssueRequest(BaseModel):
    title: str
    body: str
    labels: Optional[List[str]] = None
    assignees: Optional[List[str]] = None


class UpdateIssueRequest(BaseModel):
    title: Optional[str] = None
    body: Optional[str] = None
    state: Optional[str] = None
    labels: Optional[List[str]] = None
    assignees: Optional[List[str]] = None


class CreateBranchRequest(BaseModel):
    branch_name: str
    base_branch: Optional[str] = "main"


class CreatePullRequestRequest(BaseModel):
    title: str
    head: str
    base: Optional[str] = "main"
    body: Optional[str] = None
    draft: Optional[bool] = False


class MergePullRequestRequest(BaseModel):
    commit_title: Optional[str] = None
    commit_message: Optional[str] = None
    merge_method: Optional[str] = "squash"


@app.post("/api/v1/github/issues")
async def github_create_issue(request: CreateIssueRequest):
    """创建 GitHub Issue"""
    service = await get_github_service()
    result = await service.create_issue(
        title=request.title,
        body=request.body,
        labels=request.labels,
        assignees=request.assignees
    )
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to create issue"))
    return result


@app.get("/api/v1/github/issues/{issue_number}")
async def github_get_issue(issue_number: int):
    """获取 GitHub Issue"""
    service = await get_github_service()
    result = await service.get_issue(issue_number)
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result.get("error", "Issue not found"))
    return result


@app.patch("/api/v1/github/issues/{issue_number}")
async def github_update_issue(issue_number: int, request: UpdateIssueRequest):
    """更新 GitHub Issue"""
    service = await get_github_service()
    from app.services.github_service import IssueState

    state = None
    if request.state:
        try:
            state = IssueState(request.state)
        except ValueError:
            pass

    result = await service.update_issue(
        issue_number=issue_number,
        title=request.title,
        body=request.body,
        state=state,
        labels=request.labels,
        assignees=request.assignees
    )
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to update issue"))
    return result


@app.post("/api/v1/github/issues/{issue_number}/close")
async def github_close_issue(issue_number: int, comment: Optional[str] = None):
    """关闭 GitHub Issue"""
    service = await get_github_service()
    result = await service.close_issue(issue_number, comment)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to close issue"))
    return result


@app.post("/api/v1/github/branches")
async def github_create_branch(request: CreateBranchRequest):
    """创建 GitHub 分支"""
    service = await get_github_service()
    result = await service.create_branch(
        branch_name=request.branch_name,
        base_branch=request.base_branch
    )
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to create branch"))
    return result


@app.get("/api/v1/github/branches/{branch_name}")
async def github_get_branch(branch_name: str):
    """获取 GitHub 分支信息"""
    service = await get_github_service()
    result = await service.get_branch(branch_name)
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result.get("error", "Branch not found"))
    return result


@app.delete("/api/v1/github/branches/{branch_name}")
async def github_delete_branch(branch_name: str):
    """删除 GitHub 分支"""
    service = await get_github_service()
    result = await service.delete_branch(branch_name)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to delete branch"))
    return result


@app.post("/api/v1/github/pulls")
async def github_create_pull_request(request: CreatePullRequestRequest):
    """创建 GitHub Pull Request"""
    service = await get_github_service()
    result = await service.create_pull_request(
        title=request.title,
        head=request.head,
        base=request.base,
        body=request.body,
        draft=request.draft
    )
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to create PR"))
    return result


@app.get("/api/v1/github/pulls/{pr_number}")
async def github_get_pull_request(pr_number: int):
    """获取 GitHub Pull Request"""
    service = await get_github_service()
    result = await service.get_pull_request(pr_number)
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result.get("error", "PR not found"))
    return result


@app.put("/api/v1/github/pulls/{pr_number}/merge")
async def github_merge_pull_request(pr_number: int, request: MergePullRequestRequest):
    """合并 GitHub Pull Request"""
    service = await get_github_service()
    result = await service.merge_pull_request(
        pr_number=pr_number,
        commit_title=request.commit_title,
        commit_message=request.commit_message,
        merge_method=request.merge_method
    )
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to merge PR"))
    return result


@app.get("/api/v1/github/projects/{project_id}/items")
async def github_get_project_items(project_id: str, limit: int = 100):
    """获取 GitHub Project Items"""
    service = await get_github_service()
    result = await service.get_project_items(project_id, limit)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to get project items"))
    return result


@app.post("/api/v1/github/projects/{project_id}/items")
async def github_add_issue_to_project(project_id: str, issue_id: str):
    """将 Issue 添加到 GitHub Project"""
    service = await get_github_service()
    result = await service.add_issue_to_project(project_id, issue_id)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to add issue to project"))
    return result


@app.get("/api/v1/github/repository")
async def github_get_repository():
    """获取 GitHub 仓库信息"""
    service = await get_github_service()
    result = await service.get_repository_info()
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to get repository info"))
    return result


# WebSocket 端点用于实时更新
@app.websocket("/ws/dashboard")
async def websocket_dashboard(websocket):
    """WebSocket 实时推送"""
    await websocket.accept()

    # 订阅 Redis 频道
    pubsub = redis_client.pubsub()
    await pubsub.subscribe("dashboard:updates")

    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                await websocket.send_text(message["data"])
    except Exception:
        pass
    finally:
        await pubsub.unsubscribe("dashboard:updates")


# 静态文件服务 - Dashboard 前端
DASHBOARD_DIST = Path(__file__).parent.parent.parent / "dashboard" / "dist"

if DASHBOARD_DIST.exists():
    # 挂载静态资源目录
    app.mount("/assets", StaticFiles(directory=DASHBOARD_DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    async def serve_spa(path: str):
        """SPA 路由 - 所有非 API 路由返回 index.html"""
        file_path = DASHBOARD_DIST / path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(DASHBOARD_DIST / "index.html")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=config.gateway.host, port=config.gateway.port)