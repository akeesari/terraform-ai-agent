"""
Anthropic provider implementation.
"""

import os
from typing import Optional
from anthropic import Anthropic
from src.agent.base import AIProvider
from src.exceptions import AIProviderError, ConfigurationError
from src.logger import get_logger

logger = get_logger(__name__)


class AnthropicProvider(AIProvider):
    """Anthropic API provider implementation.
    
    Supports Claude models including Claude 3.5 Sonnet, Opus, etc.
    
    Example:
        >>> provider = AnthropicProvider(
        ...     api_key="sk-ant-...",
        ...     model="claude-3-5-sonnet-20241022"
        ... )
        >>> response = provider.generate(
        ...     system_prompt="You are a helpful assistant.",
        ...     user_prompt="Hello!"
        ... )
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-3-5-sonnet-20241022",
    ):
        """Initialize Anthropic provider.
        
        Args:
            api_key: Anthropic API key (if None, reads from ANTHROPIC_API_KEY env var)
            model: Model name (e.g., "claude-3-5-sonnet-20241022", "claude-3-opus-20240229")
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model
        
        if not self.api_key:
            raise ConfigurationError(
                "Anthropic API key required. Set ANTHROPIC_API_KEY env var or pass api_key parameter."
            )
        
        try:
            self.client = Anthropic(api_key=self.api_key)
            logger.info(f"Initialized Anthropic provider with model: {self.model}")
        except Exception as e:
            raise ConfigurationError(f"Failed to initialize Anthropic client: {e}") from e
    
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ) -> str:
        """Generate a response from Anthropic.
        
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
        try:
            logger.debug(f"Calling Anthropic API with model: {self.model}")
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature,
            )
            
            result = response.content[0].text
            logger.debug(f"Anthropic response received: {len(result)} characters")
            return result
            
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            raise AIProviderError(f"Anthropic generation failed: {e}") from e
    
    def get_provider_name(self) -> str:
        """Get the name of this provider."""
        return "anthropic"
    
    def validate_config(self) -> bool:
        """Validate that provider configuration is correct.
        
        Returns:
            True if configuration is valid
            
        Raises:
            ConfigurationError: If configuration is invalid
        """
        if not self.api_key:
            raise ConfigurationError("Anthropic API key is missing")
        
        if not self.model:
            raise ConfigurationError("Anthropic model name is missing")
        
        logger.debug("Anthropic provider configuration validated")
        return True
