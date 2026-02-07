"""
Base abstractions for AI agents.

This module defines the foundation for multi-agent architecture:
- BaseAgent: Abstract base class for all agents
- AIProvider: Interface for AI provider implementations
- AgentCapability: Enum for agent capabilities
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, Optional, List
from dataclasses import dataclass


class AgentCapability(Enum):
    """Defines capabilities that agents can have."""
    
    RESOURCE_GENERATION = "resource_generation"
    MODULE_ENHANCEMENT = "module_enhancement"
    CODE_REVIEW = "code_review"
    DOCUMENTATION = "documentation"
    SECURITY_AUDIT = "security_audit"
    COST_OPTIMIZATION = "cost_optimization"
    VALIDATION = "validation"
    COMPLIANCE_CHECK = "compliance_check"
    PLAN = "plan"
    COST_ESTIMATION = "cost_estimation"
    CHANGE_ANALYSIS = "change_analysis"
    DEPLOYMENT = "deployment"
    ROLLBACK = "rollback"
    STATE_MANAGEMENT = "state_management"


@dataclass
class AgentConfig:
    """Configuration for agent instances."""
    
    name: str
    capabilities: List[AgentCapability]
    model: str
    temperature: float = 0.2
    max_tokens: int = 4096
    timeout: int = 60
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class AIProvider(ABC):
    """Abstract interface for AI provider implementations.
    
    This interface enables swapping between different AI providers
    (OpenAI, Anthropic, Azure OpenAI, etc.) without changing agent logic.
    """
    
    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ) -> str:
        """Generate a response from the AI provider.
        
        Args:
            system_prompt: System-level instructions
            user_prompt: User query or request
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens in response
            
        Returns:
            Generated text response
            
        Raises:
            AIProviderError: If generation fails
        """
        pass
    
    @abstractmethod
    def get_provider_name(self) -> str:
        """Get the name of this provider (e.g., 'openai', 'anthropic')."""
        pass
    
    @abstractmethod
    def validate_config(self) -> bool:
        """Validate that provider configuration is correct.
        
        Returns:
            True if configuration is valid
            
        Raises:
            ConfigurationError: If configuration is invalid
        """
        pass


class BaseAgent(ABC):
    """Abstract base class for all AI agents.
    
    This class provides common functionality and enforces a consistent
    interface across different agent types. Agents can be composed together
    in workflows or run independently.
    
    Attributes:
        config: Agent configuration
        provider: AI provider instance
        
    Example:
        >>> class MyAgent(BaseAgent):
        ...     def execute(self, task: str) -> Dict[str, Any]:
        ...         response = self.provider.generate(
        ...             system_prompt=self.get_system_prompt(),
        ...             user_prompt=task
        ...         )
        ...         return {"result": response}
        ...
        ...     def get_system_prompt(self) -> str:
        ...         return "You are a helpful AI assistant."
    """
    
    def __init__(self, config: AgentConfig, provider: AIProvider):
        """Initialize the agent.
        
        Args:
            config: Agent configuration
            provider: AI provider instance
        """
        self.config = config
        self.provider = provider
        self._validate()
    
    def _validate(self) -> None:
        """Validate agent configuration and provider."""
        if not self.config.name:
            from src.exceptions import ConfigurationError
            raise ConfigurationError("Agent name cannot be empty")
        
        if not self.config.capabilities:
            from src.exceptions import ConfigurationError
            raise ConfigurationError("Agent must have at least one capability")
        
        # Validate provider configuration
        self.provider.validate_config()
    
    @abstractmethod
    def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the agent's primary task.
        
        Args:
            task: Task specification with required parameters
            
        Returns:
            Dictionary with execution results
            
        Raises:
            TerraformAgentError: If execution fails
        """
        pass
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """Get the system prompt for this agent.
        
        Returns:
            System prompt string
        """
        pass
    
    def get_capabilities(self) -> List[AgentCapability]:
        """Get the list of capabilities this agent supports.
        
        Returns:
            List of AgentCapability enums
        """
        return self.config.capabilities
    
    def can_handle(self, capability: AgentCapability) -> bool:
        """Check if agent can handle a specific capability.
        
        Args:
            capability: Capability to check
            
        Returns:
            True if agent has this capability
        """
        return capability in self.config.capabilities
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get agent metadata.
        
        Returns:
            Dictionary of metadata
        """
        return {
            "name": self.config.name,
            "capabilities": [c.value for c in self.config.capabilities],
            "model": self.config.model,
            "provider": self.provider.get_provider_name(),
            **self.config.metadata,
        }


class AgentResult:
    """Standardized result format for agent execution.
    
    This class provides a consistent way to return results from agents,
    including success/failure status, data, errors, and metadata.
    """
    
    def __init__(
        self,
        success: bool,
        data: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Initialize agent result.
        
        Args:
            success: Whether execution succeeded
            data: Result data (if successful)
            error: Error message (if failed)
            metadata: Additional metadata about execution
        """
        self.success = success
        self.data = data or {}
        self.error = error
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary.
        
        Returns:
            Dictionary representation
        """
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "metadata": self.metadata,
        }
    
    @classmethod
    def success_result(
        cls, data: Dict[str, Any], metadata: Optional[Dict[str, Any]] = None
    ) -> "AgentResult":
        """Create a success result.
        
        Args:
            data: Result data
            metadata: Optional metadata
            
        Returns:
            AgentResult instance
        """
        return cls(success=True, data=data, metadata=metadata)
    
    @classmethod
    def error_result(
        cls, error: str, metadata: Optional[Dict[str, Any]] = None
    ) -> "AgentResult":
        """Create an error result.
        
        Args:
            error: Error message
            metadata: Optional metadata
            
        Returns:
            AgentResult instance
        """
        return cls(success=False, error=error, metadata=metadata)
