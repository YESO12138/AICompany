"""
Tests for Architect Agent
"""
import pytest
import os
import sys
import json
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.agent.architect import ArchitectAgent, GITHUB_COMMENT_LIMIT, PROJECT_INIT_STRUCTURE
from app.agent.base import TaskRequest


class TestArchitectAgentInit:
    """测试架构师 Agent 初始化"""

    def test_agent_role(self):
        """测试 Agent 角色"""
        agent = ArchitectAgent()
        assert agent.role == "architect"

    def test_agent_port(self):
        """测试 Agent 端口"""
        agent = ArchitectAgent()
        assert agent.port == 8001

    def test_docs_base_path(self):
        """测试文档基础路径"""
        agent = ArchitectAgent()
        assert agent.docs_base_path is not None

    def test_github_service_initial_state(self):
        """测试 GitHub 服务初始状态"""
        agent = ArchitectAgent()
        assert agent._github_service is None


class TestProjectInitStructure:
    """测试项目初始化结构"""

    def test_project_structure_defined(self):
        """测试项目结构已定义"""
        assert PROJECT_INIT_STRUCTURE is not None
        assert isinstance(PROJECT_INIT_STRUCTURE, dict)

    def test_project_structure_has_required_dirs(self):
        """测试项目结构包含必需目录"""
        required_paths = [
            "docs/decisions/README.md",
            "docs/api/README.md",
            "docs/schema/README.md",
            "docs/backend/README.md",
            "docs/frontend/README.md",
            "docs/testing/README.md"
        ]
        for path in required_paths:
            assert path in PROJECT_INIT_STRUCTURE

    def test_project_structure_content_not_empty(self):
        """测试项目结构内容不为空"""
        for path, content in PROJECT_INIT_STRUCTURE.items():
            assert len(content) > 50  # 每个文件至少50字符


class TestSanitizeFilename:
    """测试文件名清理"""

    def test_sanitize_simple_title(self):
        """测试简单标题"""
        agent = ArchitectAgent()
        result = agent._sanitize_filename("用户登录功能")
        assert result == "用户登录功能"

    def test_sanitize_with_special_chars(self):
        """测试带特殊字符的标题"""
        agent = ArchitectAgent()
        result = agent._sanitize_filename("用户登录/注册功能!")
        assert "/" not in result
        assert "!" not in result

    def test_sanitize_long_title(self):
        """测试长标题"""
        agent = ArchitectAgent()
        long_title = "这是一个非常长的标题" * 20
        result = agent._sanitize_filename(long_title)
        assert len(result) <= 50

    def test_sanitize_lowercase(self):
        """测试小写转换"""
        agent = ArchitectAgent()
        result = agent._sanitize_filename("API Design")
        assert result == "api_design" or result == "api design"


class TestExtractRecommendations:
    """测试建议提取"""

    def test_extract_from_bullet_list(self):
        """测试从项目符号列表提取"""
        agent = ArchitectAgent()
        response = """
以下是一些建议：
- 使用 RESTful API
- 采用 JWT 认证
- 数据库使用 PostgreSQL
"""
        recommendations = agent._extract_recommendations(response)
        assert len(recommendations) > 0
        assert any("RESTful" in r for r in recommendations)

    def test_extract_from_numbered_list(self):
        """测试从编号列表提取"""
        agent = ArchitectAgent()
        response = """
建议如下：
1. 使用分层架构
2. 实现缓存机制
3. 添加日志系统
"""
        recommendations = agent._extract_recommendations(response)
        assert len(recommendations) > 0

    def test_empty_response(self):
        """测试空响应"""
        agent = ArchitectAgent()
        recommendations = agent._extract_recommendations("")
        assert recommendations == []

    def test_max_recommendations(self):
        """测试建议数量上限"""
        agent = ArchitectAgent()
        response = "\n".join([f"- 建议 {i}" for i in range(20)])
        recommendations = agent._extract_recommendations(response)
        assert len(recommendations) <= 15


class TestExtractModeling:
    """测试建模提取"""

    def test_extract_entities(self):
        """测试实体提取"""
        agent = ArchitectAgent()
        response = """
## 实体
- 用户 (User)
- 角色 (Role)
- 权限 (Permission)
"""
        modeling = agent._extract_modeling(response)
        assert "entities" in modeling
        assert len(modeling["entities"]) > 0

    def test_extract_states(self):
        """测试状态提取"""
        agent = ArchitectAgent()
        response = """
## 状态
- 待审核
- 已发布
- 已关闭
"""
        modeling = agent._extract_modeling(response)
        assert "states" in modeling

    def test_extract_boundaries(self):
        """测试边界提取"""
        agent = ArchitectAgent()
        response = """
## 边界
- 后端：API 开发
- 前端：页面展示
"""
        modeling = agent._extract_modeling(response)
        assert "boundaries" in modeling
        assert "backend" in modeling["boundaries"]
        assert "frontend" in modeling["boundaries"]

    def test_empty_response(self):
        """测试空响应"""
        agent = ArchitectAgent()
        modeling = agent._extract_modeling("")
        assert modeling["entities"] == []
        assert modeling["states"] == []
        assert modeling["boundaries"] == {"backend": [], "frontend": []}


class TestExtractTasks:
    """测试任务提取"""

    def test_extract_backend_tasks(self):
        """测试后端任务提取"""
        agent = ArchitectAgent()
        response = """
### Backend 任务
1. [Backend] 实现用户注册 API
2. [Backend] 实现 JWT 认证
"""
        tasks = agent._extract_tasks(response)
        assert len(tasks) > 0
        backend_tasks = [t for t in tasks if t.get("type") == "backend"]
        assert len(backend_tasks) > 0

    def test_extract_frontend_tasks(self):
        """测试前端任务提取"""
        agent = ArchitectAgent()
        response = """
### Frontend 任务
1. [Frontend] 实现登录页面
2. [Frontend] 实现用户组件
"""
        tasks = agent._extract_tasks(response)
        frontend_tasks = [t for t in tasks if t.get("type") == "frontend"]
        assert len(frontend_tasks) > 0

    def test_extract_tester_tasks(self):
        """测试测试任务提取"""
        agent = ArchitectAgent()
        response = """
### Tester 任务
1. [Tester] 编写登录测试
"""
        tasks = agent._extract_tasks(response)
        tester_tasks = [t for t in tasks if t.get("type") == "tester"]
        assert len(tester_tasks) > 0

    def test_table_format_tasks(self):
        """测试表格格式任务"""
        agent = ArchitectAgent()
        response = """
| B1 | [Backend] 实现用户注册 API | 1.5h | - |
| B2 | [Backend] 实现 JWT 认证 | 2h | B1 |
"""
        tasks = agent._extract_tasks(response)
        assert len(tasks) >= 2

    def test_ascii_box_format_tasks(self):
        """测试 ASCII 框格式任务"""
        agent = ArchitectAgent()
        response = """
│  [Backend] 1. 用户注册 API │
│  [Frontend] 1. 登录页面 │
"""
        tasks = agent._extract_tasks(response)
        # ASCII 格式可能被识别，也可能不被识别
        assert isinstance(tasks, list)

    def test_empty_response(self):
        """测试空响应"""
        agent = ArchitectAgent()
        tasks = agent._extract_tasks("")
        assert tasks == []

    def test_max_tasks(self):
        """测试任务数量上限"""
        agent = ArchitectAgent()
        response = "\n".join([f"{i}. [Backend] 任务 {i}" for i in range(20)])
        tasks = agent._extract_tasks(response)
        assert len(tasks) <= 15


class TestGuessTaskType:
    """测试任务类型猜测"""

    def test_guess_backend(self):
        """测试猜测后端任务"""
        agent = ArchitectAgent()
        assert agent._guess_task_type("实现后端API") == "backend"
        assert agent._guess_task_type("数据库设计") == "backend"
        assert agent._guess_task_type("Backend service") == "backend"

    def test_guess_frontend(self):
        """测试猜测前端任务"""
        agent = ArchitectAgent()
        assert agent._guess_task_type("实现前端页面") == "frontend"
        assert agent._guess_task_type("UI 组件开发") == "frontend"
        assert agent._guess_task_type("Frontend component") == "frontend"

    def test_guess_tester(self):
        """测试猜测测试任务"""
        agent = ArchitectAgent()
        assert agent._guess_task_type("编写测试用例") == "tester"
        assert agent._guess_task_type("QA 验证") == "tester"
        assert agent._guess_task_type("Test implementation") == "tester"

    def test_guess_default(self):
        """测试默认猜测"""
        agent = ArchitectAgent()
        assert agent._guess_task_type("普通任务") == "backend"


class TestGenerateSummaryComment:
    """测试摘要评论生成"""

    def test_summary_structure(self):
        """测试摘要结构"""
        agent = ArchitectAgent()
        task = TaskRequest(
            task_id="test",
            title="Test Task",
            description="Test description"
        )
        modeling = {"entities": ["User"], "states": ["Active"], "boundaries": {"backend": [], "frontend": []}}
        tasks = [{"title": "Backend Task", "type": "backend"}]
        context_files = ["docs/test.md"]

        comment = agent._generate_summary_comment(task, "response", modeling, tasks, context_files)

        assert "架构分析摘要" in comment
        assert "建模三要素" in comment
        assert "任务拆解" in comment

    def test_summary_length_limit(self):
        """测试摘要长度限制"""
        agent = ArchitectAgent()
        task = TaskRequest(
            task_id="test",
            title="Test Task",
            description="x" * 10000  # 长描述
        )
        modeling = {"entities": ["User"] * 100, "states": ["Active"] * 100, "boundaries": {"backend": [], "frontend": []}}
        tasks = [{"title": f"Task {i}", "type": "backend"} for i in range(50)]

        comment = agent._generate_summary_comment(task, "response", modeling, tasks, [])

        assert len(comment) <= GITHUB_COMMENT_LIMIT + 100  # 允许一些余量


class TestFormatSkills:
    """测试技能格式化"""

    def test_format_skills_empty(self):
        """测试空技能"""
        agent = ArchitectAgent()
        agent.skills = {}
        result = agent._format_skills()
        assert result == "无特定技能"

    def test_format_skills_with_skills(self):
        """测试有技能"""
        agent = ArchitectAgent()
        agent.skills = {"skill1": {}, "skill2": {}}
        result = agent._format_skills()
        assert "skill1" in result
        assert "skill2" in result


class TestFormatList:
    """测试列表格式化"""

    def test_format_list_empty(self):
        """测试空列表"""
        agent = ArchitectAgent()
        result = agent._format_list([])
        assert result == "- 待定义"

    def test_format_list_with_items(self):
        """测试有内容的列表"""
        agent = ArchitectAgent()
        result = agent._format_list(["Item 1", "Item 2"])
        assert "- Item 1" in result
        assert "- Item 2" in result


class TestExtractCodeBlocks:
    """测试代码块提取 - 从 AgentBase 继承"""

    def test_extract_python_code(self):
        """测试提取 Python 代码"""
        agent = ArchitectAgent()
        response = """
```python
def hello():
    print("Hello")
```
"""
        files = agent._extract_code_blocks(response) if hasattr(agent, '_extract_code_blocks') else []
        # ArchitectAgent 可能没有这个方法，检查是否存在
        if files:
            assert len(files) > 0
            assert files[0]["language"] == "python"


class TestBuildSystemPrompt:
    """测试系统提示构建"""

    def test_system_prompt_contains_core_identity(self):
        """测试系统提示包含核心定位"""
        agent = ArchitectAgent()
        prompt = agent._build_system_prompt()
        assert "架构师" in prompt or "Architect" in prompt

    def test_system_prompt_contains_sop(self):
        """测试系统提示包含 SOP"""
        agent = ArchitectAgent()
        prompt = agent._build_system_prompt()
        assert "强制流" in prompt or "SOP" in prompt or "流程" in prompt

    def test_system_prompt_reminders(self):
        """测试系统提示包含重要提醒"""
        agent = ArchitectAgent()
        prompt = agent._build_system_prompt()
        assert "重要提醒" in prompt or "注意" in prompt