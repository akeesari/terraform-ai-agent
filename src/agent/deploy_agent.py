"""
AI agent for Terraform deployment (apply) operations.

This agent handles:
- Deployment validation and readiness checks
- Interactive approval workflow for risky changes
- Terraform apply execution with monitoring
- Failure analysis and recovery recommendations
- Rollback planning
"""

import json
import subprocess
import time
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass

from src.agent.base import BaseAgent, AgentConfig, AgentCapability
from src.agent.prompts import PromptManager
from src.logger import get_logger

logger = get_logger(__name__)


@dataclass
class DeploymentResult:
    """Structured deployment results."""
    
    success: bool
    resources_created: int
    resources_updated: int
    resources_destroyed: int
    duration_seconds: float
    rollback_required: bool
    error_message: Optional[str] = None


class DeployAgent(BaseAgent):
    """AI agent for intelligent Terraform deployment.
    
    This agent handles terraform apply with:
    - Pre-deployment validation
    - Interactive approval for destructive changes
    - Deployment monitoring
    - Failure analysis and recovery guidance
    - Rollback planning
    
    Example:
        >>> agent = DeployAgent()
        >>> result = agent.execute({
        ...     "task": "apply",
        ...     "module_path": "./modules/storage-account",
        ...     "environment": "dev",
        ...     "auto_approve": False
        ... })
    """

    def __init__(
        self,
        model: str = "gpt-4",
        api_key: Optional[str] = None,
        provider: Optional[str] = None,
    ):
        """Initialize the apply agent.
        
        Args:
            model: AI model to use
            api_key: API key for AI provider
            provider: Provider type (openai, anthropic, azure)
        """
        # Import here to avoid circular dependency
        from src.agent.create_agent import CreateAgent
        
        # Create a temporary CreateAgent to get provider
        temp_agent = CreateAgent(model=model, api_key=api_key, provider=provider)
        
        # Create agent configuration
        agent_config = AgentConfig(
            name="deployment-manager",
            capabilities=[
                AgentCapability.DEPLOYMENT,
                AgentCapability.ROLLBACK,
                AgentCapability.STATE_MANAGEMENT,
                AgentCapability.SECURITY_AUDIT,
            ],
            model=model,
            temperature=0.1,  # Low temperature for consistent analysis
            max_tokens=4096,
        )
        
        # Initialize base agent
        super().__init__(config=agent_config, provider=temp_agent.provider)
        
        # Initialize prompt manager
        self.prompt_manager = PromptManager()
        
        logger.info(f"DeployAgent initialized: model={model}")

    def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute deployment task.
        
        Args:
            task: Task specification with:
                - task: "apply"
                - module_path: Path to module
                - environment: Environment name (dev/staging/prod)
                - auto_approve: Skip confirmation (default: False)
                - vars_file: Optional path to tfvars file
                - plan_analysis: Optional pre-computed plan analysis
                
        Returns:
            Dictionary with deployment results
        """
        try:
            module_path = Path(task["module_path"])
            environment = task.get("environment", "dev")
            auto_approve = task.get("auto_approve", False)
            vars_file = task.get("vars_file")
            plan_analysis = task.get("plan_analysis")
            
            logger.info(f"Starting deployment: {module_path} (env: {environment})")
            
            # Validate deployment readiness
            logger.debug("Validating deployment readiness")
            validation = self._validate_deployment(
                module_path, environment, plan_analysis
            )
            
            # Check for blocking issues
            if not validation.get("deployment_ready", False):
                blocking_issues = validation.get("blocking_issues", [])
                error_msg = "Deployment blocked: " + ", ".join(
                    [issue["title"] for issue in blocking_issues]
                )
                logger.error(error_msg)
                return {
                    "success": False,
                    "error": error_msg,
                    "validation": validation,
                    "metadata": {"module_path": str(module_path), "environment": environment},
                }
            
            # Require approval if needed and not auto-approved
            if not auto_approve:
                approval_needed = validation.get("approval_recommendation", {}).get(
                    "requires_manual_approval", True
                )
                if approval_needed:
                    logger.info("Manual approval required")
                    return {
                        "success": False,
                        "error": "Manual approval required. Use --auto-approve to proceed.",
                        "validation": validation,
                        "approval_required": True,
                        "metadata": {"module_path": str(module_path), "environment": environment},
                    }
            
            # Run terraform apply
            logger.info("Executing terraform apply")
            start_time = time.time()
            
            result = self._run_terraform_apply(module_path, vars_file, auto_approve)
            
            duration = time.time() - start_time
            
            if result["success"]:
                logger.info(f"Deployment successful ({duration:.1f}s)")
                return {
                    "success": True,
                    "data": {
                        "deployment": result,
                        "duration_seconds": duration,
                        "validation": validation,
                    },
                    "metadata": {
                        "module_path": str(module_path),
                        "environment": environment,
                    },
                }
            else:
                # Handle failure
                logger.error(f"Deployment failed: {result.get('error')}")
                failure_analysis = self._analyze_failure(
                    module_path, environment, result.get("error", "")
                )
                
                return {
                    "success": False,
                    "error": result.get("error"),
                    "data": {
                        "deployment": result,
                        "failure_analysis": failure_analysis,
                        "duration_seconds": duration,
                    },
                    "metadata": {
                        "module_path": str(module_path),
                        "environment": environment,
                    },
                }
            
        except Exception as e:
            logger.error(f"Deployment execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "metadata": {
                    "module_path": task.get("module_path"),
                    "environment": task.get("environment"),
                },
            }

    def _validate_deployment(
        self,
        module_path: Path,
        environment: str,
        plan_analysis: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Validate deployment readiness with AI.
        
        Args:
            module_path: Path to module
            environment: Environment name
            plan_analysis: Optional pre-computed plan analysis
            
        Returns:
            Validation results
        """
        # Get prompts
        system_template = self.prompt_manager.get_prompt("terraform", "apply_validation")
        user_template = self.prompt_manager.get_prompt(
            "terraform", "apply_validation_user_prompt"
        )
        
        # Prepare context
        if plan_analysis:
            changes_summary = f"{plan_analysis['summary']['total_changes']} changes"
            risk_level = "HIGH" if plan_analysis['summary']['resources_to_delete'] > 0 or plan_analysis['summary']['resources_to_replace'] > 0 else "MEDIUM" if plan_analysis['summary']['total_changes'] > 0 else "LOW"
            plan_text = json.dumps(plan_analysis, indent=2)
        else:
            changes_summary = "Unknown (no plan provided)"
            risk_level = "UNKNOWN"
            plan_text = "No plan analysis available"
        
        # Format user prompt
        user_prompt = user_template.format(
            environment=environment,
            module_path=str(module_path),
            changes_summary=changes_summary,
            risk_level=risk_level,
            plan_analysis=plan_text,
        )
        
        # Call AI provider
        logger.debug("Calling AI provider for deployment validation")
        response = self.provider.generate(
            system_prompt=system_template.template,
            user_prompt=user_prompt,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )
        
        # Extract and parse JSON
        validation_json = self._extract_json(response)
        
        return validation_json

    def _run_terraform_apply(
        self,
        module_path: Path,
        vars_file: Optional[str],
        auto_approve: bool,
    ) -> Dict[str, Any]:
        """Run terraform apply.
        
        Args:
            module_path: Path to module
            vars_file: Optional path to tfvars file
            auto_approve: Skip interactive approval
            
        Returns:
            Apply results
        """
        try:
            # Run apply
            apply_cmd = ["terraform", "apply", "-no-color"]
            
            if auto_approve:
                apply_cmd.append("-auto-approve")
            
            if vars_file:
                apply_cmd.extend(["-var-file", vars_file])
            
            logger.debug(f"Running command: {' '.join(apply_cmd)}")
            
            apply_result = subprocess.run(
                apply_cmd,
                cwd=str(module_path),
                capture_output=True,
                text=True,
                timeout=600,  # 10 minute timeout
            )
            
            if apply_result.returncode == 0:
                # Parse output for resource counts
                output = apply_result.stdout
                resources_created = output.count(" created")
                resources_updated = output.count(" updated")
                resources_destroyed = output.count(" destroyed")
                
                return {
                    "success": True,
                    "resources_created": resources_created,
                    "resources_updated": resources_updated,
                    "resources_destroyed": resources_destroyed,
                    "output": output,
                }
            else:
                return {
                    "success": False,
                    "error": apply_result.stderr or apply_result.stdout,
                    "return_code": apply_result.returncode,
                }
            
        except subprocess.TimeoutExpired:
            logger.error("Terraform apply timed out after 10 minutes")
            return {
                "success": False,
                "error": "Terraform apply timed out after 10 minutes",
            }
        except FileNotFoundError:
            return {
                "success": False,
                "error": "Terraform CLI not found. Please install Terraform.",
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Unexpected error: {str(e)}",
            }

    def _analyze_failure(
        self,
        module_path: Path,
        environment: str,
        error_output: str,
    ) -> Dict[str, Any]:
        """Analyze deployment failure with AI.
        
        Args:
            module_path: Path to module
            environment: Environment name
            error_output: Terraform error output
            
        Returns:
            Failure analysis with recovery recommendations
        """
        # Get prompts
        system_template = self.prompt_manager.get_prompt(
            "terraform", "deployment_failure_analysis"
        )
        user_template = self.prompt_manager.get_prompt(
            "terraform", "deployment_failure_user_prompt"
        )
        
        # Get state status
        try:
            state_cmd = subprocess.run(
                ["terraform", "state", "list"],
                cwd=str(module_path),
                capture_output=True,
                text=True,
                timeout=30,
            )
            state_status = (
                state_cmd.stdout
                if state_cmd.returncode == 0
                else f"Error: {state_cmd.stderr}"
            )
        except Exception as e:
            state_status = f"Could not retrieve state: {e}"
        
        # Format user prompt
        user_prompt = user_template.format(
            environment=environment,
            module_path=str(module_path),
            error_output=error_output,
            state_status=state_status,
        )
        
        # Call AI provider
        logger.debug("Calling AI provider for failure analysis")
        response = self.provider.generate(
            system_prompt=system_template.template,
            user_prompt=user_prompt,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )
        
        # Extract and parse JSON
        analysis_json = self._extract_json(response)
        
        return analysis_json

    def _extract_json(self, response: str) -> Dict[str, Any]:
        """Extract JSON from AI response.
        
        Args:
            response: AI response text
            
        Returns:
            Parsed JSON object
        """
        # Remove markdown code fences if present
        lines = response.strip().split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        
        json_text = "\n".join(lines).strip()
        
        try:
            return json.loads(json_text)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}")
            logger.debug(f"Response text: {json_text[:500]}")
            raise ValueError(f"AI response was not valid JSON: {e}")

    def get_system_prompt(self) -> str:
        """Get the system prompt for this agent.
        
        Returns:
            System prompt string
        """
        return self.prompt_manager.get_prompt("terraform", "apply_validation").template
