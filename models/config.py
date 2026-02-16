"""配置管理模型"""

import os
from dataclasses import dataclass
from typing import Dict, Any, List, Optional


@dataclass
class ProviderConfig:
    """AI提供商配置"""
    name: str
    display_name: str
    enabled: bool
    model: str
    mcp_enabled: bool
    api_key_env: str = ""
    base_url_env: str = ""
    mcp_url_env: str = ""


class ConfigManager:
    """配置管理器"""
    
    PROVIDERS = {
        "zhipu": ProviderConfig(
            name="zhipu",
            display_name="智谱AI",
            enabled=bool(os.getenv("ZHIPUAI_API_KEY")),
            model=os.getenv("ZHIPUAI_MODEL", "glm-4"),
            mcp_enabled=bool(os.getenv("ZHIPU_MCP_URL")),
            api_key_env="ZHIPUAI_API_KEY",
            mcp_url_env="ZHIPU_MCP_URL"
        ),
        "dashscope": ProviderConfig(
            name="dashscope",
            display_name="阿里云百炼",
            enabled=bool(os.getenv("DASHSCOPE_API_KEY")),
            model=os.getenv("DASHSCOPE_MODEL", "qwen-max"),
            mcp_enabled=bool(os.getenv("DASHSCOPE_MCP_URL")),
            api_key_env="DASHSCOPE_API_KEY",
            mcp_url_env="DASHSCOPE_MCP_URL"
        ),
        "ollama": ProviderConfig(
            name="ollama",
            display_name="Ollama本地模型",
            enabled=True,  # Ollama总是启用
            model=os.getenv("OLLAMA_MODEL"),
            mcp_enabled=bool(os.getenv("OLLAMA_MCP_URL")),
            base_url_env="OLLAMA_BASE_URL",
            mcp_url_env="OLLAMA_MCP_URL"
        )
    }

    @classmethod
    def get_provider_config(cls, provider_name: str) -> Optional[ProviderConfig]:
        """获取提供商配置"""
        return cls.PROVIDERS.get(provider_name)

    @classmethod
    def get_enabled_providers(cls) -> List[ProviderConfig]:
        """获取启用的提供商列表"""
        return [config for config in cls.PROVIDERS.values() if config.enabled]

    @classmethod
    def validate_provider(cls, provider_name: str) -> bool:
        """验证提供商是否有效且已启用"""
        config = cls.get_provider_config(provider_name)
        return config is not None and config.enabled

    @classmethod
    def get_default_provider(cls) -> str:
        """获取默认提供商 - 优先返回ollama，如果不可用则返回第一个启用的提供商"""
        # 优先检查ollama是否启用
        ollama_config = cls.PROVIDERS.get("ollama")
        if ollama_config and ollama_config.enabled:
            return "ollama"
        
        # 如果ollama不可用，返回第一个启用的提供商
        enabled_providers = cls.get_enabled_providers()
        if enabled_providers:
            return enabled_providers[0].name
        
        # 如果都没有启用的提供商，返回ollama作为兜底
        return "ollama"
    
    @classmethod
    def get_default_model(cls, provider: str) -> Optional[str]:
        """获取指定提供商的默认模型"""
        config = cls.get_provider_config(provider)
        return config.model if config else None
    
    @classmethod
    def get_service_config(cls) -> Dict[str, Any]:
        """获取完整服务配置"""
        return {
            "service": {
                "name": "LangChain API Service",
                "version": "1.0.0",
                "port": 8080
            },
            "providers": {
                name: {
                    "enabled": config.enabled,
                    "model": config.model,
                    "mcp_enabled": config.mcp_enabled,
                    "display_name": config.display_name
                }
                for name, config in cls.PROVIDERS.items()
            },
            "features": {
                "chat": True,
                "agent": True,
                "workflow": True,
                "mcp_tools": any(config.mcp_enabled for config in cls.PROVIDERS.values())
            }
        }