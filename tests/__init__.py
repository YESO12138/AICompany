"""
Pytest configuration and fixtures
"""
import pytest
import asyncio
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture
def event_loop():
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_redis():
    """Mock Redis client"""
    redis = MagicMock()
    redis.get = AsyncMock(return_value=None)
    redis.set = AsyncMock(return_value=True)
    redis.hget = AsyncMock(return_value=None)
    redis.hset = AsyncMock(return_value=True)
    redis.hgetall = AsyncMock(return_value={})
    redis.delete = AsyncMock(return_value=1)
    redis.keys = AsyncMock(return_value=[])
    return redis


@pytest.fixture
def mock_httpx_client():
    """Mock httpx AsyncClient"""
    client = MagicMock()
    client.get = AsyncMock()
    client.post = AsyncMock()
    client.put = AsyncMock()
    client.patch = AsyncMock()
    client.delete = AsyncMock()
    return client


@pytest.fixture
def sample_config():
    """Sample configuration for tests"""
    return {
        "agents": {
            "defaults": {
                "model": "gpt-4",
                "temperature": 0.7,
                "provider": "openai"
            }
        },
        "providers": {
            "openai": {
                "api_key": "test-key",
                "api_base": "https://api.openai.com/v1"
            }
        },
        "git": {
            "token": "test-token",
            "repository": "owner/repo"
        }
    }