"""
Tests for Orchestrator Business Logic
"""
import pytest
import os
import sys
import json
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class TestOrchestratorModels:
    """测试 Orchestrator 数据模型"""

    def test_task_status_enum(self):
        """测试任务状态枚举"""
        from app.orchestrator.main import TaskStatus

        assert TaskStatus.PENDING.value == "pending"
        assert TaskStatus.ANALYZING.value == "analyzing"
        assert TaskStatus.ASSIGNED.value == "assigned"
        assert TaskStatus.IN_PROGRESS.value == "in_progress"
        assert TaskStatus.SUBMITTED.value == "submitted"
        assert TaskStatus.TESTING.value == "testing"
        assert TaskStatus.TESTED.value == "tested"
        assert TaskStatus.COMPLETED.value == "completed"
        assert TaskStatus.FAILED.value == "failed"

    def test_requirement_status_enum(self):
        """测试需求状态枚举"""
        from app.orchestrator.main import RequirementStatus

        assert RequirementStatus.DRAFT.value == "draft"
        assert RequirementStatus.SUBMITTED.value == "submitted"
        assert RequirementStatus.ANALYZING.value == "analyzing"
        assert RequirementStatus.ANALYZED.value == "analyzed"
        assert RequirementStatus.DEVELOPING.value == "developing"
        assert RequirementStatus.TESTING.value == "testing"
        assert RequirementStatus.COMPLETED.value == "completed"
        assert RequirementStatus.FAILED.value == "failed"

    def test_task_base_model(self):
        """测试 TaskBase 模型"""
        from app.orchestrator.main import TaskBase

        task = TaskBase(
            title="Test Task",
            description="Test description",
            type="backend",
            priority="high",
            context={"key": "value"}
        )
        assert task.title == "Test Task"
        assert task.description == "Test description"
        assert task.type == "backend"
        assert task.priority == "high"
        assert task.context == {"key": "value"}

    def test_task_base_defaults(self):
        """测试 TaskBase 默认值"""
        from app.orchestrator.main import TaskBase

        task = TaskBase(title="Test", description="Test")
        assert task.type is None
        assert task.priority == "medium"
        assert task.context is None

    def test_requirement_model(self):
        """测试 Requirement 模型"""
        from app.orchestrator.main import Requirement

        req = Requirement(
            title="Test Requirement",
            description="Test description",
            priority="high",
            attachments=["file1.pdf"]
        )
        assert req.title == "Test Requirement"
        assert req.description == "Test description"
        assert req.priority == "high"
        assert req.attachments == ["file1.pdf"]

    def test_requirement_defaults(self):
        """测试 Requirement 默认值"""
        from app.orchestrator.main import Requirement

        req = Requirement(title="Test", description="Test")
        assert req.priority == "medium"
        assert req.attachments is None


class TestDetermineAgent:
    """测试 Agent 决策逻辑"""

    def test_architect_keywords(self):
        """测试架构师关键词"""
        from app.orchestrator.main import determine_agent

        assert determine_agent(None, "系统架构设计") == "architect"
        assert determine_agent(None, "API 设计方案") == "architect"
        assert determine_agent(None, "architecture design") == "architect"
        assert determine_agent("architecture", "描述") == "architect"
        assert determine_agent("api_design", "描述") == "architect"

    def test_backend_keywords(self):
        """测试后端关键词"""
        from app.orchestrator.main import determine_agent

        assert determine_agent(None, "后端接口开发") == "backend"
        assert determine_agent(None, "backend service") == "backend"
        assert determine_agent("backend", "描述") == "backend"
        assert determine_agent("database", "描述") == "backend"

    def test_frontend_keywords(self):
        """测试前端关键词"""
        from app.orchestrator.main import determine_agent

        assert determine_agent(None, "前端页面开发") == "frontend"
        assert determine_agent(None, "UI 组件实现") == "frontend"
        assert determine_agent(None, "frontend page") == "frontend"
        assert determine_agent("frontend", "描述") == "frontend"
        assert determine_agent("ui", "描述") == "frontend"

    def test_tester_keywords(self):
        """测试测试关键词"""
        from app.orchestrator.main import determine_agent

        assert determine_agent(None, "测试用例编写") == "tester"
        assert determine_agent(None, "QA 验证") == "tester"
        assert determine_agent(None, "test validation") == "tester"
        assert determine_agent("testing", "描述") == "tester"
        assert determine_agent("qa", "描述") == "tester"

    def test_default_to_architect(self):
        """测试默认分配给架构师"""
        from app.orchestrator.main import determine_agent

        assert determine_agent(None, "普通任务描述") == "architect"
        assert determine_agent(None, "") == "architect"

    def test_type_mapping_priority(self):
        """测试类型映射优先级"""
        from app.orchestrator.main import determine_agent

        # 类型映射应该优先于关键词
        assert determine_agent("backend", "前端架构设计") == "backend"
        assert determine_agent("frontend", "后端接口开发") == "frontend"


class TestAgentEndpoints:
    """测试 Agent 端点配置"""

    def test_agent_endpoints_defined(self):
        """测试 Agent 端点已定义"""
        from app.orchestrator.main import AGENT_ENDPOINTS

        assert "architect" in AGENT_ENDPOINTS
        assert "backend" in AGENT_ENDPOINTS
        assert "frontend" in AGENT_ENDPOINTS
        assert "tester" in AGENT_ENDPOINTS

    def test_agent_endpoints_format(self):
        """测试 Agent 端点格式"""
        from app.orchestrator.main import AGENT_ENDPOINTS

        for name, endpoint in AGENT_ENDPOINTS.items():
            assert endpoint.startswith("http://")
            assert "localhost" in endpoint
            assert ":800" in endpoint


class TestPublishActivity:
    """测试活动发布"""

    @pytest.mark.asyncio
    async def test_publish_activity(self):
        """测试发布活动"""
        from app.orchestrator.main import publish_activity

        mock_redis = AsyncMock()
        mock_redis.lpush = AsyncMock()
        mock_redis.ltrim = AsyncMock()
        mock_redis.publish = AsyncMock()

        # Mock redis_client
        with patch('app.orchestrator.main.redis_client', mock_redis):
            activity = {
                "type": "test",
                "message": "Test activity"
            }
            await publish_activity(activity)

            mock_redis.lpush.assert_called_once()
            mock_redis.ltrim.assert_called_once()
            mock_redis.publish.assert_called_once()


class TestUpdateTaskStatus:
    """测试任务状态更新"""

    @pytest.mark.asyncio
    async def test_update_task_status_completed(self):
        """测试完成状态更新"""
        from app.orchestrator.main import update_task_status, TaskStatus

        mock_redis = AsyncMock()
        mock_redis.hset = AsyncMock()
        mock_redis.decr = AsyncMock()
        mock_redis.incr = AsyncMock()
        mock_redis.lpush = AsyncMock()
        mock_redis.ltrim = AsyncMock()
        mock_redis.publish = AsyncMock()

        with patch('app.orchestrator.main.redis_client', mock_redis):
            await update_task_status("task-123", TaskStatus.COMPLETED)

            mock_redis.hset.assert_called()
            mock_redis.decr.assert_called()
            mock_redis.incr.assert_called()

    @pytest.mark.asyncio
    async def test_update_task_status_failed(self):
        """测试失败状态更新"""
        from app.orchestrator.main import update_task_status, TaskStatus

        mock_redis = AsyncMock()
        mock_redis.hset = AsyncMock()
        mock_redis.decr = AsyncMock()
        mock_redis.incr = AsyncMock()
        mock_redis.lpush = AsyncMock()
        mock_redis.ltrim = AsyncMock()
        mock_redis.publish = AsyncMock()

        with patch('app.orchestrator.main.redis_client', mock_redis):
            await update_task_status("task-123", TaskStatus.FAILED, error="Test error")

            mock_redis.hset.assert_called()

    @pytest.mark.asyncio
    async def test_update_task_status_with_result(self):
        """测试带结果的状态更新"""
        from app.orchestrator.main import update_task_status, TaskStatus

        mock_redis = AsyncMock()
        mock_redis.hset = AsyncMock()
        mock_redis.decr = AsyncMock()
        mock_redis.incr = AsyncMock()
        mock_redis.lpush = AsyncMock()
        mock_redis.ltrim = AsyncMock()
        mock_redis.publish = AsyncMock()

        with patch('app.orchestrator.main.redis_client', mock_redis):
            await update_task_status(
                "task-123",
                TaskStatus.COMPLETED,
                result={"key": "value"}
            )

            mock_redis.hset.assert_called()


class TestGetGitHubService:
    """测试 GitHub 服务获取"""

    @pytest.mark.asyncio
    async def test_get_github_service_no_token(self):
        """测试没有 token 时的处理"""
        from app.orchestrator.main import get_github_service

        mock_redis = AsyncMock()
        mock_redis.hget = AsyncMock(return_value=None)

        with patch('app.orchestrator.main.redis_client', mock_redis):
            service = await get_github_service()
            assert service is None

    @pytest.mark.asyncio
    async def test_get_github_service_with_config(self):
        """测试有配置时的处理"""
        from app.orchestrator.main import get_github_service

        mock_redis = AsyncMock()

        def mock_hget(hash_key, key):
            if key == "token":
                return b"test-token"
            elif key == "repository":
                return b"owner/repo"
            elif key == "project_id":
                return b"project-123"
            return None

        mock_redis.hget = AsyncMock(side_effect=mock_hget)

        with patch('app.orchestrator.main.redis_client', mock_redis):
            service = await get_github_service()
            assert service is not None
            assert service.config.token == "test-token"
            assert service.config.repository == "owner/repo"

    @pytest.mark.asyncio
    async def test_get_github_service_invalid_token(self):
        """测试无效 token 时的处理"""
        from app.orchestrator.main import get_github_service

        mock_redis = AsyncMock()

        def mock_hget(hash_key, key):
            if key == "token":
                return b"your_github_token_here"
            return None

        mock_redis.hget = AsyncMock(side_effect=mock_hget)

        with patch('app.orchestrator.main.redis_client', mock_redis):
            service = await get_github_service()
            assert service is None


class TestOrchestratorHealth:
    """测试健康检查"""

    @pytest.mark.asyncio
    async def test_health_redis_connected(self):
        """测试 Redis 连接时的健康检查"""
        from app.orchestrator.main import health

        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=True)

        with patch('app.orchestrator.main.redis_client', mock_redis):
            result = await health()
            assert result["status"] == "healthy"
            assert result["service"] == "orchestrator"
            assert result["redis"] == "connected"

    @pytest.mark.asyncio
    async def test_health_redis_disconnected(self):
        """测试 Redis 断开时的健康检查"""
        from app.orchestrator.main import health

        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(side_effect=Exception("Connection failed"))

        with patch('app.orchestrator.main.redis_client', mock_redis):
            result = await health()
            assert result["status"] == "healthy"
            assert result["redis"] == "disconnected"