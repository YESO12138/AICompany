"""
Tests for Configuration Loader
"""
import pytest
import os
import json
import tempfile
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.config.loader import (
    Config,
    ProviderConfig,
    AgentConfig,
    AgentsConfig,
    AgentDefaults,
    deep_expand_env_vars,
)


class TestDeepExpandEnvVars:
    """测试环境变量展开"""

    def test_expand_simple_string(self):
        """测试简单字符串展开"""
        os.environ["TEST_VAR"] = "test_value"
        data = {"key": "${TEST_VAR}"}
        result = deep_expand_env_vars(data)
        assert result["key"] == "test_value"
        del os.environ["TEST_VAR"]

    def test_expand_nested_dict(self):
        """测试嵌套字典展开"""
        os.environ["API_KEY"] = "secret123"
        data = {"provider": {"api_key": "${API_KEY}", "name": "openai"}}
        result = deep_expand_env_vars(data)
        assert result["provider"]["api_key"] == "secret123"
        del os.environ["API_KEY"]

    def test_expand_list(self):
        """测试列表展开"""
        os.environ["HOST"] = "localhost"
        data = {"hosts": ["${HOST}", "127.0.0.1"]}
        result = deep_expand_env_vars(data)
        assert result["hosts"][0] == "localhost"
        del os.environ["HOST"]


class TestProviderConfig:
    """测试 Provider 配置"""

    def test_custom_values(self):
        """测试自定义值"""
        config = ProviderConfig(
            api_key="test_key",
            api_base="https://api.test.com"
        )
        assert config.api_key == "test_key"
        assert config.api_base == "https://api.test.com"


class TestAgentConfig:
    """测试 Agent 配置"""

    def test_custom_values(self):
        """测试自定义值"""
        config = AgentConfig(
            model="claude-3",
            temperature=0.5,
            max_tokens=8192
        )
        assert config.model == "claude-3"
        assert config.temperature == 0.5


class TestConfig:
    """测试主配置类"""

    def test_default_config(self):
        """测试默认配置"""
        config = Config()
        assert config.agents is not None
        assert config.providers is not None
        assert config.gateway is not None

    def test_load_from_file(self):
        """测试从文件加载配置"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump({
                "agents": {
                    "defaults": {
                        "model": "test-model",
                        "temperature": 0.3
                    }
                },
                "providers": {
                    "openai": {
                        "api_key": "test-key"
                    }
                }
            }, f)
            f.flush()

            config = Config.load(f.name)
            assert config.agents.defaults.model == "test-model"
            assert config.agents.defaults.temperature == 0.3

            os.unlink(f.name)

    def test_get_provider_by_model(self):
        """测试根据模型获取供应商"""
        config = Config()

        # GLM 模型映射到 dashscope
        provider, name = config.get_provider("glm-4")
        assert name == "dashscope"

        # Qwen 模型映射到 dashscope
        provider, name = config.get_provider("qwen-max")
        assert name == "dashscope"

        # 带 openrouter 前缀
        provider, name = config.get_provider("openrouter/anthropic/claude-3")
        assert name == "openrouter"