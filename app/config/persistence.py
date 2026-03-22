"""
运行时配置持久化
将用户通过 UI 修改的配置保存到 runtime.json，重启后自动加载
"""
import json
import os
from pathlib import Path
from typing import Any, Optional
import logging

logger = logging.getLogger(__name__)

# 运行时配置文件路径
RUNTIME_CONFIG_FILE = Path(__file__).parent.parent.parent / "config" / "runtime.json"


def get_runtime_config_path() -> Path:
    """获取运行时配置文件路径"""
    return RUNTIME_CONFIG_FILE


def load_runtime_config() -> dict:
    """加载运行时配置"""
    if not RUNTIME_CONFIG_FILE.exists():
        return {}

    try:
        with open(RUNTIME_CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"加载运行时配置失败: {e}")
        return {}


def save_runtime_config(config: dict) -> bool:
    """保存运行时配置"""
    try:
        # 确保目录存在
        RUNTIME_CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)

        with open(RUNTIME_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)

        logger.info(f"运行时配置已保存到 {RUNTIME_CONFIG_FILE}")
        return True
    except Exception as e:
        logger.error(f"保存运行时配置失败: {e}")
        return False


def update_runtime_config(section: str, key: str, value: Any) -> bool:
    """更新运行时配置的某个字段"""
    config = load_runtime_config()

    if section not in config:
        config[section] = {}

    config[section][key] = value

    return save_runtime_config(config)


def update_runtime_section(section: str, data: dict) -> bool:
    """更新运行时配置的整个区块"""
    config = load_runtime_config()

    if section not in config:
        config[section] = {}

    config[section].update(data)

    return save_runtime_config(config)


def get_runtime_value(section: str, key: str, default: Any = None) -> Any:
    """获取运行时配置的某个字段"""
    config = load_runtime_config()
    return config.get(section, {}).get(key, default)


def get_runtime_section(section: str) -> dict:
    """获取运行时配置的整个区块"""
    config = load_runtime_config()
    return config.get(section, {})