"""
Tests for GitHub Service - Extended
"""
import pytest
import os
import sys
import json
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.services.github_service import GitHubService, GitHubConfig, IssueState


@pytest.fixture
def github_config():
    """GitHub 配置 fixture"""
    return GitHubConfig(
        token="test-token",
        repository="owner/repo"
    )


@pytest.fixture
def github_service(github_config):
    """GitHub 服务 fixture"""
    return GitHubService(github_config)


class TestGitHubConfig:
    """测试 GitHub 配置"""

    def test_owner_property(self):
        """测试 owner 属性"""
        config = GitHubConfig(token="test", repository="owner/repo")
        assert config.owner == "owner"

    def test_repo_property(self):
        """测试 repo 属性"""
        config = GitHubConfig(token="test", repository="owner/repo")
        assert config.repo == "repo"

    def test_invalid_repository_format(self):
        """测试无效的仓库格式"""
        config = GitHubConfig(token="test", repository="invalid")
        assert config.owner == ""
        assert config.repo == ""

    def test_project_id_optional(self):
        """测试 project_id 可选"""
        config = GitHubConfig(token="test", repository="owner/repo")
        assert config.project_id is None

        config_with_project = GitHubConfig(
            token="test",
            repository="owner/repo",
            project_id="project-123"
        )
        assert config_with_project.project_id == "project-123"


class TestGitHubServiceInit:
    """测试 GitHub 服务初始化"""

    def test_headers_setup(self, github_service):
        """测试请求头设置"""
        assert "Authorization" in github_service.headers
        assert "bearer test-token" in github_service.headers["Authorization"]

    def test_api_urls(self, github_service):
        """测试 API URL"""
        assert github_service.REST_API_BASE == "https://api.github.com"
        assert github_service.GRAPHQL_API == "https://api.github.com/graphql"

    def test_config_stored(self, github_service, github_config):
        """测试配置存储"""
        assert github_service.config == github_config


class TestIssueState:
    """测试 Issue 状态枚举"""

    def test_issue_state_values(self):
        """测试状态值"""
        assert IssueState.OPEN.value == "open"
        assert IssueState.CLOSED.value == "closed"


class TestGenerateBranchName:
    """测试分支名生成"""

    def test_generate_branch_name_simple(self):
        """测试简单分支名生成"""
        name = GitHubService.generate_branch_name("feature", 123, "Test Feature")
        assert "feature" in name
        assert "123" in name

    def test_generate_branch_name_with_special_chars(self):
        """测试带特殊字符的分支名"""
        name = GitHubService.generate_branch_name("feature", 456, "Test/Feature!")
        assert "/" not in name or name.count("/") == 1  # 只有前缀中的斜杠


class TestCreateIssue:
    """测试创建 Issue"""

    @pytest.mark.asyncio
    async def test_create_issue_success(self, github_service):
        """测试成功创建 Issue"""
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {
            "number": 123,
            "id": 456,
            "html_url": "https://github.com/owner/repo/issues/123"
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)

            result = await github_service.create_issue(
                title="Test Issue",
                body="Test body"
            )

            assert result["success"] is True
            assert result["issue_number"] == 123
            assert result["html_url"] == "https://github.com/owner/repo/issues/123"

    @pytest.mark.asyncio
    async def test_create_issue_with_labels(self, github_service):
        """测试带标签创建 Issue"""
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {
            "number": 124,
            "id": 457,
            "html_url": "https://github.com/owner/repo/issues/124"
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_post = AsyncMock(return_value=mock_response)
            mock_client.return_value.__aenter__.return_value.post = mock_post

            await github_service.create_issue(
                title="Test Issue",
                body="Test body",
                labels=["bug", "enhancement"]
            )

            # 验证请求参数包含 labels
            call_args = mock_post.call_args
            assert "labels" in call_args[1]["json"]

    @pytest.mark.asyncio
    async def test_create_issue_failure(self, github_service):
        """测试创建 Issue 失败"""
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_response.json.return_value = {
            "message": "Forbidden"
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)

            result = await github_service.create_issue(
                title="Test Issue",
                body="Test body"
            )

            assert result["success"] is False


class TestAddIssueComment:
    """测试添加 Issue 评论"""

    @pytest.mark.asyncio
    async def test_add_comment_success(self, github_service):
        """测试成功添加评论"""
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {
            "id": 789,
            "body": "Test comment"
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)

            result = await github_service.add_issue_comment(123, "Test comment")

            assert result["success"] is True

    @pytest.mark.asyncio
    async def test_add_comment_failure(self, github_service):
        """测试添加评论失败"""
        mock_response = MagicMock()
        mock_response.status_code = 404

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)

            result = await github_service.add_issue_comment(999, "Test comment")

            assert result["success"] is False


class TestCreateBranch:
    """测试创建分支"""

    @pytest.mark.asyncio
    async def test_create_branch_success(self, github_service):
        """测试成功创建分支"""
        # Mock get branch (base branch exists)
        mock_get_response = MagicMock()
        mock_get_response.status_code = 200
        mock_get_response.json.return_value = {
            "object": {"sha": "abc123"}
        }

        # Mock create ref
        mock_post_response = MagicMock()
        mock_post_response.status_code = 201

        with patch("httpx.AsyncClient") as mock_client:
            mock_get = AsyncMock(return_value=mock_get_response)
            mock_post = AsyncMock(return_value=mock_post_response)

            mock_client.return_value.__aenter__.return_value.get = mock_get
            mock_client.return_value.__aenter__.return_value.post = mock_post

            result = await github_service.create_branch("feature/test")

            assert result["success"] is True

    @pytest.mark.asyncio
    async def test_create_branch_base_not_found(self, github_service):
        """测试基准分支不存在"""
        mock_get_response = MagicMock()
        mock_get_response.status_code = 404

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_get_response)

            result = await github_service.create_branch("feature/test")

            assert result["success"] is False


class TestGetFileContent:
    """测试获取文件内容"""

    @pytest.mark.asyncio
    async def test_get_file_not_found(self, github_service):
        """测试文件不存在"""
        mock_response = MagicMock()
        mock_response.status_code = 404

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)

            result = await github_service.get_file_content("nonexistent.md")

            assert result["success"] is False

    @pytest.mark.asyncio
    async def test_get_file_success(self, github_service):
        """测试成功获取文件"""
        import base64

        content = "test file content"
        encoded_content = base64.b64encode(content.encode()).decode()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "content": encoded_content,
            "encoding": "base64",
            "sha": "abc123",
            "path": "test.md"
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)

            result = await github_service.get_file_content("test.md")

            assert result["success"] is True
            assert result["content"] == content


class TestCloseIssue:
    """测试关闭 Issue"""

    @pytest.mark.asyncio
    async def test_close_issue_success(self, github_service):
        """测试成功关闭 Issue"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "number": 123,
            "state": "closed"
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.patch = AsyncMock(return_value=mock_response)
            mock_client.return_value.__aenter__.return_value.post = AsyncMock()

            result = await github_service.close_issue(123)

            assert result["success"] is True

    @pytest.mark.asyncio
    async def test_close_issue_with_comment(self, github_service):
        """测试关闭 Issue 并添加评论"""
        mock_patch_response = MagicMock()
        mock_patch_response.status_code = 200
        mock_patch_response.json.return_value = {
            "number": 123,
            "state": "closed"
        }

        mock_post_response = MagicMock()
        mock_post_response.status_code = 201

        with patch("httpx.AsyncClient") as mock_client:
            mock_patch = AsyncMock(return_value=mock_patch_response)
            mock_post = AsyncMock(return_value=mock_post_response)

            mock_client.return_value.__aenter__.return_value.patch = mock_patch
            mock_client.return_value.__aenter__.return_value.post = mock_post

            result = await github_service.close_issue(123, "Closing comment")

            assert result["success"] is True


class TestUpdateIssue:
    """测试更新 Issue"""

    @pytest.mark.asyncio
    async def test_update_issue_state(self, github_service):
        """测试更新 Issue 状态"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "number": 123,
            "state": "closed"
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.patch = AsyncMock(return_value=mock_response)

            result = await github_service.update_issue(
                issue_number=123,
                state=IssueState.CLOSED
            )

            assert result["success"] is True

    @pytest.mark.asyncio
    async def test_update_issue_labels(self, github_service):
        """测试更新 Issue 标签"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "number": 123,
            "labels": [{"name": "bug"}, {"name": "priority"}]
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.patch = AsyncMock(return_value=mock_response)

            result = await github_service.update_issue(
                issue_number=123,
                labels=["bug", "priority"]
            )

            assert result["success"] is True


class TestDeleteBranch:
    """测试删除分支"""

    @pytest.mark.asyncio
    async def test_delete_branch_success(self, github_service):
        """测试成功删除分支"""
        mock_response = MagicMock()
        mock_response.status_code = 204

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.delete = AsyncMock(return_value=mock_response)

            result = await github_service.delete_branch("feature/test")

            assert result["success"] is True

    @pytest.mark.asyncio
    async def test_delete_branch_failure(self, github_service):
        """测试删除分支失败"""
        mock_response = MagicMock()
        mock_response.status_code = 404

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.delete = AsyncMock(return_value=mock_response)

            result = await github_service.delete_branch("nonexistent")

            assert result["success"] is False