"""
Configuration management for AI agents.

This module provides a unified configuration system that supports:
- Environment variables
- Configuration files (YAML/JSON)
- Runtime overrides
- Type validation via Pydantic
"""

import os
from typing import Optional, Dict, Any, Literal
from pathlib import Path
from dataclasses import dataclass, field
import yaml
from src.agent.base import AgentCapability


@dataclass
class AgentRuntimeConfig:
    """Runtime configuration for agent execution.
    
    This configuration is separate from AgentConfig (which is for agent metadata)
    and focuses on runtime behavior like retry, timeouts, and caching.
    """
    
    # Provider configuration
    provider_type: Literal["openai", "anthropic", "azure-openai"] = "azure-openai"
    model: str = "gpt-4o"
    api_key: Optional[str] = None
    
    # Azure OpenAI specific
    azure_endpoint: Optional[str] = None
    azure_deployment: Optional[str] = None
    azure_api_version: str = "2024-06-01"
    
    # Generation parameters
    temperature: float = 0.2
    max_tokens: int = 4096
    timeout: int = 60
    
    # Retry configuration
    max_retries: int = 3
    retry_delay: float = 1.0
    exponential_backoff: bool = True
    
    # Caching
    enable_cache: bool = True
    cache_dir: Optional[Path] = None
    
    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = None
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @classmethod
    def from_env(cls) -> "AgentRuntimeConfig":
        """Create configuration from environment variables.
        
        Returns:
            AgentRuntimeConfig instance
            
        Example:
            >>> config = AgentRuntimeConfig.from_env()
        """
        # Detect provider from environment
        provider_type = "azure-openai"
        if os.getenv("ANTHROPIC_API_KEY"):
            provider_type = "anthropic"
        elif os.getenv("OPENAI_API_KEY") and not os.getenv("AZURE_OPENAI_API_KEY"):
            provider_type = "openai"
        
        return cls(
            provider_type=provider_type,
            model=os.getenv("MODEL_NAME", "gpt-4o"),
            api_key=cls._get_api_key_from_env(provider_type),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT"),
            azure_api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-06-01"),
            temperature=float(os.getenv("TEMPERATURE", "0.2")),
            max_tokens=int(os.getenv("MAX_TOKENS", "4096")),
            timeout=int(os.getenv("TIMEOUT", "60")),
            max_retries=int(os.getenv("MAX_RETRIES", "3")),
            enable_cache=os.getenv("ENABLE_CACHE", "true").lower() == "true",
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            log_file=os.getenv("LOG_FILE"),
        )
    
    @staticmethod
    def _get_api_key_from_env(provider_type: str) -> Optional[str]:
        """Get API key from environment based on provider type."""
        if provider_type == "azure-openai":
            return os.getenv("AZURE_OPENAI_API_KEY")
        elif provider_type == "openai":
            return os.getenv("OPENAI_API_KEY")
        elif provider_type == "anthropic":
            return os.getenv("ANTHROPIC_API_KEY")
        return None
    
    @classmethod
    def from_file(cls, config_path: Path) -> "AgentRuntimeConfig":
        """Load configuration from a YAML or JSON file.
        
        Args:
            config_path: Path to configuration file
            
        Returns:
            AgentRuntimeConfig instance
            
        Example:
            >>> config = AgentRuntimeConfig.from_file(Path("config/agent.yaml"))
        """
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        with open(config_path, "r", encoding="utf-8") as f:
            if config_path.suffix in [".yaml", ".yml"]:
                data = yaml.safe_load(f)
            elif config_path.suffix == ".json":
                import json
                data = json.load(f)
            else:
                raise ValueError(f"Unsupported config file format: {config_path.suffix}")
        
        return cls(**data)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentRuntimeConfig":
        """Create configuration from a dictionary.
        
        Args:
            data: Configuration dictionary
            
        Returns:
            AgentRuntimeConfig instance
        """
        # Convert cache_dir to Path if it's a string
        if "cache_dir" in data and isinstance(data["cache_dir"], str):
            data["cache_dir"] = Path(data["cache_dir"])
        
        return cls(**data)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary.
        
        Returns:
            Dictionary representation
        """
        result = {
            "provider_type": self.provider_type,
            "model": self.model,
            "azure_endpoint": self.azure_endpoint,
            "azure_deployment": self.azure_deployment,
            "azure_api_version": self.azure_api_version,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "timeout": self.timeout,
            "max_retries": self.max_retries,
            "retry_delay": self.retry_delay,
            "exponential_backoff": self.exponential_backoff,
            "enable_cache": self.enable_cache,
            "cache_dir": str(self.cache_dir) if self.cache_dir else None,
            "log_level": self.log_level,
            "log_file": self.log_file,
            "metadata": self.metadata,
        }
        # Remove None values
        return {k: v for k, v in result.items() if v is not None}
    
    def merge(self, overrides: Dict[str, Any]) -> "AgentRuntimeConfig":
        """Merge configuration with runtime overrides.
        
        Args:
            overrides: Dictionary of values to override
            
        Returns:
            New AgentRuntimeConfig instance with merged values
            
        Example:
            >>> config = AgentRuntimeConfig.from_env()
            >>> custom = config.merge({"temperature": 0.5, "max_tokens": 2000})
        """
        current = self.to_dict()
        current.update(overrides)
        return AgentRuntimeConfig.from_dict(current)


class ConfigurationManager:
    """Manages configuration loading with hierarchical precedence.
    
    Configuration precedence (highest to lowest):
    1. Runtime overrides (passed to methods)
    2. Environment variables
    3. Configuration file
    4. Defaults
    
    Example:
        >>> manager = ConfigurationManager()
        >>> config = manager.get_config(
        ...     config_file=Path("config/agent.yaml"),
        ...     overrides={"temperature": 0.5}
        ... )
    """
    
    def __init__(self):
        """Initialize configuration manager."""
        self._default_config = AgentRuntimeConfig()
    
    def get_config(
        self,
        config_file: Optional[Path] = None,
        overrides: Optional[Dict[str, Any]] = None,
    ) -> AgentRuntimeConfig:
        """Get configuration with hierarchical loading.
        
        Args:
            config_file: Optional path to configuration file
            overrides: Optional runtime overrides
            
        Returns:
            AgentRuntimeConfig instance
        """
        # Start with defaults
        config = self._default_config
        
        # Layer 1: Load from environment
        config = AgentRuntimeConfig.from_env()
        
        # Layer 2: Load from file (if provided)
        if config_file and config_file.exists():
            file_config = AgentRuntimeConfig.from_file(config_file)
            # Merge with env config (env takes precedence for conflicts)
            config = self._merge_configs(file_config, config)
        
        # Layer 3: Apply runtime overrides
        if overrides:
            config = config.merge(overrides)
        
        return config
    
    def _merge_configs(
        self, base: AgentRuntimeConfig, override: AgentRuntimeConfig
    ) -> AgentRuntimeConfig:
        """Merge two configurations, with override taking precedence.
        
        Args:
            base: Base configuration
            override: Override configuration
            
        Returns:
            Merged AgentRuntimeConfig
        """
        base_dict = base.to_dict()
        override_dict = override.to_dict()
        
        # Override only keeps non-None values
        merged = {**base_dict, **override_dict}
        return AgentRuntimeConfig.from_dict(merged)
    
    def save_config(self, config: AgentRuntimeConfig, output_path: Path) -> None:
        """Save configuration to a file.
        
        Args:
            config: Configuration to save
            output_path: Path to save configuration
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, "w", encoding="utf-8") as f:
            if output_path.suffix in [".yaml", ".yml"]:
                yaml.dump(config.to_dict(), f, default_flow_style=False, sort_keys=False)
            elif output_path.suffix == ".json":
                import json
                json.dump(config.to_dict(), f, indent=2)
            else:
                raise ValueError(f"Unsupported output format: {output_path.suffix}")
