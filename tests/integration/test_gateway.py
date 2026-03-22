"""
Integration Tests for Gateway API
Tests route existence and model validation only
"""
import pytest
import os
import sys
from unittest.mock import AsyncMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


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

    def test_config_providers_route_exists(self):
        """测试供应商配置路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/api/v1/config/providers" in routes

    def test_config_agents_route_exists(self):
        """测试 Agent 配置路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/api/v1/config/agents" in routes

    def test_config_git_route_exists(self):
        """测试 Git 配置路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/api/v1/config/git" in routes

    def test_github_issues_route_exists(self):
        """测试 GitHub Issues 路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/api/v1/github/issues" in routes

    def test_github_branches_route_exists(self):
        """测试 GitHub 分支路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/api/v1/github/branches" in routes

    def test_github_pulls_route_exists(self):
        """测试 GitHub PR 路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/api/v1/github/pulls" in routes

    def test_webhook_route_exists(self):
        """测试 Webhook 路由存在"""
        with patch('redis.asyncio.from_url') as mock_redis:
            mock_redis.return_value = AsyncMock()
            from app.gateway.main import app

            routes = [route.path for route in app.routes]
            assert "/api/v1/webhook/github" in routes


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

    def test_create_issue_request_model(self):
        """测试创建 Issue 请求模型"""
        from app.gateway.main import CreateIssueRequest

        request = CreateIssueRequest(
            title="Test Issue",
            body="Test body",
            labels=["bug"]
        )
        assert request.title == "Test Issue"
        assert request.body == "Test body"

    def test_create_branch_request_model(self):
        """测试创建分支请求模型"""
        from app.gateway.main import CreateBranchRequest

        request = CreateBranchRequest(
            branch_name="feature/test",
            base_branch="main"
        )
        assert request.branch_name == "feature/test"
        assert request.base_branch == "main"


class TestDefaultAgentEndpoints:
    """测试默认 Agent 端点"""

    def test_default_agent_endpoints_defined(self):
        """测试默认端点已定义"""
        from app.gateway.main import DEFAULT_AGENT_ENDPOINTS

        assert "architect" in DEFAULT_AGENT_ENDPOINTS
        assert "backend" in DEFAULT_AGENT_ENDPOINTS
        assert "frontend" in DEFAULT_AGENT_ENDPOINTS
        assert "tester" in DEFAULT_AGENT_ENDPOINTS