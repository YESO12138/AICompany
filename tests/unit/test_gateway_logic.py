"""
Tests for Gateway Business Logic
"""
import pytest
import os
import sys
import json
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class TestGatewayModels:
    """测试 Gateway 数据模型"""

    def test_agent_config_update_model(self):
        """测试 Agent 配置更新模型"""
        from app.gateway.main import AgentConfigUpdate

        update = AgentConfigUpdate(
            model="gpt-4",
            provider="openai",
            temperature=0.7
        )
        assert update.model == "gpt-4"
        assert update.provider == "openai"
        assert update.temperature == 0.7

    def test_provider_config_update_model(self):
        """测试供应商配置更新模型"""
        from app.gateway.main import ProviderConfigUpdate

        update = ProviderConfigUpdate(
            api_key="test-key",
            api_base="https://api.test.com"
        )
        assert update.api_key == "test-key"
        assert update.api_base == "https://api.test.com"

    def test_git_config_update_model(self):
        """测试 Git 配置更新模型"""
        from app.gateway.main import GitConfigUpdate

        update = GitConfigUpdate(
            token="test-token",
            repository="owner/repo"
        )
        assert update.token == "test-token"
        assert update.repository == "owner/repo"

    def test_webhook_config_update_model(self):
        """测试 Webhook 配置更新模型"""
        from app.gateway.main import WebhookConfigUpdate

        update = WebhookConfigUpdate(
            secret="test-secret",
            enabled=True
        )
        assert update.secret == "test-secret"
        assert update.enabled is True

    def test_create_issue_request_model(self):
        """测试创建 Issue 请求模型"""
        from app.gateway.main import CreateIssueRequest

        request = CreateIssueRequest(
            title="Test Issue",
            body="Test body",
            labels=["bug", "enhancement"]
        )
        assert request.title == "Test Issue"
        assert request.body == "Test body"
        assert request.labels == ["bug", "enhancement"]

    def test_create_branch_request_model(self):
        """测试创建分支请求模型"""
        from app.gateway.main import CreateBranchRequest

        request = CreateBranchRequest(
            branch_name="feature/test",
            base_branch="main"
        )
        assert request.branch_name == "feature/test"
        assert request.base_branch == "main"

    def test_create_pull_request_request_model(self):
        """测试创建 PR 请求模型"""
        from app.gateway.main import CreatePullRequestRequest

        request = CreatePullRequestRequest(
            title="Test PR",
            head="feature/test",
            base="main",
            body="PR body",
            draft=False
        )
        assert request.title == "Test PR"
        assert request.head == "feature/test"
        assert request.base == "main"


class TestDefaultAgentEndpoints:
    """测试默认 Agent 端点"""

    def test_default_agent_endpoints_defined(self):
        """测试默认端点已定义"""
        from app.gateway.main import DEFAULT_AGENT_ENDPOINTS

        assert "architect" in DEFAULT_AGENT_ENDPOINTS
        assert "backend" in DEFAULT_AGENT_ENDPOINTS
        assert "frontend" in DEFAULT_AGENT_ENDPOINTS
        assert "tester" in DEFAULT_AGENT_ENDPOINTS

    def test_default_agent_endpoints_format(self):
        """测试端点格式"""
        from app.gateway.main import DEFAULT_AGENT_ENDPOINTS

        for name, endpoint in DEFAULT_AGENT_ENDPOINTS.items():
            assert endpoint.startswith("http://")
            assert "localhost" in endpoint
            assert ":800" in endpoint


class TestGatewayRoutes:
    """测试 Gateway 路由定义"""

    def test_health_route_exists(self):
        """测试健康检查路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/health" in routes

    def test_agents_route_exists(self):
        """测试 Agent 列表路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/api/v1/agents" in routes

    def test_tasks_routes_exist(self):
        """测试任务路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/api/v1/tasks" in routes

    def test_requirements_route_exists(self):
        """测试需求路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/api/v1/requirements" in routes

    def test_config_routes_exist(self):
        """测试配置路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/api/v1/config/providers" in routes
            assert "/api/v1/config/agents" in routes
            assert "/api/v1/config/git" in routes

    def test_github_routes_exist(self):
        """测试 GitHub API 路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/api/v1/github/issues" in routes
            assert "/api/v1/github/branches" in routes
            assert "/api/v1/github/pulls" in routes


class TestGetAgentEndpoints:
    """测试获取 Agent 端点"""

    @pytest.mark.asyncio
    async def test_get_agent_endpoints_no_redis(self):
        """测试没有 Redis 时的端点获取"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import get_agent_endpoints

            # Mock redis_client 为 None
            import app.gateway.main as gateway_module
            original_redis = gateway_module.redis_client
            gateway_module.redis_client = None

            try:
                endpoints = await get_agent_endpoints()
                assert "architect" in endpoints
                assert "backend" in endpoints
            finally:
                gateway_module.redis_client = original_redis

    @pytest.mark.asyncio
    async def test_get_agent_endpoints_with_redis(self):
        """测试有 Redis 时的端点获取"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis_instance = AsyncMock()
            mock_redis_instance.hget = AsyncMock(return_value=b"http://localhost:9001")
            mock_redis.return_value = mock_redis_instance

            from app.gateway.main import get_agent_endpoints

            # Mock redis_client
            import app.gateway.main as gateway_module
            original_redis = gateway_module.redis_client
            gateway_module.redis_client = mock_redis_instance

            try:
                endpoints = await get_agent_endpoints()
                assert "architect" in endpoints
            finally:
                gateway_module.redis_client = original_redis