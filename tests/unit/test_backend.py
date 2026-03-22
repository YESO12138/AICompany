"""
Tests for Backend Agent
"""
import pytest
import os
import sys
import json
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.agent.backend import BackendAgent
from app.agent.base import TaskRequest


class TestBackendAgentInit:
    """测试后端 Agent 初始化"""

    def test_agent_role(self):
        """测试 Agent 角色"""
        agent = BackendAgent()
        assert agent.role == "backend"

    def test_agent_port(self):
        """测试 Agent 端口"""
        agent = BackendAgent()
        assert agent.port == 8002


class TestBuildSystemPrompt:
    """测试系统提示构建"""

    def test_system_prompt_not_empty(self):
        """测试系统提示不为空"""
        agent = BackendAgent()
        prompt = agent._build_system_prompt()
        assert len(prompt) > 50

    def test_system_prompt_contains_backend(self):
        """测试系统提示包含后端相关内容"""
        agent = BackendAgent()
        prompt = agent._build_system_prompt()
        assert "后端" in prompt or "backend" in prompt.lower()

    def test_system_prompt_mentions_code(self):
        """测试系统提示提及代码"""
        agent = BackendAgent()
        prompt = agent._build_system_prompt()
        assert "代码" in prompt or "code" in prompt.lower()


class TestFormatSkills:
    """测试技能格式化"""

    def test_format_skills_empty(self):
        """测试空技能"""
        agent = BackendAgent()
        agent.skills = {}
        result = agent._format_skills()
        assert result == "无特定技能"

    def test_format_skills_with_skills(self):
        """测试有技能"""
        agent = BackendAgent()
        agent.skills = {"api_design": {}, "database": {}}
        result = agent._format_skills()
        assert "api_design" in result
        assert "database" in result


class TestExtractCodeBlocks:
    """测试代码块提取"""

    def test_extract_single_code_block(self):
        """测试提取单个代码块"""
        agent = BackendAgent()
        response = """
```python
def hello():
    return "Hello"
```
"""
        files = agent._extract_code_blocks(response)
        assert len(files) == 1
        assert files[0]["language"] == "python"
        assert "def hello" in files[0]["code"]

    def test_extract_multiple_code_blocks(self):
        """测试提取多个代码块"""
        agent = BackendAgent()
        response = """
```python
def func1():
    pass
```

```javascript
function func2() {
    return true;
}
```
"""
        files = agent._extract_code_blocks(response)
        assert len(files) == 2
        languages = [f["language"] for f in files]
        assert "python" in languages
        assert "javascript" in languages

    def test_extract_code_without_language(self):
        """测试提取没有语言标记的代码块"""
        agent = BackendAgent()
        response = """
```
some code here
```
"""
        files = agent._extract_code_blocks(response)
        assert len(files) == 1
        assert files[0]["language"] == "python"  # 默认语言

    def test_extract_code_with_filename_comment(self):
        """测试从注释提取文件名"""
        agent = BackendAgent()
        response = """
```python
# main.py
def main():
    pass
```
"""
        files = agent._extract_code_blocks(response)
        assert len(files) == 1
        assert "main.py" in files[0]["filename"]

    def test_empty_response(self):
        """测试空响应"""
        agent = BackendAgent()
        files = agent._extract_code_blocks("")
        assert files == []


class TestExtractSummary:
    """测试摘要提取"""

    def test_extract_summary_simple(self):
        """测试简单摘要提取"""
        agent = BackendAgent()
        response = """
这是一个测试摘要。

```python
code here
```

更多描述。
"""
        summary = agent._extract_summary(response)
        assert "测试摘要" in summary

    def test_extract_summary_excludes_code(self):
        """测试摘要不包含代码"""
        agent = BackendAgent()
        response = """
摘要内容。

```python
def code():
    pass
```

其他内容。
"""
        summary = agent._extract_summary(response)
        assert "def code" not in summary

    def test_empty_response(self):
        """测试空响应"""
        agent = BackendAgent()
        summary = agent._extract_summary("")
        assert summary == ""


class TestExtractTDDProcess:
    """测试 TDD 过程提取"""

    def test_extract_red_phase(self):
        """测试提取 Red 阶段"""
        agent = BackendAgent()
        response = """
## Red Phase
- 编写失败测试
- 定义接口
"""
        process = agent._extract_tdd_process(response)
        assert "red_phase" in process
        assert len(process["red_phase"]) > 0

    def test_extract_green_phase(self):
        """测试提取 Green 阶段"""
        agent = BackendAgent()
        response = """
## Green Phase
- 实现最小代码
- 通过测试
"""
        process = agent._extract_tdd_process(response)
        assert "green_phase" in process

    def test_extract_refactor_phase(self):
        """测试提取 Refactor 阶段"""
        agent = BackendAgent()
        response = """
## Refactor Phase
- 重构代码
- 优化性能
"""
        process = agent._extract_tdd_process(response)
        assert "refactor_phase" in process

    def test_empty_response(self):
        """测试空响应"""
        agent = BackendAgent()
        process = agent._extract_tdd_process("")
        assert process["red_phase"] == []
        assert process["green_phase"] == []
        assert process["refactor_phase"] == []


class TestExtractSyncSignals:
    """测试同步信号提取"""

    def test_extract_be_logic_ready(self):
        """测试提取 BE_LOGIC_READY 信号"""
        agent = BackendAgent()
        response = "开发完成，BE_LOGIC_READY"
        signals = agent._extract_sync_signals(response)
        assert "Sync: BE_LOGIC_READY" in signals

    def test_extract_task_complete_signal(self):
        """测试提取任务完成信号"""
        agent = BackendAgent()
        response = "任务完成，代码已提交"
        signals = agent._extract_sync_signals(response)
        assert "Sync: BE_LOGIC_READY" in signals

    def test_extract_schema_revision_request(self):
        """测试提取 Schema 修订请求"""
        agent = BackendAgent()
        response = "发现 Schema 冲突，需要调整"
        signals = agent._extract_sync_signals(response)
        assert "Request: SCHEMA_REVISION" in signals

    def test_no_signals(self):
        """测试无信号"""
        agent = BackendAgent()
        response = "普通开发内容"
        signals = agent._extract_sync_signals(response)
        assert signals == []

    def test_multiple_signals(self):
        """测试多个信号"""
        agent = BackendAgent()
        response = "任务完成，BE_LOGIC_READY，发现 Schema 冲突"
        signals = agent._extract_sync_signals(response)
        assert len(signals) >= 2


class TestExecuteTask:
    """测试任务执行"""

    @pytest.mark.asyncio
    async def test_execute_task_returns_result(self):
        """测试任务执行返回结果"""
        agent = BackendAgent()

        # Mock LLM 调用
        agent.call_llm_with_retry = AsyncMock(return_value="测试响应")

        task = TaskRequest(
            task_id="test-123",
            title="Test Task",
            description="Test description"
        )

        result = await agent.execute_task(task)

        assert "implementation" in result
        assert "files" in result
        assert "summary" in result

    @pytest.mark.asyncio
    async def test_execute_task_with_context(self):
        """测试带上下文的任务执行"""
        agent = BackendAgent()
        agent.call_llm_with_retry = AsyncMock(return_value="测试响应")

        task = TaskRequest(
            task_id="test-123",
            title="Test Task",
            description="Test description",
            context={"requirement_id": "req-456"}
        )

        result = await agent.execute_task(task)

        assert result is not None


class TestGetGitHubService:
    """测试 GitHub 服务获取"""

    @pytest.mark.asyncio
    async def test_get_github_service_no_redis(self):
        """测试没有 Redis 时的处理"""
        agent = BackendAgent()
        agent.redis = None

        service = await agent._get_github_service()
        assert service is None

    @pytest.mark.asyncio
    async def test_get_github_service_no_config(self):
        """测试没有配置时的处理"""
        agent = BackendAgent()
        agent.redis = AsyncMock()
        agent.redis.hget = AsyncMock(return_value=None)

        service = await agent._get_github_service()
        assert service is None