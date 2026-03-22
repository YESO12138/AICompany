"""
Agent 基类 - 所有 Agent 的基础实现
兼容 nanobot 配置格式
"""
from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import asyncio
import httpx
import os
from pathlib import Path
from abc import ABC, abstractmethod
import json
from datetime import datetime
import redis.asyncio as redis
import logging
import sys

from app.config.loader import get_config, Config, ProviderConfig


class RedisLogHandler(logging.Handler):
    """将日志发送到 Redis 的 Handler"""

    def __init__(self, redis_client: redis.Redis, agent_role: str):
        super().__init__()
        self.redis = redis_client
        self.agent_role = agent_role

    def emit(self, record: logging.LogRecord):
        try:
            log_entry = {
                "agent": self.agent_role,
                "level": record.levelname,
                "message": self.format(record),
                "timestamp": datetime.utcnow().isoformat(),
                "module": record.module,
                "funcName": record.funcName,
                "lineno": record.lineno,
            }
            # 使用 asyncio 创建任务发送日志
            if self.redis:
                asyncio.create_task(self._async_emit(log_entry))
        except Exception:
            pass

    async def _async_emit(self, log_entry: dict):
        try:
            await self.redis.lpush(f"logs:{self.agent_role}", json.dumps(log_entry))
            await self.redis.ltrim(f"logs:{self.agent_role}", 0, 999)  # 保留最近1000条
            # 同时发送到全局日志
            await self.redis.lpush("logs:all", json.dumps(log_entry))
            await self.redis.ltrim("logs:all", 0, 4999)  # 保留最近5000条
        except Exception:
            pass


class TaskRequest(BaseModel):
    """任务请求"""
    task_id: str
    title: str
    description: str
    context: Optional[Dict[str, Any]] = None


class AgentBase(ABC):
    """Agent 基类 - 兼容 nanobot 配置"""

    def __init__(self, role: str):
        self.role = role
        self.config = get_config()
        self.agent_config = self.config.get_agent_config(role)

        # 获取端口配置
        self.port = self._get_port()

        # Redis 连接 (将在 lifespan 中初始化)
        self.redis: redis.Redis = None

        # 设置日志
        self.logger = self._setup_logger()

        # 创建 lifespan context manager
        @asynccontextmanager
        async def lifespan(app: FastAPI):
            # Startup: 连接 Redis
            redis_url = self.config.database.redis_url
            try:
                self.redis = redis.from_url(redis_url)
                self.log("info", f"✅ Redis 已连接: {redis_url}")
                self._attach_redis_handler()
            except Exception as e:
                self.log("warning", f"⚠️ Redis 连接失败: {e}")

            # 启动后台任务
            import asyncio
            asyncio.create_task(self._heartbeat_loop())
            asyncio.create_task(self._task_polling_loop())
            self.log("info", "🔄 后台任务已启动（心跳、任务轮询）")

            yield

            # Shutdown: 关闭 Redis
            if self.redis:
                await self.redis.close()
                self.log("info", "Redis 连接已关闭")

        # 初始化 FastAPI
        self.app = FastAPI(title=f"{role.capitalize()} Agent", lifespan=lifespan)

        # 编排器 URL (使用 localhost 替代 0.0.0.0)
        orchestrator_host = self.config.orchestrator.host
        if orchestrator_host == "0.0.0.0":
            orchestrator_host = "localhost"
        self.orchestrator_url = f"http://{orchestrator_host}:{self.config.orchestrator.port}"

        # 加载 SOUL
        self.soul = self._load_soul()
        self.skills = self._load_skills()

        # 注册路由
        self._setup_routes()

    def _get_port(self) -> int:
        """获取 Agent 端口"""
        # 端口映射
        port_mapping = {
            "architect": 8001,
            "backend": 8002,
            "frontend": 8003,
            "tester": 8004,
        }
        return port_mapping.get(self.role, 8001)

    def _setup_logger(self) -> logging.Logger:
        """设置日志器"""
        logger = logging.getLogger(f"agent.{self.role}")
        logger.setLevel(logging.DEBUG)

        # 控制台输出
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_format = logging.Formatter(
            f"[{self.role}] %(asctime)s - %(levelname)s - %(message)s"
        )
        console_handler.setFormatter(console_format)
        logger.addHandler(console_handler)

        return logger

    def _attach_redis_handler(self):
        """Redis 连接后附加 Redis 日志处理器"""
        if self.redis:
            redis_handler = RedisLogHandler(self.redis, self.role)
            redis_handler.setLevel(logging.DEBUG)
            logger = logging.getLogger(f"agent.{self.role}")
            logger.addHandler(redis_handler)
            self.log("info", "Redis 日志处理器已附加")

    def log(self, level: str, message: str, **kwargs):
        """记录日志"""
        logger = logging.getLogger(f"agent.{self.role}")
        log_func = getattr(logger, level.lower(), logger.info)
        log_func(message, **kwargs)

    def _load_soul(self) -> dict:
        """加载 SOUL.md 配置"""
        soul_path = Path(__file__).parent.parent.parent / "agents" / self.role / "SOUL.md"

        if soul_path.exists():
            with open(soul_path) as f:
                content = f.read()

            # 解析 YAML frontmatter
            if content.startswith("---"):
                parts = content.split("---", 2)
                if len(parts) >= 3:
                    import yaml
                    return yaml.safe_load(parts[1])

            # 无 frontmatter 时，解析 Markdown 结构
            soul = {
                "raw_content": content,
                "sections": self._parse_markdown_sections(content)
            }
            return soul

        return {}

    def _parse_markdown_sections(self, content: str) -> dict:
        """解析 Markdown 章节结构"""
        sections = {}
        current_section = None
        current_content = []

        for line in content.split('\n'):
            # 检测二级标题作为章节
            if line.startswith('## '):
                if current_section:
                    sections[current_section] = '\n'.join(current_content).strip()
                current_section = line[3:].strip()
                current_content = []
            elif current_section:
                current_content.append(line)

        # 保存最后一个章节
        if current_section:
            sections[current_section] = '\n'.join(current_content).strip()

        return sections

    def _load_skills(self) -> Dict[str, str]:
        """加载所有技能"""
        skills = {}
        skills_path = Path(__file__).parent.parent.parent / "agents" / self.role / "skills"

        if skills_path.exists():
            for skill_dir in skills_path.iterdir():
                if skill_dir.is_dir():
                    skill_file = skill_dir / "SKILL.md"
                    if skill_file.exists():
                        with open(skill_file) as f:
                            skills[skill_dir.name] = f.read()

        # 加载共享技能
        shared_skills_path = Path(__file__).parent.parent.parent / "agents" / "shared" / "skills"
        if shared_skills_path.exists():
            for skill_dir in shared_skills_path.iterdir():
                if skill_dir.is_dir():
                    skill_file = skill_dir / "SKILL.md"
                    if skill_file.exists():
                        with open(skill_file) as f:
                            skills[skill_dir.name] = f.read()

        return skills

    def _setup_routes(self):
        """设置路由"""
        @self.app.get("/health")
        async def health():
            return {"status": "healthy", "agent": self.role}

        @self.app.post("/api/task")
        async def handle_task(task: TaskRequest):
            """处理任务"""
            self.log("info", f"📥 收到任务: {task.title} (ID: {task.task_id})")

            # 分析任务（task_id 以 "req_" 开头）跳过就绪检查
            if not task.task_id.startswith("req_"):
                # 检查任务是否可以开始
                ready_check = await self.check_task_ready(task.task_id)
                if not ready_check.get("ready", True):  # 默认允许执行（向后兼容）
                    missing_signals = ready_check.get("missing_signals", [])
                    pending_deps = ready_check.get("pending_dependencies", [])
                    error_msg = f"任务尚未就绪。"
                    if missing_signals:
                        error_msg += f" 缺少信号: {', '.join(missing_signals)}"
                    if pending_deps:
                        error_msg += f" 等待依赖任务: {', '.join(pending_deps)}"
                    self.log("warning", f"⚠️ {error_msg}")
                    raise HTTPException(status_code=400, detail=error_msg)

            # 发送心跳 - 包含任务标题
            await self._send_heartbeat("busy", task.task_id, task.title)
            self.log("info", f"🔄 开始执行任务: {task.title}")

            try:
                result = await self.execute_task(task)

                # 发送完成心跳
                await self._send_heartbeat("idle")

                # 发送工作简报到监控台
                await self._send_work_report(task, result)
                self.log("info", f"✅ 任务完成: {task.title}")

                # 发送完成信号（如果任务定义了 signals_to_emit）
                if task.context and task.context.get("signals_to_emit"):
                    for signal in task.context["signals_to_emit"]:
                        await self.emit_signal(
                            signal=signal,
                            task_id=task.task_id,
                            requirement_id=task.context.get("requirement_id")
                        )

                return {"status": "completed", "result": result}

            except Exception as e:
                await self._send_heartbeat("error")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/api/skills")
        async def list_skills():
            """列出可用技能"""
            return {"skills": list(self.skills.keys())}

        @self.app.get("/api/skills/{skill_name}")
        async def get_skill(skill_name: str):
            """获取技能详情"""
            if skill_name not in self.skills:
                raise HTTPException(status_code=404, detail="Skill not found")
            return {"skill": skill_name, "content": self.skills[skill_name]}

        @self.app.get("/api/config")
        async def get_agent_config():
            """获取当前 Agent 配置"""
            return {
                "role": self.role,
                "model": self.agent_config["model"],
                "temperature": self.agent_config["temperature"],
                "provider": self.agent_config["provider"],
            }

    async def _send_heartbeat(self, status: str, current_task: str = "", task_title: str = ""):
        """发送心跳到编排器"""
        async with httpx.AsyncClient() as client:
            try:
                await client.post(
                    f"{self.orchestrator_url}/api/internal/agents/{self.role}/heartbeat",
                    json={
                        "status": status,
                        "current_task": current_task,
                        "task_title": task_title
                    },
                    timeout=5.0
                )
            except Exception:
                pass  # 忽略心跳失败

    async def _send_work_report(self, task: TaskRequest, result: Dict[str, Any]):
        """发送工作简报到监控台"""
        async with httpx.AsyncClient() as client:
            try:
                await client.post(
                    f"{self.orchestrator_url}/api/internal/work-reports",
                    json={
                        "agent": self.role,
                        "task_id": task.task_id,
                        "task_title": task.title,
                        "summary": result.get("summary", "任务完成") if result else "任务完成",
                        "timestamp": datetime.utcnow().isoformat()
                    },
                    timeout=5.0
                )
            except Exception:
                pass  # 忽略报告失败

    @abstractmethod
    async def execute_task(self, task: TaskRequest) -> Dict[str, Any]:
        """执行任务（子类实现）"""
        pass

    async def fetch_assigned_tasks(self) -> List[Dict[str, Any]]:
        """获取分配给当前 Agent 的任务"""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{self.orchestrator_url}/api/internal/tasks",
                    params={"assigned_agent": self.role, "status": "pending"},
                    timeout=10.0
                )
                if response.status_code == 200:
                    return response.json().get("tasks", [])
            except Exception as e:
                self.log("error", f"获取任务失败: {e}")
        return []

    async def claim_task(self, task_id: str) -> bool:
        """领取任务"""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.orchestrator_url}/api/internal/tasks/{task_id}/claim",
                    params={"agent_name": self.role},
                    timeout=10.0
                )
                return response.status_code == 200
            except Exception as e:
                self.log("error", f"领取任务失败: {e}")
        return False

    async def submit_task_result(
        self,
        task_id: str,
        pr_url: Optional[str] = None,
        summary: Optional[str] = None
    ) -> bool:
        """提交任务结果"""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.orchestrator_url}/api/internal/tasks/{task_id}/submit",
                    json={"pr_url": pr_url, "summary": summary},
                    timeout=10.0
                )
                return response.status_code == 200
            except Exception as e:
                self.log("error", f"提交任务失败: {e}")
        return False

    async def complete_task_direct(
        self,
        task_id: str,
        summary: Optional[str] = None
    ) -> bool:
        """直接完成任务（不需要测试）"""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.orchestrator_url}/api/internal/tasks/{task_id}/complete-direct",
                    json={"summary": summary},
                    timeout=10.0
                )
                return response.status_code == 200
            except Exception as e:
                self.log("error", f"直接完成任务失败: {e}")
        return False

    async def check_task_ready(self, task_id: str) -> Dict[str, Any]:
        """检查任务是否可以开始（所有信号是否已收到）"""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{self.orchestrator_url}/api/internal/tasks/{task_id}/ready",
                    timeout=10.0
                )
                if response.status_code == 200:
                    return response.json()
                else:
                    return {"ready": False, "error": f"HTTP {response.status_code}"}
            except Exception as e:
                self.log("error", f"检查任务就绪失败: {e}")
                return {"ready": False, "error": str(e)}

    async def emit_signal(
        self,
        signal: str,
        task_id: str,
        requirement_id: Optional[str] = None
    ) -> bool:
        """发送信号，通知依赖任务可以开始"""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.orchestrator_url}/api/internal/signals",
                    json={
                        "signal": signal,
                        "task_id": task_id,
                        "requirement_id": requirement_id,
                        "agent": self.role
                    },
                    timeout=10.0
                )
                return response.status_code == 200
            except Exception as e:
                self.log("error", f"发送信号失败: {e}")
        return False

    async def get_github_service(self):
        """获取 GitHub 服务实例（如果配置）"""
        if not self.redis:
            return None

        try:
            # 从 Redis 获取 GitHub 配置
            git_token = await self.redis.hget("config:git", "token")
            if not git_token:
                return None

            token = git_token.decode('utf-8') if isinstance(git_token, bytes) else git_token

            git_repo = await self.redis.hget("config:git", "repository")
            if not git_repo:
                return None

            repository = git_repo.decode('utf-8') if isinstance(git_repo, bytes) else git_repo

            git_project = await self.redis.hget("config:git", "project_id")
            project_id = git_project.decode('utf-8') if isinstance(git_project, bytes) else git_project if git_project else None

            from app.services.github_service import GitHubService, GitHubConfig
            return GitHubService(GitHubConfig(
                token=token,
                repository=repository,
                project_id=project_id
            ))
        except Exception as e:
            self.log("error", f"获取 GitHub 服务失败: {e}")
            return None

    async def get_runtime_provider_config(self, provider_name: str) -> Dict[str, str]:
        """从 Redis 获取运行时 Provider 配置"""
        if not self.redis:
            return {}

        config = {}
        try:
            data = await self.redis.hgetall(f"config:provider:{provider_name}")
            if data:
                for k, v in data.items():
                    key = k.decode('utf-8') if isinstance(k, bytes) else k
                    value = v.decode('utf-8') if isinstance(v, bytes) else v
                    config[key] = value
        except Exception:
            pass
        return config

    async def get_runtime_agent_config(self) -> Dict[str, Any]:
        """从 Redis 获取运行时 Agent 配置"""
        if not self.redis:
            return {}

        config = {}
        try:
            data = await self.redis.hgetall(f"config:agent:{self.role}")
            if data:
                for k, v in data.items():
                    key = k.decode('utf-8') if isinstance(k, bytes) else k
                    value = v.decode('utf-8') if isinstance(v, bytes) else v
                    # 尝试解析 JSON
                    if value and value[0] in '{[':
                        try:
                            config[key] = json.loads(value)
                        except json.JSONDecodeError:
                            config[key] = value
                    else:
                        config[key] = value
        except Exception:
            pass
        return config

    async def call_llm(
        self,
        messages: List[dict],
        model: Optional[str] = None,
        **kwargs
    ) -> str:
        """调用 LLM（使用配置的供应商）"""
        # 获取运行时 Agent 配置
        runtime_agent_config = await self.get_runtime_agent_config()

        # 合并配置（运行时配置优先）
        merged_agent_config = {**self.agent_config, **runtime_agent_config}

        # 获取使用的模型和供应商
        use_model = model or merged_agent_config.get("model", self.agent_config["model"])

        # 检查 Agent 是否有独立的 API 配置
        agent_api_key = merged_agent_config.get("api_key")
        agent_api_base = merged_agent_config.get("api_base")

        # 获取供应商名称和配置
        provider_config = None
        if agent_api_key:
            # 使用 Agent 独立配置的供应商
            provider_name = merged_agent_config.get("provider", "openrouter")
            api_key = agent_api_key
            api_base = agent_api_base
        else:
            # 优先使用配置中指定的 provider，而不是根据模型名推断
            explicit_provider = merged_agent_config.get("provider")
            if explicit_provider:
                provider_name = explicit_provider
                provider_config = getattr(self.config.providers, provider_name, None)
            else:
                # 使用全局供应商配置（根据模型名推断）
                provider_config, provider_name = self.config.get_provider(use_model)

            # 从 Redis 获取运行时 Provider 配置
            runtime_provider_config = await self.get_runtime_provider_config(provider_name)

            # 合并 API Key（运行时配置优先）
            api_key = runtime_provider_config.get("api_key") or provider_config.api_key
            api_base = runtime_provider_config.get("api_base") or provider_config.api_base

        if not api_key:
            raise HTTPException(
                status_code=500,
                detail=f"未配置 {provider_name} 的 API Key，请在设置页面配置"
            )

        # 获取数值参数，确保类型正确
        temperature = kwargs.get("temperature", merged_agent_config.get("temperature", self.agent_config["temperature"]))
        max_tokens = kwargs.get("max_tokens", merged_agent_config.get("max_tokens", self.agent_config["max_tokens"]))

        # 确保类型正确（Redis 存储的值可能是字符串）
        if isinstance(temperature, str):
            temperature = float(temperature)
        if isinstance(max_tokens, str):
            max_tokens = int(max_tokens)

        # 构建请求参数
        request_params = {
            "model": use_model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        # 添加 reasoning_effort（如果支持）
        reasoning_effort = merged_agent_config.get("reasoning_effort")
        if reasoning_effort:
            request_params["reasoning_effort"] = reasoning_effort

        # 获取 API 端点
        if not api_base:
            if provider_name == "openrouter":
                api_base = "https://openrouter.ai/api/v1"
            elif provider_name == "anthropic":
                api_base = "https://api.anthropic.com/v1"
            elif provider_name == "openai":
                api_base = "https://api.openai.com/v1"
            elif provider_name == "deepseek":
                api_base = "https://api.deepseek.com/v1"
            elif provider_name == "dashscope":
                api_base = "https://dashscope.aliyuncs.com/compatible-mode/v1"
            else:
                api_base = "https://api.openai.com/v1"

        # 构建请求头
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        # 添加额外请求头（仅全局供应商配置有此字段）
        if provider_config and provider_config.extra_headers:
            headers.update(provider_config.extra_headers)

        # 特殊处理 OpenRouter
        if provider_name == "openrouter":
            headers.setdefault("HTTP-Referer", "https://ai-company.local")
            headers.setdefault("X-Title", "AI Company Multi-Agent System")

        # 发送请求
        endpoint = f"{api_base}/chat/completions"

        self.log("info", f"📡 调用 LLM: {use_model} via {provider_name}")

        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                endpoint,
                headers=headers,
                json=request_params
            )

            if response.status_code != 200:
                error_detail = f"LLM API 错误 ({response.status_code}): {response.text}"
                self.log("error", f"❌ {error_detail}")
                raise HTTPException(
                    status_code=response.status_code,
                    detail=error_detail
                )

            result = response.json()
            return result["choices"][0]["message"]["content"]

    async def call_llm_with_retry(
        self,
        messages: List[dict],
        max_retries: int = 3,
        retry_delay: float = 5.0,
        **kwargs
    ) -> str:
        """调用 LLM 带重试机制"""
        last_error = None

        for attempt in range(max_retries):
            try:
                return await self.call_llm(messages, **kwargs)
            except Exception as e:
                last_error = e
                error_msg = str(e)

                # 检查是否是可重试的错误
                is_retryable = (
                    "disconnected" in error_msg.lower() or
                    "timeout" in error_msg.lower() or
                    "connection" in error_msg.lower() or
                    "502" in error_msg or
                    "503" in error_msg or
                    "504" in error_msg
                )

                if is_retryable and attempt < max_retries - 1:
                    self.log("warning", f"LLM 调用失败 (尝试 {attempt + 1}/{max_retries}): {error_msg[:100]}，{retry_delay}秒后重试...")
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 1.5  # 指数退避
                else:
                    break

        # 所有重试都失败
        raise last_error if last_error else Exception("LLM 调用失败")

    async def start(self):
        """Run Agent (async)"""
        import uvicorn

        # 初始化 Redis
        redis_url = self.config.database.redis_url
        self.redis = redis.from_url(redis_url)

        # 附加 Redis 日志处理器
        self._attach_redis_handler()

        # 启动心跳任务
        asyncio.create_task(self._heartbeat_loop())

        # 启动任务轮询
        asyncio.create_task(self._task_polling_loop())

        # 运行服务器
        config = uvicorn.Config(self.app, host="0.0.0.0", port=self.port)
        server = uvicorn.Server(config)
        await server.serve()

    async def _heartbeat_loop(self):
        """定期发送心跳"""
        while True:
            await self._send_heartbeat("idle")
            await asyncio.sleep(30)  # 每30秒一次

    async def _task_polling_loop(self):
        """定期检查并执行任务"""
        await asyncio.sleep(5)  # 启动延迟
        while True:
            try:
                # 获取分配给自己的待执行任务
                tasks = await self.fetch_assigned_tasks()
                if tasks:
                    self.log("info", f"🔍 发现 {len(tasks)} 个待执行任务")
                    for task in tasks[:1]:  # 每次只处理一个任务
                        task_id = task.get("id")
                        task_title = task.get("title", "")

                        # 检查任务是否就绪
                        ready_check = await self.check_task_ready(task_id)
                        if ready_check.get("ready", True):
                            self.log("info", f"🎯 领取任务: {task_title}")
                            claimed = await self.claim_task(task_id)
                            if claimed:
                                # 构建任务请求并执行
                                from app.orchestrator.main import TaskStatus
                                task_request = TaskRequest(
                                    task_id=task_id,
                                    title=task_title,
                                    description=task.get("description", ""),
                                    context={
                                        "signals_to_emit": task.get("signals_to_emit", []),
                                        "requirement_id": task.get("parent_requirement"),
                                    }
                                )
                                try:
                                    result = await self.execute_task(task_request)
                                    self.log("info", f"✅ 任务完成: {task_title}")

                                    # 提交结果
                                    if task.get("type") == "tester":
                                        await self.complete_task_direct(task_id, result.get("summary"))
                                    else:
                                        await self.submit_task_result(
                                            task_id,
                                            pr_url=result.get("pr_url"),
                                            summary=result.get("summary")
                                        )

                                    # 发送信号
                                    signals_to_emit = task.get("signals_to_emit", [])
                                    if isinstance(signals_to_emit, str):
                                        signals_to_emit = json.loads(signals_to_emit)
                                    for signal in signals_to_emit:
                                        await self.emit_signal(signal, task_id, task.get("parent_requirement"))

                                except Exception as e:
                                    self.log("error", f"❌ 任务执行失败: {e}")
                        else:
                            missing = ready_check.get("missing_signals", [])
                            self.log("debug", f"⏳ 任务 {task_title} 等待信号: {missing}")
            except Exception as e:
                self.log("error", f"任务轮询异常: {e}")

            await asyncio.sleep(10)  # 每10秒检查一次