"""
Custom exceptions for Terraform AI Agent.
"""

from typing import Optional, Dict, Any


class TerraformAgentError(Exception):
    """Base exception for all Terraform AI Agent errors.
    
    Attributes:
        message: Error message
        context: Optional context dictionary with additional error information
    """

    def __init__(self, message: str, context: Optional[Dict[str, Any]] = None):
        """Initialize the exception.
        
        Args:
            message: Error message
            context: Optional context dictionary
        """
        super().__init__(message)
        self.message = message
        self.context = context or {}


class ConfigurationError(TerraformAgentError):
    """Raised when configuration is invalid or missing.
    
    Example:
        >>> raise ConfigurationError(
        ...     "Missing API key",
        ...     context={"provider": "openai", "env_var": "OPENAI_API_KEY"}
        ... )
    """

    pass


class ResourceSpecNotFoundError(TerraformAgentError):
    """Raised when a resource specification cannot be found."""

    pass


class TemplateRenderError(TerraformAgentError):
    """Raised when template rendering fails."""

    pass


class ValidationError(TerraformAgentError):
    """Raised when module validation fails."""

    pass


class TerraformNotFoundError(TerraformAgentError):
    """Raised when Terraform CLI is not found or not installed."""

    pass


class AIProviderError(TerraformAgentError):
    """Base exception for AI provider errors.
    
    This is a base class for provider-specific errors.
    """

    pass


class OpenAIError(AIProviderError):
    """Raised when OpenAI API encounters an error.
    
    Example:
        >>> raise OpenAIError(
        ...     "Rate limit exceeded",
        ...     context={"model": "gpt-4o", "retry_after": 60}
        ... )
    """

    pass


class AnthropicError(AIProviderError):
    """Raised when Anthropic API encounters an error."""

    pass


class AzureOpenAIError(AIProviderError):
    """Raised when Azure OpenAI API encounters an error.
    
    Example:
        >>> raise AzureOpenAIError(
        ...     "Deployment not found",
        ...     context={"deployment": "gpt-4o", "endpoint": "https://..."}
        ... )
    """

    pass


class ProviderTimeoutError(AIProviderError):
    """Raised when AI provider request times out."""

    pass


class ProviderRateLimitError(AIProviderError):
    """Raised when AI provider rate limit is exceeded.
    
    Attributes:
        retry_after: Number of seconds to wait before retrying
    """

    def __init__(
        self,
        message: str,
        retry_after: Optional[int] = None,
        context: Optional[Dict[str, Any]] = None,
    ):
        """Initialize rate limit error.
        
        Args:
            message: Error message
            retry_after: Seconds to wait before retrying
            context: Optional context dictionary
        """
        super().__init__(message, context)
        self.retry_after = retry_after


class ModuleGenerationError(TerraformAgentError):
    """Raised when module generation fails."""

    pass


class PromptError(TerraformAgentError):
    """Raised when prompt template or formatting fails."""

    pass


class CacheError(TerraformAgentError):
    """Raised when caching operations fail."""

    pass
