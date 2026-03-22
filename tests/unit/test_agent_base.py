"""
Tests for Agent Base
"""
import pytest
import os
import sys
import json
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.agent.base import AgentBase, TaskRequest


class ConcreteAgent(AgentBase):
    """测试用的具体 Agent"""

    def __init__(self):
        super().__init__(role="test")

    async def execute_task(self, task: TaskRequest):
        return {"result": "test"}


class TestTaskRequest:
    """测试 TaskRequest 模型"""

    def test_create_task_request(self):
        """测试创建任务请求"""
        task = TaskRequest(
            task_id="task-123",
            title="Test Task",
            description="Test description"
        )
        assert task.task_id == "task-123"
        assert task.title == "Test Task"
        assert task.context is None

    def test_task_request_with_context(self):
        """测试带上下文的任务请求"""
        task = TaskRequest(
            task_id="task-456",
            title="Test",
            description="Test description",
            context={"key": "value"}
        )
        assert task.context == {"key": "value"}

    def test_task_request_default_values(self):
        """测试默认值"""
        task = TaskRequest(
            task_id="test",
            title="Test",
            description="Test"
        )
        assert task.context is None


class TestAgentBaseInit:
    """测试 Agent 初始化"""

    def test_agent_role(self):
        """测试 Agent 角色"""
        agent = ConcreteAgent()
        assert agent.role == "test"

    def test_agent_port(self):
        """测试 Agent 端口"""
        agent = ConcreteAgent()
        assert agent.port == 8001

    def test_agent_config_loaded(self):
        """测试配置加载"""
        agent = ConcreteAgent()
        assert agent.config is not None

    def test_agent_app_created(self):
        """测试 FastAPI app 创建"""
        agent = ConcreteAgent()
        assert agent.app is not None


class TestLoadSoul:
    """测试 Soul 加载"""

    def test_soul_structure(self):
        """测试 Soul 结构"""
        agent = ConcreteAgent()
        assert agent.soul is not None
        assert isinstance(agent.soul, dict)

    def test_soul_sections(self):
        """测试 Soul 章节"""
        agent = ConcreteAgent()
        sections = agent.soul.get("sections", {})
        assert isinstance(sections, dict)


class TestLoadSkills:
    """测试技能加载"""

    def test_load_skills(self):
        """测试加载技能"""
        agent = ConcreteAgent()
        assert isinstance(agent.skills, dict)


class TestGetPort:
    """测试端口获取"""

    def test_architect_port(self):
        """测试架构师端口"""
        agent = ConcreteAgent()
        agent.role = "architect"
        port = agent._get_port()
        assert port == 8001

    def test_backend_port(self):
        """测试后端端口"""
        agent = ConcreteAgent()
        agent.role = "backend"
        port = agent._get_port()
        assert port == 8002

    def test_frontend_port(self):
        """测试前端端口"""
        agent = ConcreteAgent()
        agent.role = "frontend"
        port = agent._get_port()
        assert port == 8003

    def test_tester_port(self):
        """测试测试端口"""
        agent = ConcreteAgent()
        agent.role = "tester"
        port = agent._get_port()
        assert port == 8004

    def test_unknown_role_port(self):
        """测试未知角色端口"""
        agent = ConcreteAgent()
        agent.role = "unknown"
        port = agent._get_port()
        assert port == 8001  # 默认


class TestLog:
    """测试日志功能"""

    def test_log_info(self):
        """测试 info 日志"""
        agent = ConcreteAgent()
        # 不应该抛出异常
        agent.log("info", "Test message")

    def test_log_error(self):
        """测试 error 日志"""
        agent = ConcreteAgent()
        agent.log("error", "Error message")

    def test_log_warning(self):
        """测试 warning 日志"""
        agent = ConcreteAgent()
        agent.log("warning", "Warning message")


class TestGetAgentConfig:
    """测试获取 Agent 配置"""

    def test_agent_config_attribute(self):
        """测试 Agent 配置属性"""
        agent = ConcreteAgent()
        assert hasattr(agent, 'agent_config')
        assert isinstance(agent.agent_config, dict)


class TestHealthEndpoint:
    """测试健康检查端点"""

    def test_health_route_exists(self):
        """测试健康检查路由存在"""
        agent = ConcreteAgent()
        # 检查路由是否存在
        routes = [route.path for route in agent.app.routes]
        assert "/health" in routes


class TestTaskEndpoint:
    """测试任务端点"""

    def test_task_route_exists(self):
        """测试任务路由存在"""
        agent = ConcreteAgent()
        # 检查路由是否存在
        routes = [route.path for route in agent.app.routes]
        assert "/api/task" in routes


class TestCallLLM:
    """测试 LLM 调用"""

    @pytest.mark.asyncio
    async def test_call_llm_returns_string(self):
        """测试 LLM 调用返回字符串"""
        agent = ConcreteAgent()

        # 这个测试需要实际的 LLM 配置，跳过如果没有配置
        try:
            result = await agent.call_llm([
                {"role": "user", "content": "Hello"}
            ])
            assert isinstance(result, str)
        except Exception as e:
            # 如果配置不存在，跳过测试
            if "not configured" in str(e).lower() or "api key" in str(e).lower():
                pytest.skip("LLM not configured")
            raise


class TestCallLLMWithRetry:
    """测试带重试的 LLM 调用"""

    @pytest.mark.asyncio
    async def test_call_llm_with_retry_success(self):
        """测试成功调用"""
        agent = ConcreteAgent()

        try:
            result = await agent.call_llm_with_retry([
                {"role": "user", "content": "Hello"}
            ], max_retries=1)
            assert isinstance(result, str)
        except Exception as e:
            if "not configured" in str(e).lower() or "api key" in str(e).lower():
                pytest.skip("LLM not configured")
            raise

    @pytest.mark.asyncio
    async def test_call_llm_with_retry_retries_on_error(self):
        """测试错误时重试"""
        agent = ConcreteAgent()

        # Mock call_llm to fail first, then succeed
        call_count = 0
        original_call = agent.call_llm

        async def mock_call(messages, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Server disconnected")
            return "Success"

        agent.call_llm = mock_call

        result = await agent.call_llm_with_retry(
            [{"role": "user", "content": "Test"}],
            max_retries=3,
            retry_delay=0.1
        )

        assert result == "Success"
        assert call_count == 3


class TestModuleLevelApp:
    """测试模块级 app 变量"""

    def test_architect_module_has_app(self):
        """测试架构师模块有 app 变量"""
        from app.agent.architect import app
        assert app is not None

    def test_backend_module_has_app(self):
        """测试后端模块有 app 变量"""
        from app.agent.backend import app
        assert app is not None