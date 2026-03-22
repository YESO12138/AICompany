"""
Integration Tests for Orchestrator
"""
import pytest
import os
import sys
import json
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from pydantic import BaseModel


class TestOrchestratorModels:
    """测试 Orchestrator 数据模型"""

    def test_requirement_model(self):
        """测试需求模型"""
        from app.orchestrator.main import Requirement

        req = Requirement(
            title="Test Requirement",
            description="Test description"
        )
        assert req.title == "Test Requirement"
        assert req.priority == "medium"

    def test_task_base_model(self):
        """测试任务基础模型"""
        from app.orchestrator.main import TaskBase

        task = TaskBase(
            title="Test Task",
            description="Test description",
            type="backend"
        )
        assert task.title == "Test Task"
        assert task.type == "backend"

    def test_requirement_with_attachments(self):
        """测试带附件的需求"""
        from app.orchestrator.main import Requirement

        req = Requirement(
            title="Test",
            description="Test",
            attachments=["file1.pdf", "file2.png"]
        )
        assert req.attachments == ["file1.pdf", "file2.png"]

    def test_task_with_context(self):
        """测试带上下文的任务"""
        from app.orchestrator.main import TaskBase

        task = TaskBase(
            title="Test",
            description="Test",
            context={"key": "value"}
        )
        assert task.context == {"key": "value"}


class TestOrchestratorEndpoints:
    """测试 Orchestrator 端点"""

    @pytest.mark.asyncio
    async def test_health_endpoint(self):
        """测试健康检查端点"""
        from app.orchestrator.main import health

        result = await health()
        assert result["status"] == "healthy"
        assert "redis" in result


class TestTaskStatus:
    """测试任务状态"""

    def test_task_status_values(self):
        """测试任务状态值"""
        from app.orchestrator.main import TaskStatus

        assert TaskStatus.PENDING.value == "pending"
        assert TaskStatus.IN_PROGRESS.value == "in_progress"
        assert TaskStatus.COMPLETED.value == "completed"

    def test_task_status_all_values(self):
        """测试所有任务状态值"""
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


class TestRequirementStatus:
    """测试需求状态"""

    def test_requirement_status_values(self):
        """测试需求状态值"""
        from app.orchestrator.main import RequirementStatus

        assert RequirementStatus.DRAFT.value == "draft"
        assert RequirementStatus.SUBMITTED.value == "submitted"
        assert RequirementStatus.ANALYZING.value == "analyzing"
        assert RequirementStatus.COMPLETED.value == "completed"

    def test_requirement_status_all_values(self):
        """测试所有需求状态值"""
        from app.orchestrator.main import RequirementStatus

        assert RequirementStatus.DRAFT.value == "draft"
        assert RequirementStatus.SUBMITTED.value == "submitted"
        assert RequirementStatus.ANALYZING.value == "analyzing"
        assert RequirementStatus.ANALYZED.value == "analyzed"
        assert RequirementStatus.DEVELOPING.value == "developing"
        assert RequirementStatus.TESTING.value == "testing"
        assert RequirementStatus.COMPLETED.value == "completed"
        assert RequirementStatus.FAILED.value == "failed"


class TestDetermineAgent:
    """测试 Agent 决策逻辑"""

    def test_determine_agent_architect(self):
        """测试架构师关键词"""
        from app.orchestrator.main import determine_agent

        assert determine_agent(None, "系统架构设计") == "architect"
        assert determine_agent(None, "API 设计方案") == "architect"
        assert determine_agent("architecture", "描述") == "architect"
        assert determine_agent("api_design", "描述") == "architect"

    def test_determine_agent_backend(self):
        """测试后端关键词"""
        from app.orchestrator.main import determine_agent

        assert determine_agent(None, "后端接口开发") == "backend"
        assert determine_agent(None, "backend service") == "backend"
        assert determine_agent("backend", "描述") == "backend"
        assert determine_agent("database", "描述") == "backend"

    def test_determine_agent_frontend(self):
        """测试前端关键词"""
        from app.orchestrator.main import determine_agent

        assert determine_agent(None, "前端页面开发") == "frontend"
        assert determine_agent(None, "UI 组件实现") == "frontend"
        assert determine_agent("frontend", "描述") == "frontend"
        assert determine_agent("ui", "描述") == "frontend"

    def test_determine_agent_tester(self):
        """测试测试关键词"""
        from app.orchestrator.main import determine_agent

        assert determine_agent(None, "测试用例编写") == "tester"
        assert determine_agent(None, "QA 验证") == "tester"
        assert determine_agent("testing", "描述") == "tester"
        assert determine_agent("qa", "描述") == "tester"

    def test_determine_agent_default(self):
        """测试默认分配"""
        from app.orchestrator.main import determine_agent

        assert determine_agent(None, "普通任务描述") == "architect"

    def test_determine_agent_type_priority(self):
        """测试类型优先级"""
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


class TestPublishActivity:
    """测试活动发布"""

    @pytest.mark.asyncio
    async def test_publish_activity(self):
        """测试发布活动"""
        from app.orchestrator.main import publish_activity

        # Mock Redis
        with patch('app.orchestrator.main.redis_client') as mock_redis:
            mock_redis.lpush = AsyncMock()
            mock_redis.ltrim = AsyncMock()
            mock_redis.publish = AsyncMock()

            activity = {
                "type": "test",
                "message": "Test activity"
            }
            await publish_activity(activity)

            mock_redis.lpush.assert_called_once()
            mock_redis.ltrim.assert_called_once()
            mock_redis.publish.assert_called_once()


class TestTaskModel:
    """测试 Task 模型"""

    def test_task_creation(self):
        """测试任务创建"""
        from app.orchestrator.main import Task, TaskStatus
        from datetime import datetime

        task = Task(
            id="task-123",
            title="Test Task",
            description="Test description",
            status=TaskStatus.PENDING,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        assert task.id == "task-123"
        assert task.status == TaskStatus.PENDING

    def test_task_with_assigned_agent(self):
        """测试带分配 Agent 的任务"""
        from app.orchestrator.main import Task, TaskStatus
        from datetime import datetime

        task = Task(
            id="task-123",
            title="Test",
            description="Test",
            status=TaskStatus.PENDING,
            assigned_agent="backend",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        assert task.assigned_agent == "backend"


class TestUpdateTaskStatus:
    """测试任务状态更新"""

    @pytest.mark.asyncio
    async def test_update_task_status(self):
        """测试更新任务状态"""
        from app.orchestrator.main import update_task_status, TaskStatus

        with patch('app.orchestrator.main.redis_client') as mock_redis:
            mock_redis.hset = AsyncMock()
            mock_redis.decr = AsyncMock()
            mock_redis.incr = AsyncMock()
            mock_redis.lpush = AsyncMock()
            mock_redis.ltrim = AsyncMock()
            mock_redis.publish = AsyncMock()

            await update_task_status("task-123", TaskStatus.COMPLETED)

            mock_redis.hset.assert_called()


class TestGetGitHubService:
    """测试 GitHub 服务获取"""

    @pytest.mark.asyncio
    async def test_get_github_service_no_token(self):
        """测试没有 token 时的处理"""
        from app.orchestrator.main import get_github_service

        with patch('app.orchestrator.main.redis_client') as mock_redis:
            mock_redis.hget = AsyncMock(return_value=None)

            service = await get_github_service()
            assert service is None

    @pytest.mark.asyncio
    async def test_get_github_service_with_token(self):
        """测试有 token 时的处理"""
        from app.orchestrator.main import get_github_service

        with patch('app.orchestrator.main.redis_client') as mock_redis:
            mock_redis.hget = AsyncMock(side_effect=lambda h, k: {
                ("config:git", "token"): "test-token",
                ("config:git", "repository"): "owner/repo",
                ("config:git", "project_id"): "project-123"
            }.get((h, k)))

            service = await get_github_service()
            assert service is not None