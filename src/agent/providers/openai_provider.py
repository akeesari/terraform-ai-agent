"""
OpenAI provider implementation.
"""

import os
from typing import Optional
from openai import OpenAI
from src.agent.base import AIProvider
from src.exceptions import AIProviderError, ConfigurationError
from src.logger import get_logger

logger = get_logger(__name__)


class OpenAIProvider(AIProvider):
    """OpenAI API provider implementation.
    
    Supports all OpenAI models including GPT-4, GPT-4o, o1, etc.
    
    Example:
        >>> provider = OpenAIProvider(api_key="sk-...", model="gpt-4o")
        >>> response = provider.generate(
        ...     system_prompt="You are a helpful assistant.",
        ...     user_prompt="Hello!"
        ... )
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o",
        base_url: Optional[str] = None,
    ):
        """Initialize OpenAI provider.
        
        Args:
            api_key: OpenAI API key (if None, reads from OPENAI_API_KEY env var)
            model: Model name (e.g., "gpt-4o", "gpt-4-turbo", "o1-preview")
            base_url: Optional base URL for OpenAI API
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.base_url = base_url
        
        if not self.api_key:
            raise ConfigurationError(
                "OpenAI API key required. Set OPENAI_API_KEY env var or pass api_key parameter."
            )
        
        try:
            self.client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
            )
            logger.info(f"Initialized OpenAI provider with model: {self.model}")
        except Exception as e:
            raise ConfigurationError(f"Failed to initialize OpenAI client: {e}") from e
    
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ) -> str:
        """Generate a response from OpenAI.
        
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
            logger.debug(f"Calling OpenAI API with model: {self.model}")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            
            result = response.choices[0].message.content
            logger.debug(f"OpenAI response received: {len(result)} characters")
            return result
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise AIProviderError(f"OpenAI generation failed: {e}") from e
    
    def get_provider_name(self) -> str:
        """Get the name of this provider."""
        return "openai"
    
    def validate_config(self) -> bool:
        """Validate that provider configuration is correct.
        
        Returns:
            True if configuration is valid
            
        Raises:
            ConfigurationError: If configuration is invalid
        """
        if not self.api_key:
            raise ConfigurationError("OpenAI API key is missing")
        
        if not self.model:
            raise ConfigurationError("OpenAI model name is missing")
        
        logger.debug("OpenAI provider configuration validated")
        return True
