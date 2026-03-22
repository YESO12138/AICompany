"""
后端开发 Agent - API 和业务逻辑实现
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from app.agent.base import AgentBase, TaskRequest
from typing import Dict, Any, List, Optional
import json
import re
import logging

logger = logging.getLogger(__name__)

class BackendAgent(AgentBase):
    """后端开发 Agent"""

    def __init__(self):
        super().__init__(role="backend")

    async def execute_task(self, task: TaskRequest) -> Dict[str, Any]:
        """执行后端开发任务"""
        # 获取 GitHub 服务
        gh_service = await self._get_github_service()

        # 创建任务分支
        branch_name = None
        if gh_service:
            try:
                # 获取任务信息用于创建分支名
                req_id = task.context.get("requirement_id", "unknown") if task.context else "unknown"
                task_title_safe = re.sub(r'[^a-zA-Z0-9_-]', '-', task.title[:30]).lower()
                branch_name = f"backend/{req_id}-{task_title_safe}"

                # 创建分支
                branch_result = await gh_service.create_branch(branch_name)
                if branch_result.get("success"):
                    self.log("info", f"📁 创建分支: {branch_name}")
                else:
                    self.log("warning", f"分支创建失败: {branch_result.get('error')}")
                    branch_name = None
            except Exception as e:
                self.log("warning", f"创建分支失败: {e}")
                branch_name = None

        # 构建系统提示（精简版）
        system_prompt = self._build_system_prompt()

        # 提取任务描述的关键部分（避免发送过长的架构分析）
        desc_lines = task.description.split('\n') if task.description else []
        # 只取前20行或遇到"架构师分析"之前的内容
        brief_desc = []
        for line in desc_lines[:30]:
            if '架构师分析' in line or '## 1. MODELING' in line:
                break
            brief_desc.append(line)
        brief_desc_text = '\n'.join(brief_desc[:10]) if brief_desc else task.description[:500] if task.description else '无'

        # 构建精简的用户消息
        user_message = f"""任务: {task.title}

{brief_desc_text}

请实现此任务，输出格式：
1. 文件路径和代码
2. 简要说明
"""

        # 调用 LLM（带重试）
        response = await self.call_llm_with_retry([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ])

        # 提取代码文件
        files = self._extract_code_blocks(response)

        # 提交代码到 GitHub
        pr_url = None
        if gh_service and branch_name and files:
            try:
                # 批量创建文件
                files_to_create = []
                for f in files:
                    file_path = f.get("filename", f"backend/{f.get('language', 'py')}/module.py")
                    files_to_create.append({
                        "path": file_path,
                        "content": f.get("code", "")
                    })

                if files_to_create:
                    commit_result = await gh_service.batch_create_files(
                        files=files_to_create,
                        branch=branch_name,
                        commit_message=f"feat(backend): {task.title}"
                    )

                    if commit_result.get("success"):
                        self.log("info", f"✅ 已提交 {len(files_to_create)} 个文件到 {branch_name}")

                        # 创建 PR
                        pr_result = await gh_service.create_pull_request(
                            title=f"[Backend] {task.title}",
                            body=f"## 任务\n{task.title}\n\n## 实现\n{self._extract_summary(response)}",
                            head=branch_name,
                            base="main"
                        )

                        if pr_result.get("success"):
                            pr_url = pr_result.get("html_url")
                            self.log("info", f"🔀 创建 PR: {pr_url}")
                        else:
                            self.log("warning", f"PR 创建失败: {pr_result.get('error')}")
                    else:
                        self.log("warning", f"文件提交失败: {commit_result.get('error')}")
            except Exception as e:
                self.log("error", f"Git 操作失败: {e}")

        return {
            "implementation": response,
            "files": files,
            "summary": self._extract_summary(response),
            "tdd_process": self._extract_tdd_process(response),
            "sync_signals": self._extract_sync_signals(response),
            "branch": branch_name,
            "pr_url": pr_url
        }

    async def _get_github_service(self):
        """获取 GitHub 服务实例"""
        if not self.redis:
            return None

        try:
            git_token = await self.redis.hget("config:git", "token")
            git_repo = await self.redis.hget("config:git", "repository")

            if git_token and git_repo:
                from app.services.github_service import GitHubService, GitHubConfig
                config = GitHubConfig(token=git_token, repository=git_repo)
                return GitHubService(config)
        except Exception as e:
            self.log("warning", f"获取 GitHub 配置失败: {e}")

        return None

    def _build_system_prompt(self) -> str:
        """构建精简的系统提示"""
        return """你是后端开发专家。请实现任务要求的代码。

输出格式：
1. 文件路径
2. 代码内容（用 ``` 包裹）
3. 简要说明

要求：
- 代码简洁、可运行
- 遵循 Python 最佳实践
- 包含必要的错误处理"""

    def _format_skills(self) -> str:
        """格式化技能"""
        if not self.skills:
            return "无特定技能"
        return "\n".join([f"- {name}" for name in self.skills.keys()])

    def _extract_code_blocks(self, response: str) -> List[Dict[str, str]]:
        """提取代码块"""
        pattern = r'```(\w+)?\n(.*?)```'
        matches = re.findall(pattern, response, re.DOTALL)

        files = []
        for i, (lang, code) in enumerate(matches):
            # 尝试从注释中提取文件名
            filename = f"file_{i+1}"
            first_line = code.strip().split('\n')[0]
            if first_line.startswith('# ') and '.' in first_line:
                filename = first_line[2:].strip()

            files.append({
                "language": lang or "python",
                "filename": filename,
                "code": code.strip()
            })
        return files

    def _extract_summary(self, response: str) -> str:
        """提取摘要"""
        # 获取第一段非代码内容
        lines = response.split('\n')
        summary_lines = []
        in_code_block = False

        for line in lines:
            if line.startswith('```'):
                in_code_block = not in_code_block
                continue
            if not in_code_block and line.strip():
                summary_lines.append(line)

        return '\n'.join(summary_lines[:10])

    def _extract_tdd_process(self, response: str) -> Dict[str, Any]:
        """提取 TDD 过程记录"""
        process = {
            "red_phase": [],
            "green_phase": [],
            "refactor_phase": []
        }

        lines = response.split('\n')
        current_phase = None

        for line in lines:
            line_lower = line.lower()

            # 检测当前阶段
            if "red" in line_lower and ("phase" in line_lower or "测试" in line or "test" in line_lower):
                current_phase = "red_phase"
            elif "green" in line_lower and ("phase" in line_lower or "实现" in line or "implement" in line_lower):
                current_phase = "green_phase"
            elif "refactor" in line_lower and ("phase" in line_lower or "重构" in line or "优化" in line):
                current_phase = "refactor_phase"

            # 提取内容
            if current_phase and line.strip().startswith("- "):
                value = line.strip()[2:].strip()
                if len(value) > 5:
                    process[current_phase].append(value)

        return process

    def _extract_sync_signals(self, response: str) -> List[str]:
        """提取同步信号"""
        signals = []

        # 检测完成信号
        if "BE_LOGIC_READY" in response or "任务完成" in response or "测试通过" in response:
            signals.append("Sync: BE_LOGIC_READY")

        # 检测请求信号
        if "SCHEMA_REVISION" in response or "Schema 冲突" in response or "契约需要调整" in response:
            signals.append("Request: SCHEMA_REVISION")

        return signals

    @staticmethod
    def run():
        """运行后端开发 Agent"""
        agent = BackendAgent()
        import asyncio
        asyncio.run(agent.start())

# 模块级 app 实例，供 uvicorn 使用
_agent_instance = BackendAgent()
app = _agent_instance.app

if __name__ == "__main__":
    BackendAgent.run()