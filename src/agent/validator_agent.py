"""
AI-powered validator for Terraform modules.

This agent performs intelligent validation beyond syntax checking:
- Security audits (encryption, network access, secrets)
- Best practices (naming, tagging, lifecycle)
- Compliance checks (CIS, Azure Security Baseline)
- Cost optimization suggestions
- Reliability and HA recommendations
"""

import json
import re
from pathlib import Path
from typing import Dict, Any, List, Optional, Literal
from dataclasses import dataclass

from src.agent.base import BaseAgent, AgentConfig, AgentCapability, AgentResult
from src.agent.providers import AzureOpenAIProvider, OpenAIProvider, AnthropicProvider
from src.agent.prompts import PromptManager
from src.exceptions import ValidationError, AIProviderError
from src.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ValidationIssue:
    """Represents a validation issue found in the module."""
    
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
    category: Literal["SECURITY", "BEST_PRACTICE", "COST", "COMPLIANCE", "RELIABILITY", "CODE_QUALITY"]
    title: str
    location: str
    description: str
    current_code: Optional[str] = None
    recommended_code: Optional[str] = None
    reason: Optional[str] = None
    references: List[str] = None
    
    def __post_init__(self):
        if self.references is None:
            self.references = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "severity": self.severity,
            "category": self.category,
            "title": self.title,
            "location": self.location,
            "description": self.description,
            "current_code": self.current_code,
            "recommended_code": self.recommended_code,
            "reason": self.reason,
            "references": self.references,
        }


class ValidatorAgent(BaseAgent):
    """AI-powered validator for Terraform modules.
    
    This agent analyzes Terraform modules and provides intelligent feedback on:
    - Security vulnerabilities and misconfigurations
    - Azure best practices and patterns
    - Cost optimization opportunities
    - Compliance with standards (CIS, Azure Security Baseline)
    - Code quality and documentation
    
    Examples:
        >>> validator = ValidatorAgent()
        >>> result = validator.execute({
        ...     "task": "validate",
        ...     "module_path": "./modules/storage-account",
        ...     "validation_level": "COMPREHENSIVE"
        ... })
        >>> print(f"Found {len(result['data']['issues'])} issues")
    """
    
    VALIDATION_LEVELS = Literal["QUICK", "STANDARD", "COMPREHENSIVE"]
    
    def __init__(
        self,
        model: str = "gpt-4o",
        api_key: Optional[str] = None,
        provider: Optional[str] = None,
    ):
        """Initialize the validator agent.
        
        Args:
            model: Model name (e.g., "gpt-4o", "claude-3-5-sonnet-20241022")
            api_key: API key for the provider (if None, reads from env vars)
            provider: Explicit provider selection ("openai", "anthropic", or "azure")
        """
        logger.info("Initializing ValidatorAgent")
        
        # Detect provider
        import os
        if provider is None:
            if os.getenv("AZURE_OPENAI_API_KEY"):
                provider = "azure"
            elif os.getenv("ANTHROPIC_API_KEY"):
                provider = "anthropic"
            else:
                provider = "openai"
        
        # Create provider instance
        if provider == "azure":
            deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", model)
            ai_provider = AzureOpenAIProvider(api_key=api_key, deployment=deployment)
        elif provider == "anthropic":
            ai_provider = AnthropicProvider(api_key=api_key, model=model)
        else:
            ai_provider = OpenAIProvider(api_key=api_key, model=model)
        
        # Create agent configuration
        agent_config = AgentConfig(
            name="terraform-validator",
            capabilities=[
                AgentCapability.VALIDATION,
                AgentCapability.CODE_REVIEW,
                AgentCapability.SECURITY_AUDIT,
                AgentCapability.COMPLIANCE_CHECK,
                AgentCapability.COST_OPTIMIZATION,
            ],
            model=model,
            temperature=0.1,  # Lower temperature for consistent validation
            max_tokens=4096,
        )
        
        # Initialize base agent
        super().__init__(config=agent_config, provider=ai_provider)
        
        # Initialize prompt manager
        self.prompt_manager = PromptManager()
        
        logger.info(
            f"ValidatorAgent initialized: provider={ai_provider.get_provider_name()}, "
            f"model={model}"
        )
    
    def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute validation task.
        
        Args:
            task: Task specification with:
                - task: "validate"
                - module_path: Path to Terraform module
                - validation_level: "QUICK" | "STANDARD" | "COMPREHENSIVE"
                - include_terraform_validate: bool (default True)
            
        Returns:
            Dictionary with validation results
            
        Example:
            >>> result = validator.execute({
            ...     "task": "validate",
            ...     "module_path": "./modules/storage-account",
            ...     "validation_level": "STANDARD"
            ... })
        """
        try:
            module_path = Path(task["module_path"])
            validation_level = task.get("validation_level", "STANDARD").upper()
            include_terraform = task.get("include_terraform_validate", True)
            
            logger.info(f"Validating module: {module_path} (level: {validation_level})")
            
            if not module_path.exists():
                return AgentResult.error_result(
                    error=f"Module path does not exist: {module_path}",
                    metadata={"task": "validate"},
                ).to_dict()
            
            # Read module files
            module_files = self._read_module_files(module_path)
            
            # AI-powered validation
            ai_issues = self._validate_with_ai(module_files, validation_level)
            
            # Terraform validate (optional)
            terraform_issues = []
            if include_terraform:
                terraform_issues = self._run_terraform_validate(module_path)
            
            # Combine results
            all_issues = ai_issues + terraform_issues
            
            # Calculate summary
            summary = self._calculate_summary(all_issues)
            
            logger.info(
                f"Validation complete: {len(all_issues)} issues found "
                f"(Critical: {summary['critical']}, High: {summary['high']})"
            )
            
            return AgentResult.success_result(
                data={
                    "issues": [issue.to_dict() for issue in all_issues],
                    "summary": summary,
                    "module_path": str(module_path),
                    "validation_level": validation_level,
                },
                metadata={"task": "validate"},
            ).to_dict()
            
        except Exception as e:
            logger.error(f"Validation failed: {e}")
            return AgentResult.error_result(
                error=str(e),
                metadata={"task": "validate"},
            ).to_dict()
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for this agent."""
        return self.prompt_manager.get_prompt("terraform", "module_validation").template
    
    def _read_module_files(self, module_path: Path) -> Dict[str, str]:
        """Read all relevant files from the module."""
        files = {}
        
        # Core files
        for filename in ["main.tf", "variables.tf", "outputs.tf", "terraform.tf"]:
            file_path = module_path / filename
            if file_path.exists():
                files[filename] = file_path.read_text(encoding="utf-8")
            else:
                files[filename] = ""
        
        # Optional enterprise files
        for filename in ["monitoring.tf", "networking.tf"]:
            file_path = module_path / filename
            if file_path.exists():
                files[filename] = file_path.read_text(encoding="utf-8")
        
        # README
        readme_path = module_path / "README.md"
        if readme_path.exists():
            files["README.md"] = readme_path.read_text(encoding="utf-8")
        
        logger.debug(f"Read {len(files)} files from {module_path}")
        return files
    
    def _validate_with_ai(
        self, module_files: Dict[str, str], validation_level: str
    ) -> List[ValidationIssue]:
        """Use AI to validate the module."""
        try:
            # Get prompts
            system_template = self.prompt_manager.get_prompt("terraform", "module_validation")
            user_template = self.prompt_manager.get_prompt(
                "terraform", "module_validation_user_prompt"
            )
            
            # Build additional files section
            additional_files = ""
            for filename, content in module_files.items():
                if filename not in ["main.tf", "variables.tf", "outputs.tf"]:
                    if content:
                        additional_files += f"\n=== {filename} ===\n{content}\n"
            
            # Format user prompt
            user_prompt = user_template.format(
                main_tf=module_files.get("main.tf", "# No main.tf found"),
                variables_tf=module_files.get("variables.tf", "# No variables.tf found"),
                outputs_tf=module_files.get("outputs.tf", "# No outputs.tf found"),
                additional_files=additional_files,
                validation_level=validation_level,
            )
            
            logger.debug("Calling AI provider for validation")
            response = self.provider.generate(
                system_prompt=system_template.template,
                user_prompt=user_prompt,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
            )
            
            # Parse JSON response
            issues_data = self._extract_json(response)
            
            # Convert to ValidationIssue objects
            issues = []
            for issue_dict in issues_data:
                try:
                    issues.append(ValidationIssue(**issue_dict))
                except Exception as e:
                    logger.warning(f"Failed to parse issue: {e}")
                    continue
            
            logger.info(f"AI validation found {len(issues)} issues")
            return issues
            
        except Exception as e:
            logger.error(f"AI validation failed: {e}")
            raise AIProviderError(f"AI validation failed: {e}") from e
    
    def _run_terraform_validate(self, module_path: Path) -> List[ValidationIssue]:
        """Run terraform validate and convert to ValidationIssue format."""
        issues = []
        
        try:
            import subprocess
            
            # Initialize (without backend)
            logger.debug("Running terraform init")
            subprocess.run(
                ["terraform", "init", "-backend=false"],
                cwd=str(module_path),
                capture_output=True,
                timeout=30,
                check=False,
            )
            
            # Run validate
            logger.debug("Running terraform validate")
            result = subprocess.run(
                ["terraform", "validate", "-json"],
                cwd=str(module_path),
                capture_output=True,
                text=True,
                timeout=30,
            )
            
            if result.returncode != 0:
                validation_output = json.loads(result.stdout)
                for diag in validation_output.get("diagnostics", []):
                    severity_map = {"error": "CRITICAL", "warning": "MEDIUM"}
                    issues.append(
                        ValidationIssue(
                            severity=severity_map.get(diag.get("severity", "warning"), "MEDIUM"),
                            category="CODE_QUALITY",
                            title=diag.get("summary", "Terraform validation error"),
                            location=f"{diag.get('range', {}).get('filename', 'unknown')}",
                            description=diag.get("detail", ""),
                            reason="Terraform syntax or configuration error",
                        )
                    )
            
            logger.info(f"Terraform validate found {len(issues)} issues")
            
        except FileNotFoundError:
            logger.warning("Terraform CLI not found, skipping terraform validate")
        except subprocess.TimeoutExpired:
            logger.warning("Terraform validate timed out")
        except Exception as e:
            logger.warning(f"Terraform validate failed: {e}")
        
        return issues
    
    def _extract_json(self, response: str) -> List[Dict[str, Any]]:
        """Extract JSON array from AI response."""
        # Remove markdown code fences if present
        content = response.strip()
        
        # Try to find JSON array in code blocks
        json_match = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", content, re.DOTALL)
        if json_match:
            content = json_match.group(1)
        
        # Try to parse as JSON
        try:
            data = json.loads(content)
            if isinstance(data, list):
                return data
            return [data]
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            # Return empty list rather than failing
            return []
    
    def _calculate_summary(self, issues: List[ValidationIssue]) -> Dict[str, Any]:
        """Calculate summary statistics."""
        summary = {
            "total": len(issues),
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0,
            "info": 0,
            "by_category": {},
        }
        
        for issue in issues:
            # Count by severity
            severity_key = issue.severity.lower()
            if severity_key in summary:
                summary[severity_key] += 1
            
            # Count by category
            category = issue.category
            if category not in summary["by_category"]:
                summary["by_category"][category] = 0
            summary["by_category"][category] += 1
        
        return summary
