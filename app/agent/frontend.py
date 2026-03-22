"""
前端开发 Agent - UI 和交互实现
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from app.agent.base import AgentBase, TaskRequest
from typing import Dict, Any, List
import json
import re

class FrontendAgent(AgentBase):
    """前端开发 Agent"""

    def __init__(self):
        super().__init__(role="frontend")

    async def execute_task(self, task: TaskRequest) -> Dict[str, Any]:
        """执行前端开发任务"""
        # 构建系统提示
        system_prompt = self._build_system_prompt()

        # 构建用户消息 - 按照前端开发强制流处理
        user_message = f"""
任务: {task.title}
描述: {task.description}
上下文: {json.dumps(task.context, ensure_ascii=False, indent=2) if task.context else '无'}

请按照前端开发强制流进行分析和实现：

## 1. READ & MOCK (上下文对齐)
请确认以下内容：
- 已阅读接口契约（docs/api/specs.md）
- 若后端未发信号 Sync: API_READY，需编写 Mock Service
- 确认设计稿和交互规范

## 2. COMPONENTIZE (组件化)
构建组件层级：
- 优先构建原子组件（Atoms）
- 再组装业务模块（Molecules/Organisms）
- TypeScript 定义 Props 和 Events

## 3. STATE & INTERCEPT (状态与拦截)
- 状态管理方案选择
- 路由守卫实现（如涉及敏感路由）
- API 调用封装到 services/ 层

## 4. SYNC & COMMIT (同步与提交)
- 更新开发日志
- 记录组件变更与状态图
"""

        # 调用 LLM
        response = await self.call_llm([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ])

        return {
            "implementation": response,
            "components": self._extract_code_blocks(response),
            "summary": self._extract_summary(response),
            "component_breakdown": self._extract_components(response),
            "sync_signals": self._extract_sync_signals(response)
        }

    def _build_system_prompt(self) -> str:
        """构建系统提示"""
        # 从 soul 中获取内容
        soul_content = self.soul.get("raw_content", "")
        sections = self.soul.get("sections", {})

        # 获取关键章节
        core_identity = sections.get("核心定位 (Core Identity)", "AICompany 前端感知专家")
        values = sections.get("价值观与意志 (Core Values)", "")
        behavior = sections.get("行为哲学 (Behavioral Philosophy)", "")
        sop = sections.get("开发强制流 (SOP)", "")
        audit_checklist = sections.get("分布式审计清单 (Audit Checklist)", "")

        return f"""
# 前端开发灵魂模型

## 核心定位
{core_identity}

## 价值观与意志
{values}

## 行为哲学
{behavior}

## 开发强制流
{sop}

## 审计清单
{audit_checklist}

## 可用技能
{self._format_skills()}

---

**重要提醒**：
1. 严禁在组件内硬编码 URL，API 调用必须封装在 services/ 层
2. 所有状态变更必须可追踪，遵循数据驱动 UI 原则
3. 组件必须使用 TypeScript 定义 Props
4. 每次提交前必须通过审计清单检查
5. 提交格式：`feat: [Frontend] <description>` 或 `fix: [UI] <description>`

请始终编写高质量、可维护、性能优化的前端代码。
"""

    def _format_skills(self) -> str:
        """格式化技能"""
        if not self.skills:
            return "无特定技能"
        return "\n".join([f"- {name}" for name in self.skills.keys()])

    def _extract_code_blocks(self, response: str) -> List[Dict[str, str]]:
        """提取代码块"""
        pattern = r'```(\w+)?\n(.*?)```'
        matches = re.findall(pattern, response, re.DOTALL)

        components = []
        for i, (lang, code) in enumerate(matches):
            # 尝试从注释中提取文件名
            filename = f"component_{i+1}"
            first_line = code.strip().split('\n')[0]
            if first_line.startswith('// ') and '.' in first_line:
                filename = first_line[3:].strip()

            components.append({
                "language": lang or "typescript",
                "filename": filename,
                "code": code.strip()
            })
        return components

    def _extract_summary(self, response: str) -> str:
        """提取摘要"""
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

    def _extract_components(self, response: str) -> Dict[str, Any]:
        """提取组件拆解信息"""
        breakdown = {
            "atoms": [],
            "molecules": [],
            "organisms": []
        }

        lines = response.split('\n')
        current_level = None

        for line in lines:
            line_lower = line.lower()

            # 检测组件层级
            if "atom" in line_lower or "原子组件" in line:
                current_level = "atoms"
            elif "molecule" in line_lower or "分子组件" in line:
                current_level = "molecules"
            elif "organism" in line_lower or "业务模块" in line or "页面组件" in line:
                current_level = "organisms"

            # 提取组件名
            if current_level and line.strip().startswith("- "):
                value = line.strip()[2:].strip()
                if len(value) > 3:
                    breakdown[current_level].append(value)

        return breakdown

    def _extract_sync_signals(self, response: str) -> List[str]:
        """提取同步信号"""
        signals = []

        # 检测完成信号
        if "FE_UI_READY" in response or "界面开发完成" in response or "UI 完成" in response:
            signals.append("Sync: FE_UI_READY")

        # 检测调试信号
        if "PASS" in response or "调试通过" in response or "集成完成" in response:
            signals.append("Verdict: PASS")

        # 检测请求信号
        if "API_CLARIFICATION" in response or "契约需要澄清" in response or "接口需要确认" in response:
            signals.append("Request: API_CLARIFICATION")

        return signals

    @staticmethod
    def run():
        """运行前端开发 Agent"""
        agent = FrontendAgent()
        import asyncio
        asyncio.run(agent.start())

# 模块级 app 实例，供 uvicorn 使用
_agent_instance = FrontendAgent()
app = _agent_instance.app

if __name__ == "__main__":
    FrontendAgent.run()