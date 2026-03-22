"""
架构师 Agent - 系统设计和架构决策
支持文档沉淀、精简 Issue 评论、空项目初始化、Git 提交
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from app.agent.base import AgentBase, TaskRequest
from typing import Dict, Any, List, Optional
import json
from datetime import datetime
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

# GitHub Issue 评论字符限制
GITHUB_COMMENT_LIMIT = 65000  # 留一些余量

# 项目初始化目录结构
PROJECT_INIT_STRUCTURE = {
    "docs/decisions/README.md": """# 架构决策记录 (Architecture Decision Records)

此目录存放项目的架构决策记录 (ADR)。

## 命名规范
- 格式：`YYYYMMDD_topic.md`
- 示例：`20260319_auth_design.md`

## 模板
```markdown
# 架构决策记录: [标题]

## 元信息
- **日期**: YYYY-MM-DD
- **状态**: 已决策/已废弃/已替代
- **决策者**: Architect-Agent

## 背景
[描述背景和问题]

## 决策
[描述决策内容]

## 后果
[描述决策的影响]
```
""",
    "docs/api/README.md": """# API 规格文档

此目录存放项目的 API 接口契约。

## 命名规范
- 格式：`{module}.md`
- 示例：`auth.md`, `user.md`, `payment.md`

## 文档内容
- API 端点定义
- 请求/响应格式
- 错误码规范
- 版本控制策略
""",
    "docs/schema/README.md": """# 数据模型文档

此目录存放项目的数据模型定义。

## 命名规范
- 格式：`{entity}.md`
- 示例：`user.md`, `order.md`, `product.md`

## 文档内容
- 表结构设计
- 字段类型与约束
- 索引策略
- 关系定义
""",
    "docs/backend/README.md": """# 后端开发日志

此目录存放后端开发记录。

## 命名规范
- 主文件：`dev_log.md`

## 内容
- TDD 过程记录
- 契约更新说明
- Git 提交快照
""",
    "docs/frontend/README.md": """# 前端开发日志

此目录存放前端开发记录。

## 命名规范
- 主文件：`dev_log.md`

## 内容
- 组件拆解记录
- 接口集成情况
- Git 提交记录
""",
    "docs/testing/README.md": """# 测试文档

此目录存放测试相关文档。

## 文件
- `test_cases.md` - 测试用例库
- `issue_tracker.md` - 缺陷追踪记录
- `audit_log.md` - 质量审计日志
""",
    "docs/testing/test_cases.md": """# 测试用例库

## 待开发测试用例
- [ ] 待添加...

---

## 用例记录模板
```markdown
### [测试用例名称]
- **类型**: 单元测试/集成测试/E2E测试
- **场景**: [测试场景描述]
- **步骤**:
  1. [步骤1]
  2. [步骤2]
- **预期结果**: [预期结果]
```
""",
    "docs/testing/issue_tracker.md": """# 缺陷追踪记录

## 待修复缺陷
- [ ] 待添加...

---

## 缺陷记录模板
```markdown
### BUG-[编号]: [缺陷标题]
- **严重程度**: Critical/High/Medium/Low
- **状态**: Open/Fixed/Verified
- **复现步骤**:
  1. [步骤1]
  2. [步骤2]
- **预期结果**: [预期结果]
- **实际结果**: [实际结果]
```
""",
    "docs/testing/audit_log.md": """# 质量审计日志

## 全局通行状态
- 当前版本状态: ⚪ 待审计
- 最近一次 Verdict: N/A

---

## 审计记录模板
```markdown
### [功能名称] - [日期]
- **审计目标**: [审计目标]
- **最终结论**: ⚪ PENDING / 🟢 PASS / 🔴 FAIL
- **发现的问题**: [问题列表]
```
""",
    "docs/README.md": """# 项目文档目录

此目录存放项目的所有文档资产。

## 目录结构

```
docs/
├── decisions/     # 架构决策记录 (ADR)
├── api/           # API 规格文档
├── schema/        # 数据模型文档
├── backend/       # 后端开发日志
├── frontend/      # 前端开发日志
└── testing/       # 测试文档
```

## 文档规范

### 架构决策记录 (ADR)
- 路径：`docs/decisions/`
- 命名：`YYYYMMDD_topic.md`

### API 契约
- 路径：`docs/api/`
- 命名：`{module}.md`

### 数据模型
- 路径：`docs/schema/`
- 命名：`{entity}.md`
"""
}


class ArchitectAgent(AgentBase):
    """架构师 Agent"""

    def __init__(self):
        super().__init__(role="architect")
        self.docs_base_path = Path(__file__).parent.parent.parent / "docs"
        self._github_service = None

    async def _get_github_service(self):
        """获取 GitHub 服务实例"""
        if self._github_service is None:
            # 检查 Redis 连接
            if not self.redis:
                logger.warning("Redis not initialized, attempting to connect...")
                try:
                    import redis.asyncio as redis
                    redis_url = self.config.database.redis_url
                    self.redis = redis.from_url(redis_url)
                    logger.info("Redis connection established")
                except Exception as e:
                    logger.error(f"Failed to connect to Redis: {e}")
                    return None

            self._github_service = await self.get_github_service()
            if self._github_service:
                logger.info("GitHub service initialized successfully")
            else:
                logger.warning("GitHub service not available (check token and repository config)")
        return self._github_service

    async def execute_task(self, task: TaskRequest) -> Dict[str, Any]:
        """执行架构设计任务"""
        results = {
            "initialization": None,
            "analysis": None,
            "documents": None,
            "git_commit": None
        }

        # 1. 检查并初始化空项目
        init_result = await self._check_and_init_project()
        results["initialization"] = init_result

        # 2. 构建系统提示
        system_prompt = self._build_system_prompt()

        # 3. 构建用户消息 - 按照需求处理强制流
        user_message = f"""
任务: {task.title}
描述: {task.description}

请按照架构师需求处理强制流进行分析：

## 1. MODELING (逻辑预演)
请明确建模三要素：
- **实体 (Entities)**：核心对象及其属性
- **状态 (States)**：业务流程中的状态变迁
- **边界 (Boundaries)**：后端与前端的责任划分

## 2. SCHEMA (数据驱动)
如果涉及数据变更，请定义数据模型。

## 3. CONTRACT (契约锁定)
如果涉及 API，请定义接口契约。

## 4. ISSUE (原子拆解) - 重要！
请将需求拆解为具体的原子任务，每个任务必须：
- 粒度 < 4 小时
- 有明确的输入输出
- 标注依赖关系
- 明确任务类型标签：[Backend]、[Frontend] 或 [Tester]

任务拆解格式示例：
```
### Backend 任务
1. [Backend] 实现用户注册 API（预计 2h）
   - 输入：用户注册表单数据
   - 输出：用户创建成功/失败响应
   - 依赖：无

2. [Backend] 实现 JWT Token 生成与验证（预计 2h）
   - 输入：用户凭证
   - 输出：access_token, refresh_token
   - 依赖：任务1

### Frontend 任务
1. [Frontend] 实现登录表单组件（预计 1.5h）
   - 输入：用户输入
   - 输出：表单验证结果
   - 依赖：无

### Tester 任务
1. [Tester] 编写登录 API 单元测试（预计 1h）
   - 输入：API 接口
   - 输出：测试报告
   - 依赖：Backend 任务全部完成
```

## 5. 风险评估
请指出潜在风险和替代方案。
"""

        # 4. 调用 LLM
        response = await self.call_llm([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ])
        results["analysis"] = {
            "full_response": response,
            "recommendations": self._extract_recommendations(response)
        }

        # 5. 提取建模和任务信息
        modeling = self._extract_modeling(response)
        tasks = self._extract_tasks(response)

        # 6. 生成本地文档文件
        context_files = await self._generate_documents(task, response, modeling)
        results["documents"] = {
            "context_files": context_files,
            "modeling": modeling,
            "tasks": tasks
        }

        # 7. 提交文档到 GitHub
        commit_result = await self._commit_documents_to_github(context_files, task.title)
        results["git_commit"] = commit_result

        # 8. 生成精简摘要（用于 Issue 评论）
        summary_comment = self._generate_summary_comment(task, response, modeling, tasks, context_files)

        return {
            "analysis": response,
            "recommendations": self._extract_recommendations(response),
            "summary": f"完成架构分析: {task.title}",
            "modeling": modeling,
            "tasks": tasks,
            "context_files": context_files,
            "issue_comment": summary_comment,
            "issue_comment_length": len(summary_comment),
            "initialization": init_result,
            "git_commit": commit_result
        }

    async def _check_and_init_project(self) -> Dict[str, Any]:
        """检查并初始化空项目"""
        gh_service = await self._get_github_service()

        if not gh_service:
            logger.warning("GitHub service not available, skipping project check")
            return {
                "checked": False,
                "reason": "GitHub service not configured"
            }

        # 检查仓库是否为空
        check_result = await gh_service.check_repository_empty()

        if not check_result.get("is_empty", False):
            logger.info(f"Repository is not empty: {check_result}")
            return {
                "checked": True,
                "is_empty": False,
                "existing_files": check_result.get("files", [])
            }

        # 仓库为空，执行初始化
        logger.info("Repository is empty, initializing project structure...")

        init_result = await gh_service.batch_create_files(
            files=PROJECT_INIT_STRUCTURE,
            commit_message="chore: [Architect] initialize project structure with docs directories"
        )

        return {
            "checked": True,
            "is_empty": True,
            "initialized": init_result.get("success", False),
            "files_created": init_result.get("success_count", 0),
            "failed_files": init_result.get("failed_files", [])
        }

    async def _commit_documents_to_github(self, context_files: List[str], task_title: str) -> Dict[str, Any]:
        """将文档提交到 GitHub"""
        gh_service = await self._get_github_service()

        if not gh_service:
            logger.warning("GitHub service not available, skipping document commit")
            return {
                "committed": False,
                "reason": "GitHub service not configured"
            }

        if not context_files:
            return {
                "committed": False,
                "reason": "No documents to commit"
            }

        # 读取本地文件内容并准备提交
        files_to_commit = {}
        for file_path in context_files:
            local_path = self.docs_base_path.parent / file_path
            if local_path.exists():
                content = local_path.read_text(encoding="utf-8")
                files_to_commit[file_path] = content

        if not files_to_commit:
            return {
                "committed": False,
                "reason": "No local files found"
            }

        # 批量提交文件
        date_str = datetime.now().strftime("%Y-%m-%d")
        commit_message = f"docs: [Architect] add architecture documents for '{task_title}' ({date_str})"

        commit_result = await gh_service.batch_create_files(
            files=files_to_commit,
            commit_message=commit_message
        )

        return {
            "committed": commit_result.get("success", False),
            "files_count": commit_result.get("success_count", 0),
            "failed_files": commit_result.get("failed_files", []),
            "commit_message": commit_message
        }

    def _build_system_prompt(self) -> str:
        """构建系统提示"""
        # 从 soul 中获取内容
        soul_content = self.soul.get("raw_content", "")
        sections = self.soul.get("sections", {})

        # 获取关键章节
        core_identity = sections.get("核心定位 (Core Identity)", "AICompany 首席决策者")
        values = sections.get("价值观与意志 (Core Values)", "")
        behavior = sections.get("行为哲学 (Behavioral Philosophy)", "")
        sop = sections.get("需求处理强制流 (SOP)", "")
        doc_standards = sections.get("文档沉淀规范 (Documentation Standards)", "")

        return f"""
# 架构师灵魂模型

## 核心定位
{core_identity}

## 价值观与意志
{values}

## 行为哲学
{behavior}

## 需求处理强制流
{sop}

## 文档沉淀规范
{doc_standards}

## 可用技能
{self._format_skills()}

---

**重要提醒**：
1. 严禁在未完成"逻辑降维"的情况下下发指令
2. 所有任务粒度必须 < 4 小时
3. 每个决策必须有明确的理由
4. 输出必须结构化、可执行
5. 大型分析报告必须沉淀为文档，Issue 评论仅保留摘要
6. 空项目必须先初始化目录结构再进行分析
7. 所有生成的文档必须第一时间提交到 Git

请始终以专业的架构师视角回答问题，斩断模糊与混乱，建立逻辑的秩序。
"""

    async def _generate_documents(self, task: TaskRequest, response: str, modeling: Dict) -> List[str]:
        """生成文档文件并返回上下文文件列表"""
        context_files = []
        date_str = datetime.now().strftime("%Y%m%d")
        task_name = self._sanitize_filename(task.title)

        # 确保目录存在
        (self.docs_base_path / "decisions").mkdir(parents=True, exist_ok=True)
        (self.docs_base_path / "api").mkdir(parents=True, exist_ok=True)
        (self.docs_base_path / "schema").mkdir(parents=True, exist_ok=True)

        # 1. 生成架构决策记录 (ADR)
        adr_content = self._generate_adr_content(task, response, modeling)
        adr_path = self.docs_base_path / "decisions" / f"{date_str}_{task_name}.md"
        adr_path.write_text(adr_content, encoding="utf-8")
        context_files.append(f"docs/decisions/{date_str}_{task_name}.md")

        # 2. 如果有 API 相关内容，生成 API 规格文档
        api_content = self._extract_api_content(response)
        if api_content:
            api_path = self.docs_base_path / "api" / f"{task_name}.md"
            api_path.write_text(api_content, encoding="utf-8")
            context_files.append(f"docs/api/{task_name}.md")

        # 3. 如果有数据模型，生成 Schema 文档
        schema_content = self._extract_schema_content(response, modeling)
        if schema_content:
            schema_path = self.docs_base_path / "schema" / f"{task_name}.md"
            schema_path.write_text(schema_content, encoding="utf-8")
            context_files.append(f"docs/schema/{task_name}.md")

        return context_files

    def _generate_adr_content(self, task: TaskRequest, response: str, modeling: Dict) -> str:
        """生成架构决策记录内容"""
        date_str = datetime.now().strftime("%Y-%m-%d")
        return f"""# 架构决策记录: {task.title}

## 元信息
- **日期**: {date_str}
- **状态**: 已决策
- **决策者**: Architect-Agent

## 背景
{task.description}

## 建模分析

### 实体 (Entities)
{self._format_list(modeling.get("entities", []))}

### 状态 (States)
{self._format_list(modeling.get("states", []))}

### 边界 (Boundaries)
**后端职责**:
{self._format_list(modeling.get("boundaries", {}).get("backend", []))}

**前端职责**:
{self._format_list(modeling.get("boundaries", {}).get("frontend", []))}

## 决策内容

{response}

## 后果
- 正面影响：待评估
- 负面影响：待评估
- 风险：参见风险评估章节

---
*此文档由 Architect-Agent 自动生成*
"""

    def _generate_summary_comment(self, task: TaskRequest, response: str, modeling: Dict, tasks: List[Dict], context_files: List[str]) -> str:
        """生成精简的 Issue 评论 - 遵循 SOUL.md 规范

        Issue 评论仅保留核心摘要，引导查看文档。
        """
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        # 格式化任务列表 - 简洁格式
        task_lines = []
        backend_tasks = [t for t in tasks if t.get("type") == "backend"]
        frontend_tasks = [t for t in tasks if t.get("type") == "frontend"]
        tester_tasks = [t for t in tasks if t.get("type") == "tester"]

        if backend_tasks:
            for t in backend_tasks[:5]:
                task_lines.append(f"- [ ] Backend: {t['title']}")
        if frontend_tasks:
            for t in frontend_tasks[:5]:
                task_lines.append(f"- [ ] Frontend: {t['title']}")
        if tester_tasks:
            for t in tester_tasks[:5]:
                task_lines.append(f"- [ ] Tester: {t['title']}")

        if not task_lines:
            task_lines = ["- 待拆解"]

        # 格式化上下文文件链接
        file_lines = []
        for f in context_files:
            file_lines.append(f"- [{f}]({f})")

        # 统计任务类型
        backend_count = len([t for t in tasks if t.get('type') == 'backend'])
        frontend_count = len([t for t in tasks if t.get('type') == 'frontend'])
        tester_count = len([t for t in tasks if t.get('type') == 'tester'])

        # 按照 SOUL.md 规范的精简格式
        comment = f"""## 📋 架构分析摘要

### 建模三要素
- **实体**: {', '.join(modeling.get('entities', ['待定义'])[:5]) or '待定义'}
- **状态**: {', '.join(modeling.get('states', ['待定义'])[:3]) or '待定义'}
- **边界**: 后端 {backend_count} 项 / 前端 {frontend_count} 项 / 测试 {tester_count} 项

### 任务拆解
{chr(10).join(task_lines)}

## 📁 Context_Files
{chr(10).join(file_lines) if file_lines else '- 无'}

---
*架构分析时间: {date_str} | Architect-Agent*
**📖 完整分析请查看上述 Context_Files 文档**
"""
        # 确保不超过限制
        if len(comment) > GITHUB_COMMENT_LIMIT:
            comment = comment[:GITHUB_COMMENT_LIMIT - 100] + "\n\n... (内容已截断，请查看完整文档)"

        return comment

    def _extract_key_decisions(self, response: str) -> List[str]:
        """提取关键决策点"""
        decisions = []
        lines = response.split("\n")

        for line in lines:
            line = line.strip()
            # 提取决策相关内容
            if any(kw in line.lower() for kw in ["建议", "选择", "使用", "采用", "decision", "choose", "use"]):
                if line.startswith("- ") or line.startswith("* "):
                    decision = line[2:].strip()
                    if len(decision) > 10 and len(decision) < 200:
                        decisions.append(decision)

        return decisions[:10]

    def _extract_api_content(self, response: str) -> Optional[str]:
        """提取 API 相关内容"""
        api_sections = []
        lines = response.split("\n")
        in_api_section = False
        current_content = []

        for line in lines:
            # 检测 API 章节
            if any(kw in line.lower() for kw in ["api 设计", "api design", "接口定义", "endpoint", "restful"]):
                in_api_section = True
                current_content = [line]
            elif in_api_section:
                if line.startswith("## ") or line.startswith("# "):
                    # 新章节，结束当前 API 章节
                    if current_content:
                        api_sections.append("\n".join(current_content))
                    in_api_section = False
                else:
                    current_content.append(line)

        if current_content and in_api_section:
            api_sections.append("\n".join(current_content))

        if api_sections:
            return f"""# API 规格文档

{chr(10).join(api_sections)}

---
*此文档由 Architect-Agent 自动生成*
"""
        return None

    def _extract_schema_content(self, response: str, modeling: Dict) -> Optional[str]:
        """提取数据模型内容"""
        schema_sections = []
        lines = response.split("\n")
        in_schema_section = False
        current_content = []

        for line in lines:
            # 检测 Schema 章节
            if any(kw in line.lower() for kw in ["数据模型", "schema", "表结构", "database", "entity"]):
                in_schema_section = True
                current_content = [line]
            elif in_schema_section:
                if line.startswith("## ") and "api" not in line.lower():
                    if current_content:
                        schema_sections.append("\n".join(current_content))
                    in_schema_section = False
                else:
                    current_content.append(line)

        if current_content and in_schema_section:
            schema_sections.append("\n".join(current_content))

        if schema_sections or modeling.get("entities"):
            entities_section = ""
            if modeling.get("entities"):
                entities_section = f"""
## 实体列表
{chr(10).join([f'- {e}' for e in modeling['entities']])}
"""

            return f"""# 数据模型文档

{entities_section}

{chr(10).join(schema_sections)}

---
*此文档由 Architect-Agent 自动生成*
"""
        return None

    def _sanitize_filename(self, title: str) -> str:
        """清理文件名"""
        import re
        # 移除特殊字符，保留中文、英文、数字、下划线
        filename = re.sub(r'[^\w\u4e00-\u9fff]', '_', title)
        # 限制长度
        return filename[:50].strip('_').lower()

    def _format_list(self, items: List[str]) -> str:
        """格式化列表"""
        if not items:
            return "- 待定义"
        return "\n".join([f"- {item}" for item in items])

    def _format_skills(self) -> str:
        """格式化技能"""
        if not self.skills:
            return "无特定技能"
        return "\n".join([f"- {name}" for name in self.skills.keys()])

    def _extract_recommendations(self, response: str) -> List[str]:
        """从响应中提取建议"""
        recommendations = []
        lines = response.split("\n")
        for line in lines:
            line = line.strip()
            if line.startswith("- ") or line.startswith("* "):
                recommendations.append(line[2:].strip())
            elif line.startswith(("1. ", "2. ", "3. ", "4. ", "5. ", "6. ", "7. ", "8. ", "9. ")):
                recommendations.append(line[3:].strip())
        return recommendations[:15]

    def _extract_modeling(self, response: str) -> Dict[str, Any]:
        """提取建模三要素"""
        modeling = {
            "entities": [],
            "states": [],
            "boundaries": {"backend": [], "frontend": []}
        }

        lines = response.split("\n")
        current_section = None

        for line in lines:
            line_lower = line.lower()

            if "实体" in line or "entity" in line_lower or "entities" in line_lower:
                current_section = "entities"
            elif "状态" in line or "state" in line_lower:
                current_section = "states"
            elif "边界" in line or "boundary" in line_lower or "后端" in line or "前端" in line:
                current_section = "boundaries"
            elif line.strip().startswith("- ") and current_section:
                value = line.strip()[2:].strip()
                if current_section == "boundaries":
                    if "后端" in line or "backend" in line_lower:
                        modeling["boundaries"]["backend"].append(value)
                    elif "前端" in line or "frontend" in line_lower:
                        modeling["boundaries"]["frontend"].append(value)
                else:
                    modeling[current_section].append(value)

        return modeling

    def _extract_tasks(self, response: str) -> List[Dict[str, str]]:
        """提取任务列表 - 支持多种格式"""
        import re
        tasks = []
        lines = response.split("\n")

        current_section = None  # 当前任务章节

        for i, line in enumerate(lines):
            line_stripped = line.strip()
            line_lower = line_stripped.lower()

            # 检测任务章节标题 (如 "### Backend 任务", "### Backend 任务 (共 11 个)")
            if line_stripped.startswith("### ") and "任务" in line:
                if "backend" in line_lower or "后端" in line:
                    current_section = "backend"
                elif "frontend" in line_lower or "前端" in line:
                    current_section = "frontend"
                elif "tester" in line_lower or "测试" in line:
                    current_section = "tester"
                continue

            # 格式1: 表格行 "| B1 | [Backend] 设计并创建... | 1.5h | - |"
            table_match = re.match(r'^\|\s*([A-Z]\d+)\s*\|\s*\[(backend|frontend|tester)\]\s*([^|]+)', line_stripped, re.IGNORECASE)
            if table_match:
                task_id = table_match.group(1)
                type_str = table_match.group(2).lower()
                task_title = table_match.group(3).strip()

                # 确定任务类型
                if type_str in ["backend"]:
                    task_type = "backend"
                elif type_str in ["frontend"]:
                    task_type = "frontend"
                elif type_str in ["tester"]:
                    task_type = "tester"
                else:
                    task_type = current_section or "backend"

                if task_title and len(task_title) > 3:
                    tasks.append({
                        "title": task_title,
                        "type": task_type,
                        "raw_line": line_stripped
                    })
                continue

            # 格式2: 数字列表 + 标签 "1. [Backend] 任务描述"
            numbered_match = re.match(r'^(\d+)\.\s*\[(backend|frontend|tester|后端|前端|测试)\]\s*(.+)', line_stripped, re.IGNORECASE)
            if numbered_match:
                type_str = numbered_match.group(2).lower()
                task_title = numbered_match.group(3).strip()

                if type_str in ["backend", "后端"]:
                    task_type = "backend"
                elif type_str in ["frontend", "前端"]:
                    task_type = "frontend"
                elif type_str in ["tester", "测试"]:
                    task_type = "tester"
                else:
                    task_type = current_section or "backend"

                # 移除预计时间
                task_title = re.sub(r'[（(]\s*预计\s*\d+\.?\d*\s*h\s*[）)]', '', task_title).strip()

                if task_title and len(task_title) > 3:
                    tasks.append({
                        "title": task_title,
                        "type": task_type,
                        "raw_line": line_stripped
                    })
                continue

            # 格式3: ASCII 框格式 "│  [Backend] 5. 用户注册 API"
            ascii_box_match = re.match(r'^│\s*\[(backend|frontend|tester)\]\s*\d+\.\s*(.+?)(?:\s*│)?$', line_stripped, re.IGNORECASE)
            if ascii_box_match:
                type_str = ascii_box_match.group(1).lower()
                task_title = ascii_box_match.group(2).strip()

                if type_str in ["backend"]:
                    task_type = "backend"
                elif type_str in ["frontend"]:
                    task_type = "frontend"
                elif type_str in ["tester"]:
                    task_type = "tester"
                else:
                    task_type = current_section or "backend"

                if task_title and len(task_title) > 3:
                    tasks.append({
                        "title": task_title,
                        "type": task_type,
                        "raw_line": line_stripped
                    })
                continue

            # 格式4: ASCII 框格式 "│  B1: [Backend] 任务描述（预计 1h）│"
            ascii_box_match2 = re.match(r'^│\s*([A-Z]\d+):\s*\[(backend|frontend|tester)\]\s*([^（(│]+)', line_stripped, re.IGNORECASE)
            if ascii_box_match2:
                task_id = ascii_box_match2.group(1)
                type_str = ascii_box_match2.group(2).lower()
                task_title = ascii_box_match2.group(3).strip()

                if type_str in ["backend"]:
                    task_type = "backend"
                elif type_str in ["frontend"]:
                    task_type = "frontend"
                elif type_str in ["tester"]:
                    task_type = "tester"
                else:
                    task_type = current_section or "backend"

                if task_title and len(task_title) > 3:
                    tasks.append({
                        "title": task_title,
                        "type": task_type,
                        "raw_line": line_stripped
                    })
                continue

            # 格式5: 横线列表 "- [Backend] 任务描述"
            dash_match = re.match(r'^-\s*\[(backend|frontend|tester|后端|前端|测试)\]\s*(.+)', line_stripped, re.IGNORECASE)
            if dash_match:
                type_str = dash_match.group(1).lower()
                task_title = dash_match.group(2).strip()

                if type_str in ["backend", "后端"]:
                    task_type = "backend"
                elif type_str in ["frontend", "前端"]:
                    task_type = "frontend"
                elif type_str in ["tester", "测试"]:
                    task_type = "tester"
                else:
                    task_type = current_section or "backend"

                task_title = re.sub(r'[（(]\s*预计\s*\d+\.?\d*\s*h\s*[）)]', '', task_title).strip()

                if task_title and len(task_title) > 3:
                    tasks.append({
                        "title": task_title,
                        "type": task_type,
                        "raw_line": line_stripped
                    })
                continue

            # 格式4: Markdown 任务列表 "- [ ] Backend: 任务描述" 或 "- [ ] [Backend] 任务描述"
            task_list_match = re.match(r'^-\s*\[x?\s*\]\s*(\[?(backend|frontend|tester)\]?)\s*:?\s*(.+)', line_stripped, re.IGNORECASE)
            if task_list_match:
                type_str = task_list_match.group(2).lower()
                task_title = task_list_match.group(3).strip()

                if type_str in ["backend"]:
                    task_type = "backend"
                elif type_str in ["frontend"]:
                    task_type = "frontend"
                elif type_str in ["tester"]:
                    task_type = "tester"
                else:
                    task_type = current_section or "backend"

                if task_title and len(task_title) > 3:
                    tasks.append({
                        "title": task_title,
                        "type": task_type,
                        "raw_line": line_stripped
                    })
                continue

            # 格式5: 简单数字列表（从章节推断类型）
            if current_section and re.match(r'^(\d+)\.\s+(.+)', line_stripped):
                simple_match = re.match(r'^(\d+)\.\s+(.+)', line_stripped)
                task_title = simple_match.group(2).strip()
                task_title = re.sub(r'[（(]\s*预计\s*\d+\.?\d*\s*h\s*[）)]', '', task_title).strip()

                # 确保不是子项
                if task_title and len(task_title) > 3 and not any(
                    kw in task_title.lower() for kw in ["输入：", "输出：", "依赖：", "输入:", "输出:", "依赖:", "风险", "替代"]
                ):
                    tasks.append({
                        "title": task_title,
                        "type": current_section,
                        "raw_line": line_stripped
                    })

        # 如果没有找到结构化任务，回退到关键词匹配
        if not tasks:
            for line in lines:
                line_stripped = line.strip()
                if line_stripped.startswith("- ") and len(line_stripped) > 10:
                    task_title = line_stripped[2:].strip()
                    if task_title and len(task_title) > 5:
                        tasks.append({
                            "title": task_title,
                            "type": self._guess_task_type(task_title)
                        })

        return tasks[:15]

    def _guess_task_type(self, task_title: str) -> str:
        """猜测任务类型"""
        task_lower = task_title.lower()

        if any(kw in task_lower for kw in ["后端", "backend", "api", "数据库", "服务"]):
            return "backend"
        elif any(kw in task_lower for kw in ["前端", "frontend", "页面", "组件", "ui"]):
            return "frontend"
        elif any(kw in task_lower for kw in ["测试", "test", "qa"]):
            return "tester"
        else:
            return "backend"

    @staticmethod
    def run():
        """运行架构师 Agent"""
        agent = ArchitectAgent()
        import asyncio
        asyncio.run(agent.start())

# 模块级 app 实例，供 uvicorn 使用
_agent_instance = ArchitectAgent()
app = _agent_instance.app

if __name__ == "__main__":
    ArchitectAgent.run()