"""
配置加载器 - 兼容 nanobot 配置格式
"""
import json
import os
import re
from pathlib import Path
from typing import Any, Optional
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings

# 自动加载 .env 文件
try:
    from dotenv import load_dotenv
    # 优先加载项目根目录的 .env
    project_root = Path(__file__).parent.parent.parent
    env_file = project_root / "config" / ".env"
    if env_file.exists():
        load_dotenv(env_file)
        print(f"✅ 已加载环境变量: {env_file}")
    else:
        # 尝试根目录的 .env
        root_env = project_root / ".env"
        if root_env.exists():
            load_dotenv(root_env)
            print(f"✅ 已加载环境变量: {root_env}")
except ImportError:
    print("⚠️ python-dotenv 未安装，跳过 .env 加载")


def expand_env_vars(value: str) -> str:
    """展开环境变量 ${VAR_NAME} 格式"""
    pattern = r'\$\{([^}]+)\}'

    def replace(match):
        var_name = match.group(1)
        return os.environ.get(var_name, '')

    return re.sub(pattern, replace, value)


def deep_expand_env_vars(obj: Any) -> Any:
    """递归展开所有环境变量"""
    if isinstance(obj, str):
        return expand_env_vars(obj)
    elif isinstance(obj, dict):
        return {k: deep_expand_env_vars(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [deep_expand_env_vars(item) for item in obj]
    return obj


# ========== Pydantic 模型（与 nanobot 兼容）==========

class ProviderConfig(BaseModel):
    """LLM 供应商配置"""
    api_key: str = ""
    api_base: Optional[str] = None
    extra_headers: Optional[dict[str, str]] = None


class ProvidersConfig(BaseModel):
    """LLM 供应商配置集合"""
    openrouter: ProviderConfig = Field(default_factory=ProviderConfig)
    anthropic: ProviderConfig = Field(default_factory=ProviderConfig)
    openai: ProviderConfig = Field(default_factory=ProviderConfig)
    azure_openai: ProviderConfig = Field(default_factory=ProviderConfig)
    deepseek: ProviderConfig = Field(default_factory=ProviderConfig)
    groq: ProviderConfig = Field(default_factory=ProviderConfig)
    zhipu: ProviderConfig = Field(default_factory=ProviderConfig)
    dashscope: ProviderConfig = Field(default_factory=ProviderConfig)
    vllm: ProviderConfig = Field(default_factory=ProviderConfig)
    ollama: ProviderConfig = Field(default_factory=ProviderConfig)
    gemini: ProviderConfig = Field(default_factory=ProviderConfig)
    moonshot: ProviderConfig = Field(default_factory=ProviderConfig)
    minimax: ProviderConfig = Field(default_factory=ProviderConfig)
    aihubmix: ProviderConfig = Field(default_factory=ProviderConfig)
    siliconflow: ProviderConfig = Field(default_factory=ProviderConfig)
    volcengine: ProviderConfig = Field(default_factory=ProviderConfig)
    byteplus: ProviderConfig = Field(default_factory=ProviderConfig)
    custom: ProviderConfig = Field(default_factory=ProviderConfig)


class AgentDefaults(BaseModel):
    """默认 Agent 配置"""
    workspace: str = "~/.ai-company/workspace"
    model: str = "anthropic/claude-sonnet-4-5"
    provider: str = "openrouter"
    max_tokens: int = 8192
    context_window_tokens: int = 200000
    temperature: float = 0.1
    max_tool_iterations: int = 40
    reasoning_effort: Optional[str] = None


class AgentConfig(BaseModel):
    """单个 Agent 配置 - 支持独立的 LLM 供应商配置"""
    model: Optional[str] = None
    provider: Optional[str] = None  # 独立供应商配置
    api_key: Optional[str] = None   # 独立 API Key
    api_base: Optional[str] = None  # 独立 API Base
    temperature: Optional[float] = None
    reasoning_effort: Optional[str] = None
    max_tokens: Optional[int] = None

    def merge_with_defaults(self, defaults: AgentDefaults) -> dict:
        """与默认配置合并"""
        return {
            "model": self.model or defaults.model,
            "provider": self.provider or defaults.provider,
            "api_key": self.api_key,  # 可为 None，使用全局 provider 配置
            "api_base": self.api_base,
            "temperature": self.temperature if self.temperature is not None else defaults.temperature,
            "reasoning_effort": self.reasoning_effort or defaults.reasoning_effort,
            "max_tokens": self.max_tokens or defaults.max_tokens,
            "context_window_tokens": defaults.context_window_tokens,
        }


class AgentsConfig(BaseModel):
    """Agent 配置集合"""
    defaults: AgentDefaults = Field(default_factory=AgentDefaults)
    architect: AgentConfig = Field(default_factory=AgentConfig)
    backend: AgentConfig = Field(default_factory=AgentConfig)
    frontend: AgentConfig = Field(default_factory=AgentConfig)
    tester: AgentConfig = Field(default_factory=AgentConfig)


class HeartbeatConfig(BaseModel):
    """心跳配置"""
    enabled: bool = True
    interval_s: int = 1800


class GatewayConfig(BaseModel):
    """Gateway 配置"""
    host: str = "0.0.0.0"
    port: int = 8000
    heartbeat: HeartbeatConfig = Field(default_factory=HeartbeatConfig)


class OrchestratorConfig(BaseModel):
    """Orchestrator 配置"""
    host: str = "0.0.0.0"
    port: int = 9000


class WebSearchConfig(BaseModel):
    """Web 搜索配置"""
    provider: str = "brave"
    api_key: str = ""
    base_url: str = ""
    max_results: int = 5


class WebToolsConfig(BaseModel):
    """Web 工具配置"""
    proxy: Optional[str] = None
    search: WebSearchConfig = Field(default_factory=WebSearchConfig)


class ExecToolConfig(BaseModel):
    """执行工具配置"""
    timeout: int = 60
    path_append: str = ""


class MCPServerConfig(BaseModel):
    """MCP 服务器配置"""
    type: Optional[str] = None
    command: str = ""
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)
    url: str = ""
    headers: dict[str, str] = Field(default_factory=dict)
    tool_timeout: int = 30
    enabled_tools: list[str] = Field(default_factory=lambda: ["*"])


class ToolsConfig(BaseModel):
    """工具配置"""
    web: WebToolsConfig = Field(default_factory=WebToolsConfig)
    exec: ExecToolConfig = Field(default_factory=ExecToolConfig)
    restrict_to_workspace: bool = True
    mcp_servers: dict[str, MCPServerConfig] = Field(default_factory=dict)


class GitHubConfig(BaseModel):
    """GitHub 配置"""
    token: str = ""
    project_id: Optional[str] = None
    repository: Optional[str] = None


class DatabaseConfig(BaseModel):
    """数据库配置"""
    url: str = "mysql+aiomysql://root:password@localhost:3306/ai_company"
    redis_url: str = "redis://localhost:6379/0"


class ChannelsConfig(BaseModel):
    """频道配置"""
    send_progress: bool = True
    send_tool_hints: bool = False


class Config(BaseModel):
    """主配置"""
    agents: AgentsConfig = Field(default_factory=AgentsConfig)
    providers: ProvidersConfig = Field(default_factory=ProvidersConfig)
    channels: ChannelsConfig = Field(default_factory=ChannelsConfig)
    gateway: GatewayConfig = Field(default_factory=GatewayConfig)
    orchestrator: OrchestratorConfig = Field(default_factory=OrchestratorConfig)
    tools: ToolsConfig = Field(default_factory=ToolsConfig)
    github: GitHubConfig = Field(default_factory=GitHubConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)

    @classmethod
    def load(cls, config_path: Optional[str] = None) -> "Config":
        """加载配置文件"""
        if config_path is None:
            config_path = os.environ.get(
                "CONFIG_PATH",
                "config/config.json"
            )

        path = Path(config_path)
        if not path.exists():
            print(f"⚠️  配置文件不存在: {config_path}，使用默认配置")
            return cls()

        with open(path) as f:
            raw_data = json.load(f)

        # 展开环境变量
        data = deep_expand_env_vars(raw_data)

        return cls(**data)

    def get_agent_config(self, agent_name: str) -> dict:
        """获取指定 Agent 的配置（合并默认值）"""
        defaults = self.agents.defaults
        agent_config = getattr(self.agents, agent_name, AgentConfig())
        return agent_config.merge_with_defaults(defaults)

    def get_provider(self, model: Optional[str] = None) -> tuple[ProviderConfig, str]:
        """获取模型对应的供应商配置

        Returns:
            (provider_config, provider_name)
        """
        provider_name = self.agents.defaults.provider

        # 从模型名推断供应商
        if model:
            model_lower = model.lower()
            if model_lower.startswith("openrouter/"):
                provider_name = "openrouter"
            elif model_lower.startswith("anthropic/"):
                provider_name = "anthropic"
            elif model_lower.startswith("openai/"):
                provider_name = "openai"
            elif model_lower.startswith("deepseek/"):
                provider_name = "deepseek"
            elif model_lower.startswith("zhipu/"):
                provider_name = "zhipu"
            elif model_lower.startswith("glm") or model_lower.startswith("qwen"):
                # 智谱 GLM 和阿里 Qwen 模型使用 dashscope
                provider_name = "dashscope"
            elif "/" in model_lower:
                # 提取供应商前缀
                provider_name = model_lower.split("/")[0].replace("-", "_")

        provider = getattr(self.providers, provider_name, None)
        if provider is None:
            provider = ProviderConfig()

        return provider, provider_name


# 全局配置实例
_config: Optional[Config] = None


def get_config() -> Config:
    """获取全局配置实例"""
    global _config
    if _config is None:
        _config = Config.load()
    return _config


def reload_config(config_path: Optional[str] = None):
    """重新加载配置"""
    global _config
    _config = Config.load(config_path)


# 兼容旧的 YAML 配置格式
def load_yaml_config(path: str = "config/company.yaml") -> dict:
    """加载 YAML 配置（向后兼容）"""
    import yaml

    yaml_path = Path(path)
    if not yaml_path.exists():
        return {}

    with open(yaml_path) as f:
        return yaml.safe_load(f) or {}