"""
AI agent for Terraform plan analysis.

This agent analyzes terraform plan output and provides:
- Change impact assessment
- Cost estimation
- Risk analysis
- Security implications
- Deployment recommendations
"""

import json
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass

from src.agent.base import BaseAgent, AgentConfig, AgentCapability
from src.agent.prompts import PromptManager
from src.logger import get_logger

logger = get_logger(__name__)


@dataclass
class PlanAnalysis:
    """Structured plan analysis results."""
    
    summary: Dict[str, int]
    changes: list
    risks: list
    cost_impact: Dict[str, Any]
    security_implications: list
    recommendations: Dict[str, Any]


class PlanAgent(BaseAgent):
    """AI agent for intelligent Terraform plan analysis.
    
    This agent analyzes terraform plan output and provides:
    - Change summary (create, update, replace, delete)
    - Risk assessment for destructive changes
    - Cost impact estimation
    - Security implications
    - Deployment recommendations
    
    Example:
        >>> agent = PlanAgent()
        >>> result = agent.execute({
        ...     "task": "analyze",
        ...     "module_path": "./modules/storage-account",
        ...     "environment": "dev",
        ...     "vars_file": "dev.tfvars"
        ... })
    """

    def __init__(
        self,
        model: str = "gpt-4",
        api_key: Optional[str] = None,
        provider: Optional[str] = None,
    ):
        """Initialize the plan agent.
        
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
            name="plan-analyzer",
            capabilities=[
                AgentCapability.PLAN,
                AgentCapability.COST_ESTIMATION,
                AgentCapability.CHANGE_ANALYSIS,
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
        
        logger.info(f"PlanAgent initialized: model={model}")

    def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute plan analysis task.
        
        Args:
            task: Task specification with:
                - task: "analyze"
                - module_path: Path to module
                - environment: Environment name (dev/staging/prod)
                - vars_file: Optional path to tfvars file
                
        Returns:
            Dictionary with analysis results
        """
        try:
            module_path = Path(task["module_path"])
            environment = task.get("environment", "dev")
            vars_file = task.get("vars_file")
            
            logger.info(f"Analyzing plan for {module_path} (env: {environment})")
            
            # Generate tfvars if not provided
            if not vars_file:
                logger.debug("Generating tfvars file")
                vars_file = self._generate_tfvars(module_path, environment)
            
            # Run terraform plan
            logger.debug("Running terraform plan")
            plan_output = self._run_terraform_plan(module_path, vars_file)
            
            # Analyze with AI
            logger.debug("Analyzing plan with AI")
            analysis = self._analyze_plan(plan_output, environment, str(module_path))
            
            logger.info("Plan analysis completed successfully")
            
            return {
                "success": True,
                "data": analysis,
                "metadata": {
                    "module_path": str(module_path),
                    "environment": environment,
                    "vars_file": vars_file,
                },
            }
            
        except Exception as e:
            logger.error(f"Plan analysis failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "metadata": {
                    "module_path": task.get("module_path"),
                    "environment": task.get("environment"),
                },
            }

    def _generate_tfvars(self, module_path: Path, environment: str) -> str:
        """Generate environment-specific tfvars file.
        
        Args:
            module_path: Path to module
            environment: Environment name
            
        Returns:
            Path to generated tfvars file
        """
        # Read variables.tf to understand required variables
        variables_tf_path = module_path / "variables.tf"
        if not variables_tf_path.exists():
            raise FileNotFoundError(f"variables.tf not found in {module_path}")
        
        variables_content = variables_tf_path.read_text(encoding="utf-8")
        
        # Generate simple tfvars based on environment
        tfvars_content = f"""# Generated tfvars for {environment}

# Update these values for your environment
resource_group_name = "rg-{environment}-001"
location            = "eastus"
name                = "example{environment}001"

tags = {{
  Environment = "{environment}"
  ManagedBy   = "Terraform"
}}
"""
        
        # Write tfvars file
        tfvars_path = module_path / f"{environment}.auto.tfvars"
        tfvars_path.write_text(tfvars_content, encoding="utf-8")
        
        logger.info(f"Generated tfvars file: {tfvars_path}")
        return str(tfvars_path)

    def _run_terraform_plan(self, module_path: Path, vars_file: Optional[str]) -> str:
        """Run terraform plan and capture output.
        
        Args:
            module_path: Path to module
            vars_file: Optional path to tfvars file
            
        Returns:
            Plan output as string
        """
        try:
            # Initialize terraform
            init_result = subprocess.run(
                ["terraform", "init", "-backend=false"],
                cwd=str(module_path),
                capture_output=True,
                text=True,
                check=True,
            )
            logger.debug("Terraform init completed")
            
            # Run plan
            plan_cmd = ["terraform", "plan", "-no-color"]
            if vars_file:
                plan_cmd.extend(["-var-file", vars_file])
            
            plan_result = subprocess.run(
                plan_cmd,
                cwd=str(module_path),
                capture_output=True,
                text=True,
            )
            
            if plan_result.returncode != 0:
                logger.warning(f"Terraform plan returned non-zero: {plan_result.returncode}")
                # Return both stdout and stderr for analysis
                return plan_result.stdout + "\n" + plan_result.stderr
            
            return plan_result.stdout
            
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Terraform plan failed: {e.stderr}")
        except FileNotFoundError:
            raise RuntimeError(
                "Terraform CLI not found. Please install Terraform: "
                "https://www.terraform.io/downloads"
            )

    def _analyze_plan(
        self, plan_output: str, environment: str, module_path: str
    ) -> Dict[str, Any]:
        """Analyze plan output with AI.
        
        Args:
            plan_output: Terraform plan output
            environment: Environment name
            module_path: Module path
            
        Returns:
            Structured analysis results
        """
        # Get prompts
        system_template = self.prompt_manager.get_prompt("terraform", "plan_analysis")
        user_template = self.prompt_manager.get_prompt(
            "terraform", "plan_analysis_user_prompt"
        )
        
        # Format user prompt
        user_prompt = user_template.format(
            plan_output=plan_output,
            environment=environment,
            module_path=module_path,
        )
        
        # Call AI provider
        logger.debug("Calling AI provider for plan analysis")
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
        return self.prompt_manager.get_prompt("terraform", "plan_analysis").template
