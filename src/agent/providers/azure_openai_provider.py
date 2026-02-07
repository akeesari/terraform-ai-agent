"""
Azure OpenAI (Microsoft Foundry) provider implementation.
"""

import os
from typing import Optional
from openai import AzureOpenAI
from src.agent.base import AIProvider
from src.exceptions import AIProviderError, ConfigurationError
from src.logger import get_logger

logger = get_logger(__name__)


class AzureOpenAIProvider(AIProvider):
    """Azure OpenAI (Microsoft Foundry) provider implementation.
    
    Supports Azure OpenAI deployments with models like GPT-4, GPT-4o, etc.
    
    Example:
        >>> provider = AzureOpenAIProvider(
        ...     api_key="...",
        ...     endpoint="https://your-resource.openai.azure.com/",
        ...     deployment="gpt-4o",
        ...     api_version="2024-02-15-preview"
        ... )
        >>> response = provider.generate(
        ...     system_prompt="You are a helpful assistant.",
        ...     user_prompt="Hello!"
        ... )
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        deployment: Optional[str] = None,
        api_version: str = "2024-06-01",
    ):
        """Initialize Azure OpenAI provider.
        
        Args:
            api_key: Azure OpenAI API key (if None, reads from AZURE_OPENAI_API_KEY)
            endpoint: Azure OpenAI endpoint (if None, reads from AZURE_OPENAI_ENDPOINT)
            deployment: Deployment name (if None, reads from AZURE_OPENAI_DEPLOYMENT)
            api_version: API version to use
        """
        self.api_key = api_key or os.getenv("AZURE_OPENAI_API_KEY")
        self.endpoint = endpoint or os.getenv("AZURE_OPENAI_ENDPOINT")
        self.deployment = deployment or os.getenv("AZURE_OPENAI_DEPLOYMENT")
        self.api_version = api_version or os.getenv("AZURE_OPENAI_API_VERSION", "2024-06-01")
        
        if not self.api_key:
            raise ConfigurationError(
                "Azure OpenAI API key required. Set AZURE_OPENAI_API_KEY env var."
            )
        
        if not self.endpoint:
            raise ConfigurationError(
                "Azure OpenAI endpoint required. Set AZURE_OPENAI_ENDPOINT env var "
                "(e.g., https://your-resource.openai.azure.com/)"
            )
        
        if not self.deployment:
            raise ConfigurationError(
                "Azure OpenAI deployment name required. Set AZURE_OPENAI_DEPLOYMENT env var."
            )
        
        try:
            self.client = AzureOpenAI(
                api_key=self.api_key,
                azure_endpoint=self.endpoint,
                api_version=self.api_version,
            )
            logger.info(
                f"Initialized Azure OpenAI provider: deployment={self.deployment}, "
                f"endpoint={self.endpoint}, api_version={self.api_version}"
            )
        except Exception as e:
            raise ConfigurationError(f"Failed to initialize Azure OpenAI client: {e}") from e
    
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ) -> str:
        """Generate a response from Azure OpenAI.
        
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
            logger.debug(f"Calling Azure OpenAI API with deployment: {self.deployment}")
            response = self.client.chat.completions.create(
                model=self.deployment,  # For Azure, this is the deployment name
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            
            result = response.choices[0].message.content
            logger.debug(f"Azure OpenAI response received: {len(result)} characters")
            return result
            
        except Exception as e:
            logger.error(f"Azure OpenAI API error: {e}")
            raise AIProviderError(f"Azure OpenAI generation failed: {e}") from e
    
    def get_provider_name(self) -> str:
        """Get the name of this provider."""
        return "azure-openai"
    
    def validate_config(self) -> bool:
        """Validate that provider configuration is correct.
        
        Returns:
            True if configuration is valid
            
        Raises:
            ConfigurationError: If configuration is invalid
        """
        if not self.api_key:
            raise ConfigurationError("Azure OpenAI API key is missing")
        
        if not self.endpoint:
            raise ConfigurationError("Azure OpenAI endpoint is missing")
        
        if not self.deployment:
            raise ConfigurationError("Azure OpenAI deployment name is missing")
        
        # Validate endpoint format
        if not self.endpoint.startswith("https://"):
            raise ConfigurationError(
                f"Azure OpenAI endpoint must start with https://: {self.endpoint}"
            )
        
        logger.debug("Azure OpenAI provider configuration validated")
        return True
