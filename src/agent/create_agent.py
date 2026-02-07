"""
AI agent for generating Terraform modules.

This agent uses the new base abstractions for multi-agent compatibility
while maintaining backward compatibility with the existing API.
"""

import os
import yaml
from typing import Dict, Any, Optional, Literal, List
from pathlib import Path

from src.agent.base import BaseAgent, AgentConfig, AgentCapability, AgentResult
from src.agent.providers import OpenAIProvider, AnthropicProvider, AzureOpenAIProvider
from src.agent.prompts import PromptManager
from src.agent.config import AgentRuntimeConfig, ConfigurationManager
from src.exceptions import AIProviderError, ConfigurationError
from src.logger import get_logger

logger = get_logger(__name__)


class CreateAgent(BaseAgent):
    """AI agent for intelligent Terraform module generation.
    
    This agent has been refactored to use the new base abstractions while
    maintaining 100% backward compatibility with the existing API.
    
    Supports OpenAI, Anthropic, and Azure OpenAI (Microsoft Foundry) providers.
    Provider is auto-detected from the model name or environment variables.
    
    Examples:
        # Legacy API (still works)
        agent = CreateAgent(model="gpt-4o")
        spec = agent.generate_resource_spec("storage account", {...})
        
        # New API with configuration
        config = AgentRuntimeConfig.from_env()
        agent = CreateAgent.from_config(config)
        result = agent.execute({"task": "generate", "resource": "..."})
    """

    PROVIDER_TYPE = Literal["openai", "anthropic", "azure"]

    def __init__(
        self,
        model: str = "gpt-4",
        api_key: Optional[str] = None,
        provider: Optional[PROVIDER_TYPE] = None,
    ):
        """Initialize the AI agent (legacy constructor for backward compatibility).
        
        Args:
            model: Model name (e.g., "gpt-4o", "claude-3-5-sonnet-20241022")
            api_key: API key for the provider (if None, reads from env vars)
            provider: Explicit provider selection ("openai", "anthropic", or "azure")
        """
        logger.info(f"Initializing CreateAgent with model: {model}")
        
        # Detect provider
        provider_type = provider or self._detect_provider(model)
        
        # For Azure OpenAI, use deployment name from environment if available
        if provider_type == "azure" and os.getenv("AZURE_OPENAI_DEPLOYMENT"):
            model = os.getenv("AZURE_OPENAI_DEPLOYMENT")
        
        # Create provider instance
        ai_provider = self._create_provider(provider_type, model, api_key)
        
        # Create agent configuration
        agent_config = AgentConfig(
            name="terraform-generator",
            capabilities=[
                AgentCapability.RESOURCE_GENERATION,
                AgentCapability.MODULE_ENHANCEMENT,
                AgentCapability.DOCUMENTATION,
            ],
            model=model,
            temperature=0.2,
            max_tokens=4096,
        )
        
        # Initialize base agent
        super().__init__(config=agent_config, provider=ai_provider)
        
        # Initialize prompt manager
        self.prompt_manager = PromptManager()
        
        logger.info(
            f"CreateAgent initialized successfully: "
            f"provider={ai_provider.get_provider_name()}, model={model}"
        )

    @classmethod
    def from_config(cls, runtime_config: AgentRuntimeConfig) -> "CreateAgent":
        """Create agent from runtime configuration.
        
        Args:
            runtime_config: Configuration object
            
        Returns:
        Returns:
            CreateAgent instance
            
        Example:
            >>> config = AgentRuntimeConfig.from_env()
            >>> agent = CreateAgent.from_config(config)
        """
        return cls(
            model=runtime_config.model,
            api_key=runtime_config.api_key,
            provider=runtime_config.provider_type,
        )

    def _detect_provider(self, model: str) -> str:
        """Auto-detect provider from model name or environment variables."""
        # Check for Azure OpenAI environment variables
        if os.getenv("AZURE_OPENAI_API_KEY") or os.getenv("AZURE_OPENAI_ENDPOINT"):
            logger.debug("Detected Azure OpenAI provider from environment")
            return "azure"
        
        if "claude" in model.lower():
            logger.debug(f"Detected Anthropic provider from model name: {model}")
            return "anthropic"
        elif "gpt" in model.lower() or "o1" in model.lower():
            # Check if it's Azure OpenAI or standard OpenAI
            if os.getenv("AZURE_OPENAI_API_KEY"):
                logger.debug("Detected Azure OpenAI provider from API key")
                return "azure"
            logger.debug(f"Detected OpenAI provider from model name: {model}")
            return "openai"
        else:
            # Default to Azure if Azure credentials are present
            if os.getenv("AZURE_OPENAI_API_KEY"):
                logger.debug("Defaulting to Azure OpenAI provider")
                return "azure"
            logger.debug("Defaulting to OpenAI provider")
            return "openai"

    def _create_provider(
        self, provider_type: str, model: str, api_key: Optional[str]
    ):
        """Create the appropriate AI provider instance."""
        try:
            # Normalize provider type
            if provider_type == "azure-openai":
                provider_type = "azure"
            
            if provider_type == "openai":
                return OpenAIProvider(api_key=api_key, model=model)
            elif provider_type == "azure":
                return AzureOpenAIProvider(
                    api_key=api_key,
                    deployment=model,
                )
            elif provider_type == "anthropic":
                return AnthropicProvider(api_key=api_key, model=model)
            else:
                raise ConfigurationError(f"Unknown provider type: {provider_type}")
        except Exception as e:
            logger.error(f"Failed to create provider: {e}")
            raise

    def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the agent's primary task (new BaseAgent API).
        
        Args:
            task: Task specification with:
                - task: "generate" or "enhance"
                - resource_description: Resource description (for generate)
                - requirements: Requirements dict (for generate)
                - module_path: Module path (for enhance)
                - enhancements: List of enhancements (for enhance)
            
        Returns:
            Dictionary with execution results
            
        Example:
            >>> result = agent.execute({
            ...     "task": "generate",
            ...     "resource_description": "Storage Account",
            ...     "requirements": {"security_level": "high"}
            ... })
        """
        task_type = task.get("task", "generate")
        
        try:
            if task_type == "generate":
                spec = self.generate_resource_spec(
                    resource_description=task["resource_description"],
                    requirements=task.get("requirements", {}),
                )
                return AgentResult.success_result(
                    data={"spec": spec},
                    metadata={"task": "generate"},
                ).to_dict()
            
            elif task_type == "enhance":
                suggestions = self.enhance_module(
                    module_path=Path(task["module_path"]),
                    enhancements=task.get("enhancements", []),
                )
                return AgentResult.success_result(
                    data=suggestions,
                    metadata={"task": "enhance"},
                ).to_dict()
            
            else:
                raise ValueError(f"Unknown task type: {task_type}")
        
        except Exception as e:
            logger.error(f"Task execution failed: {e}")
            return AgentResult.error_result(
                error=str(e),
                metadata={"task": task_type},
            ).to_dict()

    def get_system_prompt(self) -> str:
        """Get the system prompt for this agent.
        
        Returns:
            System prompt string
        """
        return self.prompt_manager.get_prompt(
            "terraform", "resource_spec_generation"
        ).template

    def generate_resource_spec(
        self,
        resource_description: str,
        requirements: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Generate a resource specification from natural language (legacy API).
        
        Args:
            resource_description: Natural language description of the resource
            requirements: Additional requirements (security, compliance, etc.)
            
        Returns:
            Dictionary matching ResourceSpec structure
            
        Example:
            spec = agent.generate_resource_spec(
                resource_description="Secure storage account for medical data",
                requirements={
                    "security_level": "high",
                    "compliance": ["HIPAA"],
                    "enable_encryption": True
                }
            )
        """
        try:
            logger.info(f"Generating resource spec for: {resource_description}")
            
            # Get prompts from prompt manager
            system_template = self.prompt_manager.get_prompt(
                "terraform", "resource_spec_generation"
            )
            user_template = self.prompt_manager.get_prompt(
                "terraform", "resource_spec_user_prompt"
            )
            
            # Format user prompt
            req_text = "\n".join(f"- {k}: {v}" for k, v in requirements.items())
            user_prompt = user_template.format(
                resource_description=resource_description,
                requirements=req_text,
            )
            
            # Call AI provider
            logger.debug("Calling AI provider for spec generation")
            response = self.provider.generate(
                system_prompt=system_template.template,
                user_prompt=user_prompt,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
            )
            
            # Extract YAML from response (handles markdown code blocks)
            yaml_content = self._extract_yaml(response)
            spec_dict = yaml.safe_load(yaml_content)
            
            logger.info("Resource spec generated successfully")
            logger.debug(f"Generated spec keys: {list(spec_dict.keys())}")
            
            return spec_dict
        except Exception as e:
            logger.error(f"Resource spec generation failed: {e}")
            raise AIProviderError(f"AI generation failed: {e}") from e

    def enhance_module(
        self,
        module_path: Path,
        enhancements: List[str],
    ) -> Dict[str, Any]:
        """Enhance an existing module with AI suggestions (legacy API).
        
        Args:
            module_path: Path to the existing Terraform module
            enhancements: List of enhancement requests
            
        Returns:
            Dictionary with suggested changes
            
        Example:
            results = agent.enhance_module(
                module_path=Path("./modules/my-storage"),
                enhancements=[
                    "Add lifecycle policies",
                    "Enable monitoring",
                    "Add cost optimization"
                ]
            )
        """
        logger.info(f"Enhancing module: {module_path}")
        
        # Read existing module files
        main_tf = (module_path / "main.tf").read_text()
        variables_tf = (module_path / "variables.tf").read_text()
        
        # Get prompts from prompt manager
        system_template = self.prompt_manager.get_prompt(
            "terraform", "module_enhancement"
        )
        user_template = self.prompt_manager.get_prompt(
            "terraform", "module_enhancement_user_prompt"
        )
        
        # Format user prompt
        enhancements_text = "\n".join(f"- {e}" for e in enhancements)
        user_prompt = user_template.format(
            main_tf=main_tf,
            variables_tf=variables_tf,
            enhancements=enhancements_text,
        )
        
        # Call AI provider
        logger.debug("Calling AI provider for module enhancement")
        response = self.provider.generate(
            system_prompt=system_template.template,
            user_prompt=user_prompt,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )
        
        logger.info("Module enhancement completed successfully")
        
        return {
            "suggestions": response,
            "enhancements_requested": enhancements,
        }

    def _extract_yaml(self, response: str) -> str:
        """Extract YAML content from markdown code blocks."""
        # Remove markdown code fences if present
        lines = response.strip().split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines[-1].startswith("```"):
            lines = lines[:-1]
        return "\n".join(lines)

