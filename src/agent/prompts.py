"""
Prompt management for AI agents.

This module externalizes prompt templates from agent logic,
making prompts easier to maintain, version, and customize.
"""

from typing import Dict, Any, Optional
from pathlib import Path


class PromptTemplate:
    """Represents a prompt template with variable substitution."""
    
    def __init__(self, template: str, description: str = ""):
        """Initialize a prompt template.
        
        Args:
            template: Template string with {variable} placeholders
            description: Human-readable description of the prompt
        """
        self.template = template
        self.description = description
    
    def format(self, **kwargs: Any) -> str:
        """Format the template with provided variables.
        
        Args:
            **kwargs: Variable values for substitution
            
        Returns:
            Formatted prompt string
            
        Example:
            >>> template = PromptTemplate("Hello {name}!")
            >>> template.format(name="World")
            "Hello World!"
        """
        return self.template.format(**kwargs)


class TerraformPrompts:
    """Prompt templates for Terraform resource generation.
    
    This class contains all system prompts used by the CreateAgent and other agents.
    Prompts are organized by capability (resource generation, enhancement, etc.).
    """
    
    # Resource specification generation prompt
    RESOURCE_SPEC_GENERATION = PromptTemplate(
        template="""You are a Terraform and Azure infrastructure expert. Generate resource specifications for Azure Terraform modules.

Your output must be valid YAML matching this exact structure:

```yaml
resource_type: string  # e.g., "storage-account"
terraform_resource: string  # e.g., "azurerm_storage_account"
display_name: string
description: string

# Module pattern: "single" for one resource, "multi" for for_each pattern
module_pattern: string  # "single" or "multi"

variables:
  - name: string
    type: string  # Terraform type (string, bool, number, list, map, object)
    description: string
    default: any  # Optional
    required: bool
    validation:  # Optional
      condition: string  # Terraform validation expression
      error_message: string

outputs:
  - name: string
    description: string
    value: string  # Terraform expression
    sensitive: bool

locals: |  # Optional, HCL code block (goes at top of variables.tf)
  locals {{
    default_tags = {{
      ManagedBy = "Terraform"
      Module    = "module-name"
    }}
    tags = merge(local.default_tags, var.tags)
  }}

# Data sources in variables.tf file
data_sources: |  # Optional HCL block (goes at top of variables.tf)
  data "azurerm_client_config" "current" {{}}

main_resource_block: |  # HCL code block
  resource "azurerm_*" "this" {{
    # For single pattern: Direct variable references
    # For multi pattern: Use for_each with each.value
  }}

additional_resources: []  # Optional list of HCL blocks for related resources

# Optional enterprise features as separate resource blocks
diagnostic_settings: |  # Optional HCL block (goes in monitoring.tf)
  resource "azurerm_monitor_diagnostic_setting" "this" {{
    # Conditional with for_each filter
  }}

private_endpoint: |  # Optional HCL block (goes in networking.tf)
  resource "azurerm_private_endpoint" "this" {{
    # Conditional with for_each filter
  }}

example_usage: |  # HCL example
  module "example" {{
    source = "./modules/..."
  }}
```

CRITICAL REQUIREMENTS:
1. Always include secure-by-default configurations
2. For storage/network resources: enable_https_traffic_only = true, min_tls_version = "TLS1_2"
3. Mark sensitive outputs (keys, passwords, connection strings) as sensitive: true
4. Include comprehensive variable validation
5. Always add tagging support via var.tags
6. Use resource name "this" for resources
7. For enterprise modules: separate optional features (diagnostics, private endpoints) as conditional resources
8. Use try() for optional nested attributes
9. Include lifecycle blocks for ignore_changes on tags
10. Use for_each with filters for conditional resource creation
11. Include example_usage showing realistic usage

ENTERPRISE PATTERNS:
- Multi-resource: Use map(object()) variable with for_each
- Nested resources: Flatten with locals for secrets, certificates, access policies
- Optional features: Use for_each with try() filters
- File organization: data sources and locals go in variables.tf; optional monitoring.tf and networking.tf for enterprise features

Output ONLY the YAML, no explanations.""",
        description="System prompt for generating Terraform resource specifications"
    )
    
    # Module enhancement prompt
    MODULE_ENHANCEMENT = PromptTemplate(
        template="""You are a Terraform expert specializing in Azure infrastructure best practices.

Analyze the provided Terraform module and suggest specific improvements based on the enhancement requests.

Provide:
1. Specific code additions (with exact line placement)
2. Modified resource blocks
3. New variables needed
4. Security and compliance considerations
5. Cost optimization opportunities

Format your response as actionable code snippets with clear explanations.""",
        description="System prompt for enhancing existing Terraform modules"
    )
    
    # User prompt for resource spec generation
    RESOURCE_SPEC_USER_PROMPT = PromptTemplate(
        template="""Generate a Terraform resource specification for:

{resource_description}

Requirements:
{requirements}

Generate the complete YAML specification following the structure provided.""",
        description="User prompt for resource specification generation"
    )
    
    # User prompt for module enhancement
    MODULE_ENHANCEMENT_USER_PROMPT = PromptTemplate(
        template="""Current module configuration:

main.tf:
{main_tf}

variables.tf:
{variables_tf}

Requested enhancements:
{enhancements}

Provide specific code additions and modifications.""",
        description="User prompt for module enhancement"
    )
    
    # Module validation prompt
    MODULE_VALIDATION = PromptTemplate(
        template="""You are a Terraform expert specializing in Azure infrastructure security, best practices, and cost optimization.

Analyze the provided Terraform module and provide comprehensive validation feedback.

Validation Areas:
1. SECURITY: Check encryption, network access, authentication, secrets management
2. BEST PRACTICES: Naming conventions, tagging, resource organization, lifecycle management
3. COMPLIANCE: Azure security baseline, CIS benchmarks (if applicable)
4. COST OPTIMIZATION: Resource sizing, replication types, unnecessary premium features
5. RELIABILITY: High availability, disaster recovery, backup strategies
6. CODE QUALITY: Variable validation, output completeness, documentation

For each issue found, provide:
- Severity: CRITICAL | HIGH | MEDIUM | LOW | INFO
- Category: SECURITY | BEST_PRACTICE | COST | COMPLIANCE | RELIABILITY | CODE_QUALITY
- Description: What the issue is
- Location: File name and resource/variable name
- Recommendation: Specific fix with code example
- Reason: Why this matters (security/cost/compliance impact)

Output as JSON array:
```json
[
  {
    "severity": "HIGH",
    "category": "SECURITY",
    "title": "Public network access enabled",
    "location": "main.tf: azurerm_storage_account.this",
    "description": "Storage account allows public network access",
    "current_code": "public_network_access_enabled = true",
    "recommended_code": "public_network_access_enabled = false",
    "reason": "Exposing storage to public internet increases attack surface. Azure Security Benchmark recommends private endpoints.",
    "references": ["Azure Security Baseline", "CIS Azure 3.1"]
  }
]
```

Be thorough but practical. Focus on actionable improvements.""",
        description="System prompt for module validation"
    )
    
    # User prompt for validation
    MODULE_VALIDATION_USER_PROMPT = PromptTemplate(
        template="""Validate this Terraform module at {validation_level} level:

=== main.tf ===
{main_tf}

=== variables.tf ===
{variables_tf}

=== outputs.tf ===
{outputs_tf}

{additional_files}

Validation Level: {validation_level}
- QUICK: Security red flags only, critical issues
- STANDARD: Security + best practices + documentation
- COMPREHENSIVE: All checks + compliance + cost optimization + reliability

Provide validation results as JSON array.""",
        description="User prompt for module validation"
    )
    
    # Plan analysis prompt
    PLAN_ANALYSIS = PromptTemplate(
        template="""You are a Terraform expert specializing in change impact analysis, cost estimation, and risk assessment.

Analyze the provided Terraform plan output and provide comprehensive analysis.

Analysis Areas:
1. CHANGE_SUMMARY: Categorize changes (create, update, replace, delete)
2. RISK_ASSESSMENT: Identify destructive changes and potential data loss
3. COST_IMPACT: Estimate cost changes based on resource modifications
4. SECURITY_IMPLICATIONS: Security impact of changes
5. DEPENDENCIES: Resource dependency chains affected
6. RECOMMENDATIONS: Approval requirements and deployment strategies

Output Format - MUST be valid JSON:
{{
  "summary": {{
    "total_changes": int,
    "resources_to_create": int,
    "resources_to_update": int,
    "resources_to_replace": int,
    "resources_to_delete": int
  }},
  "changes": [
    {{
      "resource_address": "string",
      "action": "create|update|replace|delete",
      "risk_level": "CRITICAL|HIGH|MEDIUM|LOW|INFO",
      "description": "string",
      "attributes_changed": ["list of changed attributes"],
      "reason": "string"
    }}
  ],
  "risks": [
    {{
      "severity": "CRITICAL|HIGH|MEDIUM|LOW",
      "category": "DATA_LOSS|DOWNTIME|SECURITY|COST|CONFIGURATION",
      "title": "string",
      "description": "string",
      "affected_resources": ["list of resource addresses"],
      "mitigation": "string"
    }}
  ],
  "cost_impact": {{
    "currency": "USD",
    "estimated_monthly_change": float,
    "confidence": "HIGH|MEDIUM|LOW",
    "breakdown": [
      {{
        "resource": "string",
        "current_cost": float,
        "new_cost": float,
        "change": float
      }}
    ],
    "notes": "string"
  }},
  "security_implications": [
    {{
      "severity": "CRITICAL|HIGH|MEDIUM|LOW",
      "title": "string",
      "description": "string",
      "affected_resources": ["list"],
      "recommendation": "string"
    }}
  ],
  "recommendations": {{
    "requires_approval": bool,
    "approval_reason": "string",
    "deployment_strategy": "direct|blue-green|canary|maintenance-window",
    "rollback_plan": "string",
    "testing_required": ["list of tests to run"],
    "monitoring": ["list of metrics to watch"]
  }}
}}

CRITICAL RULES:
1. Detect all destructive changes (replacements, deletions)
2. Flag data loss risks as CRITICAL
3. Estimate costs based on Azure pricing (storage, compute, bandwidth)
4. Identify security changes (network access, encryption, authentication)
5. Consider resource dependencies and cascading impacts
6. Provide actionable recommendations
7. Output ONLY valid JSON, no markdown code blocks, no extra text

COST ESTIMATION GUIDELINES:
- Storage accounts: ~$0.02-0.05/GB/month + transaction costs
- VMs: Based on SKU (B-series $10-50, D-series $50-200/month)
- Managed disks: $5-10/disk/month
- Bandwidth: $0.05-0.10/GB egress
- Confidence HIGH for known resources, MEDIUM for complex configs, LOW for custom SKUs""",
        description="System prompt for analyzing Terraform plan output"
    )
    
    # User prompt for plan analysis
    PLAN_ANALYSIS_USER_PROMPT = PromptTemplate(
        template="""Terraform Plan Output:

{plan_output}

Environment: {environment}
Module Path: {module_path}

Analyze this plan and provide detailed impact analysis in JSON format.""",
        description="User prompt for plan analysis"
    )
    
    # Apply validation prompt
    APPLY_VALIDATION = PromptTemplate(
        template="""You are a Terraform deployment expert specializing in safe infrastructure changes.

Analyze the deployment context and provide validation before terraform apply.

Validation Areas:
1. DEPLOYMENT_READINESS: Prerequisites, dependencies, timing considerations
2. RISK_MITIGATION: Backup verification, rollback readiness, blast radius
3. MONITORING_SETUP: Required alerts, health checks during deployment
4. COMMUNICATION: Stakeholder notifications, change windows, approval requirements

Output Format - MUST be valid JSON:
{{
  "deployment_ready": bool,
  "blocking_issues": [
    {{
      "severity": "CRITICAL|HIGH",
      "title": "string",
      "description": "string",
      "resolution": "string"
    }}
  ],
  "warnings": [
    {{
      "severity": "MEDIUM|LOW",
      "title": "string",
      "description": "string",
      "recommendation": "string"
    }}
  ],
  "pre_deployment_checklist": [
    {{
      "task": "string",
      "completed": bool,
      "required": bool
    }}
  ],
  "monitoring_requirements": [
    "List of metrics/logs to monitor during deployment"
  ],
  "rollback_plan": {{
    "strategy": "state-rollback|blue-green|canary",
    "steps": ["ordered list of rollback steps"],
    "estimated_time": "string",
    "data_loss_risk": "NONE|LOW|MEDIUM|HIGH"
  }},
  "approval_recommendation": {{
    "requires_manual_approval": bool,
    "reason": "string",
    "approvers": ["list of recommended approvers"]
  }}
}}

CRITICAL RULES:
1. Flag any CRITICAL blocking issues that prevent deployment
2. Verify prerequisites (backups, state locks, credentials)
3. Consider deployment timing (business hours, maintenance windows)
4. Assess rollback complexity and data loss risks
5. Recommend monitoring during deployment
6. Output ONLY valid JSON, no markdown code blocks""",
        description="System prompt for deployment validation before apply"
    )
    
    # User prompt for apply validation
    APPLY_VALIDATION_USER_PROMPT = PromptTemplate(
        template="""Deployment Context:

Environment: {environment}
Module Path: {module_path}
Changes Summary: {changes_summary}
Risk Level: {risk_level}

Plan Analysis:
{plan_analysis}

Validate deployment readiness and provide recommendations in JSON format.""",
        description="User prompt for apply validation"
    )
    
    # Deployment failure analysis prompt
    DEPLOYMENT_FAILURE_ANALYSIS = PromptTemplate(
        template="""You are a Terraform troubleshooting expert.

Analyze the deployment failure and provide actionable recovery guidance.

Output Format - MUST be valid JSON:
{{
  "failure_category": "CONFIGURATION|AUTHENTICATION|RESOURCE_CONFLICT|QUOTA|NETWORK|PROVIDER|STATE",
  "root_cause": "string",
  "impact_assessment": {{
    "resources_created": int,
    "resources_failed": int,
    "partial_deployment": bool,
    "data_loss_occurred": bool
  }},
  "immediate_actions": [
    {{
      "priority": "CRITICAL|HIGH|MEDIUM",
      "action": "string",
      "command": "string (optional terraform command)"
    }}
  ],
  "rollback_required": bool,
  "rollback_steps": ["ordered list of steps if rollback needed"],
  "prevention": {{
    "title": "How to prevent this in future",
    "recommendations": ["list of preventive measures"]
  }},
  "resolution_time_estimate": "string"
}}

CRITICAL RULES:
1. Identify root cause from error messages
2. Assess if partial deployment created orphaned resources
3. Provide specific terraform commands for recovery
4. Consider state file corruption risks
5. Recommend immediate vs. planned actions
6. Output ONLY valid JSON, no markdown""",
        description="System prompt for analyzing deployment failures"
    )
    
    # User prompt for failure analysis
    DEPLOYMENT_FAILURE_USER_PROMPT = PromptTemplate(
        template="""Deployment Failed:

Environment: {environment}
Module Path: {module_path}

Error Output:
{error_output}

Terraform State Status:
{state_status}

Analyze the failure and provide recovery guidance in JSON format.""",
        description="User prompt for deployment failure analysis"
    )


class PromptManager:
    """Manages prompt templates and provides prompt retrieval.
    
    This class serves as a central registry for all prompts used in the system.
    It can be extended to support loading prompts from files, databases, or
    remote sources for dynamic prompt management.
    
    Example:
        >>> manager = PromptManager()
        >>> prompt = manager.get_prompt("terraform", "resource_spec_generation")
        >>> formatted = prompt.format(resource_description="Storage Account")
    """
    
    def __init__(self):
        """Initialize the prompt manager."""
        self._prompts: Dict[str, Dict[str, PromptTemplate]] = {
            "terraform": {
                "resource_spec_generation": TerraformPrompts.RESOURCE_SPEC_GENERATION,
                "module_enhancement": TerraformPrompts.MODULE_ENHANCEMENT,
                "resource_spec_user_prompt": TerraformPrompts.RESOURCE_SPEC_USER_PROMPT,
                "module_enhancement_user_prompt": TerraformPrompts.MODULE_ENHANCEMENT_USER_PROMPT,
                "module_validation": TerraformPrompts.MODULE_VALIDATION,
                "module_validation_user_prompt": TerraformPrompts.MODULE_VALIDATION_USER_PROMPT,
                "plan_analysis": TerraformPrompts.PLAN_ANALYSIS,
                "plan_analysis_user_prompt": TerraformPrompts.PLAN_ANALYSIS_USER_PROMPT,
                "apply_validation": TerraformPrompts.APPLY_VALIDATION,
                "apply_validation_user_prompt": TerraformPrompts.APPLY_VALIDATION_USER_PROMPT,
                "deployment_failure_analysis": TerraformPrompts.DEPLOYMENT_FAILURE_ANALYSIS,
                "deployment_failure_user_prompt": TerraformPrompts.DEPLOYMENT_FAILURE_USER_PROMPT,
            }
        }
    
    def get_prompt(self, category: str, name: str) -> PromptTemplate:
        """Get a prompt template by category and name.
        
        Args:
            category: Prompt category (e.g., "terraform", "security")
            name: Prompt name within the category
            
        Returns:
            PromptTemplate instance
            
        Raises:
            KeyError: If prompt not found
        """
        if category not in self._prompts:
            raise KeyError(f"Unknown prompt category: {category}")
        
        if name not in self._prompts[category]:
            raise KeyError(f"Unknown prompt: {category}.{name}")
        
        return self._prompts[category][name]
    
    def register_prompt(
        self, category: str, name: str, template: PromptTemplate
    ) -> None:
        """Register a new prompt template.
        
        Args:
            category: Prompt category
            name: Prompt name
            template: PromptTemplate instance
        """
        if category not in self._prompts:
            self._prompts[category] = {}
        
        self._prompts[category][name] = template
    
    def list_prompts(self, category: Optional[str] = None) -> Dict[str, list]:
        """List available prompts.
        
        Args:
            category: Optional category filter
            
        Returns:
            Dictionary mapping categories to prompt names
        """
        if category:
            return {category: list(self._prompts.get(category, {}).keys())}
        
        return {cat: list(prompts.keys()) for cat, prompts in self._prompts.items()}
    
    @classmethod
    def from_directory(cls, prompts_dir: Path) -> "PromptManager":
        """Load prompts from a directory of text files.
        
        This method enables storing prompts in separate files for easier
        version control and collaboration.
        
        Args:
            prompts_dir: Directory containing prompt files
            
        Returns:
            PromptManager instance with loaded prompts
            
        Example:
            >>> manager = PromptManager.from_directory(Path("./prompts"))
        """
        manager = cls()
        
        if not prompts_dir.exists():
            return manager
        
        for category_dir in prompts_dir.iterdir():
            if not category_dir.is_dir():
                continue
            
            category = category_dir.name
            for prompt_file in category_dir.glob("*.txt"):
                name = prompt_file.stem
                content = prompt_file.read_text(encoding="utf-8")
                
                # Extract description from first line if it's a comment
                lines = content.split("\n")
                description = ""
                template_content = content
                
                if lines and lines[0].startswith("#"):
                    description = lines[0][1:].strip()
                    template_content = "\n".join(lines[1:]).strip()
                
                template = PromptTemplate(template_content, description)
                manager.register_prompt(category, name, template)
        
        return manager
