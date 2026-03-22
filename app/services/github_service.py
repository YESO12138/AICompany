"""
GitHub API Service - 封装 GitHub API 调用
支持 Issue、Project、Branch、Pull Request 等操作
"""
import httpx
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class IssueState(str, Enum):
    OPEN = "open"
    CLOSED = "closed"


@dataclass
class GitHubConfig:
    """GitHub 配置"""
    token: str
    repository: str  # format: "owner/repo"
    project_id: Optional[str] = None

    @property
    def owner(self) -> str:
        return self.repository.split("/")[0] if "/" in self.repository else ""

    @property
    def repo(self) -> str:
        return self.repository.split("/")[1] if "/" in self.repository else ""


class GitHubService:
    """GitHub API 服务"""

    REST_API_BASE = "https://api.github.com"
    GRAPHQL_API = "https://api.github.com/graphql"

    def __init__(self, config: GitHubConfig):
        self.config = config
        self.headers = {
            "Authorization": f"bearer {config.token}",
            "Accept": "application/vnd.github.v3+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }

    # ==================== Issue Operations ====================

    async def create_issue(
        self,
        title: str,
        body: str,
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None,
        milestone: Optional[int] = None
    ) -> Dict[str, Any]:
        """创建 Issue"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/issues"

        data = {
            "title": title,
            "body": body,
        }

        if labels:
            data["labels"] = labels
        if assignees:
            data["assignees"] = assignees
        if milestone:
            data["milestone"] = milestone

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=self.headers, json=data)

            if response.status_code == 201:
                result = response.json()
                logger.info(f"Created issue #{result['number']}: {title}")
                return {
                    "success": True,
                    "issue_number": result["number"],
                    "issue_id": result["id"],
                    "html_url": result["html_url"],
                    "data": result
                }
            else:
                logger.error(f"Failed to create issue: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}",
                    "details": response.text
                }

    async def update_issue(
        self,
        issue_number: int,
        title: Optional[str] = None,
        body: Optional[str] = None,
        state: Optional[IssueState] = None,
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """更新 Issue"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/issues/{issue_number}"

        data = {}
        if title:
            data["title"] = title
        if body:
            data["body"] = body
        if state:
            data["state"] = state.value
        if labels:
            data["labels"] = labels
        if assignees:
            data["assignees"] = assignees

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.patch(url, headers=self.headers, json=data)

            if response.status_code == 200:
                result = response.json()
                logger.info(f"Updated issue #{issue_number}")
                return {
                    "success": True,
                    "issue_number": result["number"],
                    "data": result
                }
            else:
                logger.error(f"Failed to update issue: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}",
                    "details": response.text
                }

    async def close_issue(self, issue_number: int, comment: Optional[str] = None) -> Dict[str, Any]:
        """关闭 Issue"""
        if comment:
            await self.add_issue_comment(issue_number, comment)

        return await self.update_issue(issue_number, state=IssueState.CLOSED)

    async def add_issue_comment(self, issue_number: int, body: str) -> Dict[str, Any]:
        """添加 Issue 评论"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/issues/{issue_number}/comments"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=self.headers, json={"body": body})

            if response.status_code == 201:
                result = response.json()
                logger.info(f"Added comment to issue #{issue_number}")
                return {
                    "success": True,
                    "comment_id": result["id"],
                    "data": result
                }
            else:
                logger.error(f"Failed to add comment: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    async def get_issue(self, issue_number: int) -> Dict[str, Any]:
        """获取 Issue 详情"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/issues/{issue_number}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.headers)

            if response.status_code == 200:
                return {
                    "success": True,
                    "data": response.json()
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    # ==================== Branch Operations ====================

    async def create_branch(
        self,
        branch_name: str,
        base_branch: str = "main"
    ) -> Dict[str, Any]:
        """创建分支"""
        # 首先获取 base 分支的 SHA
        ref_url = f"{self.REST_API_BASE}/repos/{self.config.repository}/git/ref/heads/{base_branch}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            ref_response = await client.get(ref_url, headers=self.headers)

            if ref_response.status_code != 200:
                return {
                    "success": False,
                    "error": f"Failed to get base branch ref: {ref_response.status_code}"
                }

            base_sha = ref_response.json()["object"]["sha"]

            # 创建新分支
            create_url = f"{self.REST_API_BASE}/repos/{self.config.repository}/git/refs"
            create_data = {
                "ref": f"refs/heads/{branch_name}",
                "sha": base_sha
            }

            response = await client.post(create_url, headers=self.headers, json=create_data)

            if response.status_code == 201:
                result = response.json()
                logger.info(f"Created branch: {branch_name}")
                return {
                    "success": True,
                    "branch_name": branch_name,
                    "sha": base_sha,
                    "data": result
                }
            elif response.status_code == 422:
                # Branch already exists
                logger.warning(f"Branch already exists: {branch_name}")
                return {
                    "success": True,
                    "branch_name": branch_name,
                    "already_exists": True
                }
            else:
                logger.error(f"Failed to create branch: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    async def get_branch(self, branch_name: str) -> Dict[str, Any]:
        """获取分支信息"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/branches/{branch_name}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.headers)

            if response.status_code == 200:
                return {
                    "success": True,
                    "data": response.json()
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    async def delete_branch(self, branch_name: str) -> Dict[str, Any]:
        """删除分支"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/git/refs/heads/{branch_name}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.delete(url, headers=self.headers)

            if response.status_code == 204:
                logger.info(f"Deleted branch: {branch_name}")
                return {"success": True}
            else:
                logger.error(f"Failed to delete branch: {response.status_code}")
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    # ==================== Pull Request Operations ====================

    async def create_pull_request(
        self,
        title: str,
        head: str,  # source branch
        base: str = "main",  # target branch
        body: Optional[str] = None,
        draft: bool = False
    ) -> Dict[str, Any]:
        """创建 Pull Request"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/pulls"

        data = {
            "title": title,
            "head": head,
            "base": base,
            "draft": draft
        }

        if body:
            data["body"] = body

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=self.headers, json=data)

            if response.status_code == 201:
                result = response.json()
                logger.info(f"Created PR #{result['number']}: {title}")
                return {
                    "success": True,
                    "pr_number": result["number"],
                    "pr_id": result["id"],
                    "html_url": result["html_url"],
                    "data": result
                }
            else:
                logger.error(f"Failed to create PR: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}",
                    "details": response.text
                }

    async def merge_pull_request(
        self,
        pr_number: int,
        commit_title: Optional[str] = None,
        commit_message: Optional[str] = None,
        merge_method: str = "squash"  # merge, squash, rebase
    ) -> Dict[str, Any]:
        """合并 Pull Request"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/pulls/{pr_number}/merge"

        data = {"merge_method": merge_method}
        if commit_title:
            data["commit_title"] = commit_title
        if commit_message:
            data["commit_message"] = commit_message

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.put(url, headers=self.headers, json=data)

            if response.status_code == 200:
                result = response.json()
                logger.info(f"Merged PR #{pr_number}")
                return {
                    "success": True,
                    "merged": result.get("merged", False),
                    "sha": result.get("sha"),
                    "message": result.get("message"),
                    "data": result
                }
            elif response.status_code == 405:
                # Not mergeable
                return {
                    "success": False,
                    "error": "Pull request is not mergeable",
                    "data": response.json()
                }
            elif response.status_code == 409:
                # Conflict
                return {
                    "success": False,
                    "error": "Merge conflict",
                    "data": response.json()
                }
            else:
                logger.error(f"Failed to merge PR: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    async def get_pull_request(self, pr_number: int) -> Dict[str, Any]:
        """获取 Pull Request 详情"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/pulls/{pr_number}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.headers)

            if response.status_code == 200:
                return {
                    "success": True,
                    "data": response.json()
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    async def create_pull_request_review(
        self,
        pr_number: int,
        body: str,
        event: str = "APPROVE"  # APPROVE, REQUEST_CHANGES, COMMENT
    ) -> Dict[str, Any]:
        """创建 PR Review"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/pulls/{pr_number}/reviews"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                url,
                headers=self.headers,
                json={"body": body, "event": event}
            )

            if response.status_code == 200:
                return {
                    "success": True,
                    "data": response.json()
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    # ==================== Project Operations (GraphQL) ====================

    async def get_project_columns(self, project_id: str) -> Dict[str, Any]:
        """获取 Project 的所有列（字段）"""
        query = """
        query($projectId: ID!) {
            node(id: $projectId) {
                ... on ProjectV2 {
                    fields(first: 20) {
                        nodes {
                            ... on ProjectV2Field {
                                id
                                name
                                dataType
                            }
                            ... on ProjectV2SingleSelectField {
                                id
                                name
                                options {
                                    id
                                    name
                                }
                            }
                        }
                    }
                }
            }
        }
        """

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.GRAPHQL_API,
                headers=self.headers,
                json={"query": query, "variables": {"projectId": project_id}}
            )

            if response.status_code == 200:
                result = response.json()
                fields = result.get("data", {}).get("node", {}).get("fields", {}).get("nodes", [])
                return {
                    "success": True,
                    "fields": fields
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub GraphQL API error: {response.status_code}"
                }

    async def add_issue_to_project(
        self,
        project_id: str,
        issue_id: str
    ) -> Dict[str, Any]:
        """将 Issue 添加到 Project"""
        query = """
        mutation($projectId: ID!, $contentId: ID!) {
            addProjectV2ItemById(input: {projectId: $projectId, contentId: $contentId}) {
                item {
                    id
                }
            }
        }
        """

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.GRAPHQL_API,
                headers=self.headers,
                json={
                    "query": query,
                    "variables": {"projectId": project_id, "contentId": issue_id}
                }
            )

            if response.status_code == 200:
                result = response.json()
                item_id = result.get("data", {}).get("addProjectV2ItemById", {}).get("item", {}).get("id")
                if item_id:
                    logger.info(f"Added issue to project, item_id: {item_id}")
                    return {
                        "success": True,
                        "item_id": item_id
                    }

            logger.error(f"Failed to add issue to project: {response.text}")
            return {
                "success": False,
                "error": "Failed to add issue to project"
            }

    async def update_project_item_field(
        self,
        project_id: str,
        item_id: str,
        field_id: str,
        value: Any
    ) -> Dict[str, Any]:
        """更新 Project Item 的字段值"""
        query = """
        mutation($projectId: ID!, $itemId: ID!, $fieldId: ID!, $value: ProjectV2FieldValue!) {
            updateProjectV2ItemFieldValue(input: {
                projectId: $projectId,
                itemId: $itemId,
                fieldId: $fieldId,
                value: $value
            }) {
                projectV2Item {
                    id
                }
            }
        }
        """

        variables = {
            "projectId": project_id,
            "itemId": item_id,
            "fieldId": field_id,
            "value": value
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.GRAPHQL_API,
                headers=self.headers,
                json={"query": query, "variables": variables}
            )

            if response.status_code == 200:
                result = response.json()
                if "errors" in result:
                    return {
                        "success": False,
                        "error": result["errors"][0]["message"] if result["errors"] else "Unknown error"
                    }
                return {
                    "success": True,
                    "data": result.get("data", {})
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    async def get_project_items(self, project_id: str, limit: int = 100) -> Dict[str, Any]:
        """获取 Project 中的所有 Items"""
        query = """
        query($projectId: ID!, $first: Int!) {
            node(id: $projectId) {
                ... on ProjectV2 {
                    items(first: $first) {
                        nodes {
                            id
                            content {
                                ... on Issue {
                                    number
                                    title
                                    state
                                    url
                                }
                            }
                            fieldValueByName(name: "Status") {
                                ... on ProjectV2ItemFieldSingleSelectValue {
                                    name
                                }
                            }
                        }
                    }
                }
            }
        }
        """

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.GRAPHQL_API,
                headers=self.headers,
                json={"query": query, "variables": {"projectId": project_id, "first": limit}}
            )

            if response.status_code == 200:
                result = response.json()
                items = result.get("data", {}).get("node", {}).get("items", {}).get("nodes", [])
                return {
                    "success": True,
                    "items": items
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    # ==================== Utility Methods ====================

    async def get_repository_info(self) -> Dict[str, Any]:
        """获取仓库信息"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.headers)

            if response.status_code == 200:
                return {
                    "success": True,
                    "data": response.json()
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    async def list_workflows(self) -> Dict[str, Any]:
        """列出 GitHub Actions workflows"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/actions/workflows"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.headers)

            if response.status_code == 200:
                return {
                    "success": True,
                    "data": response.json()
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    @staticmethod
    def generate_branch_name(prefix: str, issue_number: int, title: str) -> str:
        """生成分支名称"""
        # 简化标题，移除特殊字符
        import re
        safe_title = re.sub(r'[^a-zA-Z0-9\u4e00-\u9fa5]', '-', title)
        safe_title = re.sub(r'-+', '-', safe_title).strip('-')[:50]
        return f"{prefix}/{issue_number}-{safe_title}"

    # ==================== File Operations ====================

    async def get_file_content(
        self,
        path: str,
        branch: str = "main"
    ) -> Dict[str, Any]:
        """获取文件内容"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/contents/{path}?ref={branch}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.headers)

            if response.status_code == 200:
                result = response.json()
                import base64
                content = base64.b64decode(result["content"]).decode("utf-8") if result.get("encoding") == "base64" else result.get("content", "")
                return {
                    "success": True,
                    "content": content,
                    "sha": result.get("sha"),
                    "path": path,
                    "data": result
                }
            elif response.status_code == 404:
                return {
                    "success": False,
                    "error": "File not found",
                    "not_found": True
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    async def create_or_update_file(
        self,
        path: str,
        content: str,
        message: str,
        branch: str = "main",
        sha: Optional[str] = None
    ) -> Dict[str, Any]:
        """创建或更新文件"""
        import base64
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/contents/{path}"

        encoded_content = base64.b64encode(content.encode("utf-8")).decode("utf-8")

        data = {
            "message": message,
            "content": encoded_content,
            "branch": branch
        }

        if sha:
            data["sha"] = sha  # 更新现有文件需要提供 sha

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.put(url, headers=self.headers, json=data)

            if response.status_code in [200, 201]:
                result = response.json()
                logger.info(f"Created/updated file: {path}")
                return {
                    "success": True,
                    "path": path,
                    "sha": result.get("content", {}).get("sha"),
                    "commit": result.get("commit", {}),
                    "data": result
                }
            else:
                logger.error(f"Failed to create/update file: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}",
                    "details": response.text
                }

    async def create_file(
        self,
        path: str,
        content: str,
        message: str,
        branch: str = "main"
    ) -> Dict[str, Any]:
        """创建新文件"""
        return await self.create_or_update_file(path, content, message, branch, sha=None)

    async def update_file(
        self,
        path: str,
        content: str,
        message: str,
        sha: str,
        branch: str = "main"
    ) -> Dict[str, Any]:
        """更新现有文件"""
        return await self.create_or_update_file(path, content, message, branch, sha=sha)

    async def delete_file(
        self,
        path: str,
        message: str,
        sha: str,
        branch: str = "main"
    ) -> Dict[str, Any]:
        """删除文件"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/contents/{path}"

        data = {
            "message": message,
            "sha": sha,
            "branch": branch
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.delete(url, headers=self.headers, json=data)

            if response.status_code == 200:
                logger.info(f"Deleted file: {path}")
                return {
                    "success": True,
                    "commit": response.json().get("commit", {})
                }
            else:
                logger.error(f"Failed to delete file: {response.status_code}")
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}"
                }

    async def list_directory(
        self,
        path: str = "",
        branch: str = "main"
    ) -> Dict[str, Any]:
        """列出目录内容"""
        url = f"{self.REST_API_BASE}/repos/{self.config.repository}/contents/{path}?ref={branch}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.headers)

            if response.status_code == 200:
                items = response.json()
                return {
                    "success": True,
                    "items": items,
                    "files": [i for i in items if i.get("type") == "file"],
                    "directories": [i for i in items if i.get("type") == "dir"]
                }
            elif response.status_code == 404:
                return {
                    "success": False,
                    "error": "Directory not found",
                    "not_found": True,
                    "items": [],
                    "files": [],
                    "directories": []
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}",
                    "items": [],
                    "files": [],
                    "directories": []
                }

    async def check_repository_empty(self) -> Dict[str, Any]:
        """检查仓库是否为空（没有任何文件）"""
        result = await self.list_directory("")

        if result.get("not_found"):
            return {
                "is_empty": True,
                "reason": "Repository has no files"
            }

        files = result.get("files", [])
        dirs = result.get("directories", [])

        # 过滤掉 README.md 和 .gitignore 等初始化文件
        meaningful_files = [f for f in files if f["name"] not in ["README.md", ".gitignore", "LICENSE", ".gitattributes"]]
        meaningful_dirs = [d for d in dirs if d["name"] not in [".github", ".git"]]

        is_empty = len(meaningful_files) == 0 and len(meaningful_dirs) == 0

        return {
            "is_empty": is_empty,
            "total_files": len(files),
            "total_dirs": len(dirs),
            "meaningful_files": len(meaningful_files),
            "meaningful_dirs": len(meaningful_dirs),
            "files": [f["name"] for f in files],
            "directories": [d["name"] for d in dirs]
        }

    async def batch_create_files(
        self,
        files: Dict[str, str],  # {path: content}
        commit_message: str,
        branch: str = "main"
    ) -> Dict[str, Any]:
        """批量创建文件（逐个创建，确保可靠性）"""
        results = []
        success_count = 0
        failed_files = []

        for path, content in files.items():
            result = await self.create_file(path, content, commit_message, branch)
            results.append({
                "path": path,
                "success": result.get("success", False)
            })

            if result.get("success"):
                success_count += 1
            else:
                failed_files.append(path)

        return {
            "success": success_count == len(files),
            "total": len(files),
            "success_count": success_count,
            "failed_count": len(failed_files),
            "failed_files": failed_files,
            "results": results
        }