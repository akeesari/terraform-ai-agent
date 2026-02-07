"""
Module generator core logic.
"""

import logging
from pathlib import Path
from typing import Optional
import yaml
from jinja2 import Environment, FileSystemLoader, TemplateNotFound
from src.models.module_config import ModuleConfig
from src.models.resource_spec import ResourceSpec
from src.exceptions import (
    ConfigurationError,
    ResourceSpecNotFoundError,
    TemplateRenderError,
    ModuleGenerationError,
)

logger = logging.getLogger(__name__)


class ModuleGenerator:
    """Generates Terraform modules based on specifications.
    
    This class orchestrates the generation of complete Terraform modules
    including core files, examples, and optional enterprise features.
    
    Attributes:
        config: Module generation configuration
        template_dir: Path to Jinja2 template directory
        jinja_env: Jinja2 environment for template rendering
        
    Example:
        >>> generator = ModuleGenerator(config_path="config/default.yaml")
        >>> module_path = generator.generate(
        ...     resource_type="storage-account",
        ...     module_name="my-storage",
        ...     output_dir="./modules"
        ... )
    """

    def __init__(self, config_path: Optional[str] = None):
        """Initialize the module generator.
        
        Args:
            config_path: Optional path to configuration YAML file.
                        If None, uses default configuration.
                        
        Raises:
            ConfigurationError: If configuration file is invalid
        """
        logger.info("Initializing ModuleGenerator")
        self.config = self._load_config(config_path)
        self.template_dir = Path(__file__).parent.parent.parent / "templates"
        
        if not self.template_dir.exists():
            raise ConfigurationError(f"Template directory not found: {self.template_dir}")
            
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        logger.debug(f"Template directory: {self.template_dir}")

    def _load_config(self, config_path: Optional[str]) -> ModuleConfig:
        """Load configuration from file or use defaults.
        
        Args:
            config_path: Path to configuration YAML file
            
        Returns:
            ModuleConfig instance
            
        Raises:
            ConfigurationError: If configuration file cannot be loaded or is invalid
        """
        if config_path:
            try:
                logger.info(f"Loading configuration from {config_path}")
                with open(config_path, "r", encoding="utf-8") as f:
                    config_data = yaml.safe_load(f)
                    return ModuleConfig(**config_data)
            except FileNotFoundError as e:
                raise ConfigurationError(f"Configuration file not found: {config_path}") from e
            except yaml.YAMLError as e:
                raise ConfigurationError(f"Invalid YAML in configuration file: {e}") from e
            except Exception as e:
                raise ConfigurationError(f"Failed to load configuration: {e}") from e
        
        logger.info("Using default configuration")
        return ModuleConfig()

    def generate(
        self,
        resource_type: str,
        module_name: str,
        output_dir: str = "./modules",
        use_ai: bool = False,
        save_spec: bool = False,
    ) -> Path:
        """Generate a complete Terraform module.
        
        Args:
            resource_type: Azure resource type or natural language description
            module_name: Name for the generated module
            output_dir: Directory to write module files
            use_ai: Force AI generation even if spec exists
            save_spec: Save AI-generated spec to templates/ for reuse
            
        Returns:
            Path to the generated module directory
            
        Raises:
            ResourceSpecNotFoundError: If resource type is not supported
            ModuleGenerationError: If module generation fails
        """
        try:
            logger.info(f"Generating module: {module_name} (type: {resource_type})")
            output_path = Path(output_dir) / module_name
            output_path.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Output path: {output_path}")

            resource_spec = self._get_resource_spec(resource_type, use_ai, save_spec)

            # Generate core files
            self._generate_main_tf(output_path, resource_spec)
            self._generate_variables_tf(output_path, resource_spec)
            self._generate_outputs_tf(output_path, resource_spec)
            self._generate_terraform_tf(output_path, resource_spec)
            self._generate_readme_md(output_path, resource_spec)
            self._generate_terraform_docs_yml(output_path, resource_spec)
            
            # Generate examples structure
            self._generate_examples(output_path, resource_spec)
            
            # Generate optional enterprise files
            if resource_spec.diagnostic_settings:
                logger.debug("Generating monitoring.tf")
                self._generate_monitoring_tf(output_path, resource_spec)
            
            if resource_spec.private_endpoint:
                logger.debug("Generating networking.tf")
                self._generate_networking_tf(output_path, resource_spec)

            logger.info(f"Successfully generated module at {output_path}")
            return output_path
            
        except (ResourceSpecNotFoundError, TemplateRenderError) as e:
            raise
        except Exception as e:
            raise ModuleGenerationError(f"Failed to generate module: {e}") from e

    def _get_resource_spec(
        self, resource_type: str, use_ai: bool = False, save_spec: bool = False
    ) -> ResourceSpec:
        """Load resource specification from YAML or generate with AI.
        
        Args:
            resource_type: Azure resource type identifier or natural language description
            use_ai: Force AI generation even if spec exists
            save_spec: Save AI-generated spec to templates/ for reuse
            
        Returns:
            ResourceSpec instance
            
        Raises:
            ResourceSpecNotFoundError: If resource specification doesn't exist and AI fails
        """
        # Normalize resource type to filename
        spec_filename = resource_type.lower().replace(" ", "-")
        spec_path = self.template_dir / "resources" / f"{spec_filename}.yaml"
        
        # Try to load existing spec first (unless use_ai is forced)
        if not use_ai and spec_path.exists():
            try:
                logger.debug(f"Loading existing spec from {spec_path}")
                with open(spec_path, "r", encoding="utf-8") as f:
                    spec_data = yaml.safe_load(f)
                    return ResourceSpec(**spec_data)
            except Exception as e:
                logger.warning(f"Failed to load existing spec, will try AI: {e}")
        
        # Generate with AI
        logger.info(f"Generating specification with AI for: {resource_type}")
        try:
            from src.agent.create_agent import CreateAgent
            from src.exceptions import AIProviderError
            
            agent = CreateAgent()
            spec_dict = agent.generate_resource_spec(
                resource_description=resource_type,
                requirements={
                    "security_level": "high",
                    "enable_monitoring": self.config.enable_diagnostics,
                    "enable_private_endpoint": self.config.enable_private_endpoint,
                }
            )
            
            # Save spec if requested
            if save_spec:
                spec_path.parent.mkdir(parents=True, exist_ok=True)
                with open(spec_path, "w", encoding="utf-8") as f:
                    yaml.dump(spec_dict, f, default_flow_style=False, sort_keys=False)
                logger.info(f"Saved generated spec to {spec_path}")
            
            return ResourceSpec(**spec_dict)
            
        except AIProviderError as e:
            raise ResourceSpecNotFoundError(
                f"Failed to generate spec with AI: {e}\n"
                f"Make sure OPENAI_API_KEY or ANTHROPIC_API_KEY is set in .env"
            ) from e
        except Exception as e:
            raise ResourceSpecNotFoundError(
                f"Failed to generate resource spec: {e}"
            ) from e

    def _generate_main_tf(self, output_path: Path, spec: ResourceSpec) -> None:
        """Generate main.tf file.
        
        Args:
            output_path: Module output directory
            spec: Resource specification
            
        Raises:
            TemplateRenderError: If template rendering fails
        """
        try:
            template = self.jinja_env.get_template("base/main.tf.j2")
            content = template.render(spec=spec)
            (output_path / "main.tf").write_text(content, encoding="utf-8")
            logger.debug("Generated main.tf")
        except TemplateNotFound as e:
            raise TemplateRenderError(f"Template not found: {e}") from e
        except Exception as e:
            raise TemplateRenderError(f"Failed to render main.tf: {e}") from e

    def _generate_variables_tf(self, output_path: Path, spec: ResourceSpec) -> None:
        """Generate variables.tf file.
        
        Args:
            output_path: Module output directory
            spec: Resource specification
            
        Raises:
            TemplateRenderError: If template rendering fails
        """
        try:
            template = self.jinja_env.get_template("base/variables.tf.j2")
            content = template.render(spec=spec)
            (output_path / "variables.tf").write_text(content, encoding="utf-8")
            logger.debug("Generated variables.tf")
        except TemplateNotFound as e:
            raise TemplateRenderError(f"Template not found: {e}") from e
        except Exception as e:
            raise TemplateRenderError(f"Failed to render variables.tf: {e}") from e

    def _generate_outputs_tf(self, output_path: Path, spec: ResourceSpec) -> None:
        """Generate outputs.tf file.
        
        Args:
            output_path: Module output directory
            spec: Resource specification
            
        Raises:
            TemplateRenderError: If template rendering fails
        """
        try:
            template = self.jinja_env.get_template("base/outputs.tf.j2")
            content = template.render(spec=spec)
            (output_path / "outputs.tf").write_text(content, encoding="utf-8")
            logger.debug("Generated outputs.tf")
        except TemplateNotFound as e:
            raise TemplateRenderError(f"Template not found: {e}") from e
        except Exception as e:
            raise TemplateRenderError(f"Failed to render outputs.tf: {e}") from e

    def _generate_terraform_tf(self, output_path: Path, spec: ResourceSpec) -> None:
        """Generate terraform.tf file (provider requirements).
        
        Args:
            output_path: Module output directory
            spec: Resource specification
            
        Raises:
            TemplateRenderError: If template rendering fails
        """
        try:
            template = self.jinja_env.get_template("base/terraform.tf.j2")
            content = template.render(
                azurerm_version=self.config.azurerm_version,
                terraform_version=self.config.terraform_version,
            )
            (output_path / "terraform.tf").write_text(content, encoding="utf-8")
            logger.debug("Generated terraform.tf")
        except TemplateNotFound as e:
            raise TemplateRenderError(f"Template not found: {e}") from e
        except Exception as e:
            raise TemplateRenderError(f"Failed to render terraform.tf: {e}") from e

    def _generate_readme_md(self, output_path: Path, spec: ResourceSpec) -> None:
        """Generate README.md file.
        
        Args:
            output_path: Module output directory
            spec: Resource specification
            
        Raises:
            TemplateRenderError: If template rendering fails
        """
        try:
            template = self.jinja_env.get_template("base/README.md.j2")
            content = template.render(spec=spec)
            (output_path / "README.md").write_text(content, encoding="utf-8")
            logger.debug("Generated README.md")
        except TemplateNotFound as e:
            raise TemplateRenderError(f"Template not found: {e}") from e
        except Exception as e:
            raise TemplateRenderError(f"Failed to render README.md: {e}") from e

    def _generate_terraform_docs_yml(self, output_path: Path, spec: ResourceSpec) -> None:
        """Generate .terraform-docs.yml for documentation generation.
        
        Args:
            output_path: Module output directory
            spec: Resource specification
        """
        content = """formatter: "markdown"
version: ""

output:
  file: README.md
  mode: inject
  template: |-
    <!-- BEGIN_TF_DOCS -->
    {{ .Content }}
    <!-- END_TF_DOCS -->

sort:
  enabled: true
  by: required

settings:
  anchor: true
  color: true
  default: true
  description: true
  escape: true
  hide-empty: false
  html: true
  indent: 2
  lockfile: true
  read-comments: true
  required: true
  sensitive: true
  type: true
"""
        (output_path / ".terraform-docs.yml").write_text(content, encoding="utf-8")
        logger.debug("Generated .terraform-docs.yml")

    def _generate_examples(self, output_path: Path, spec: ResourceSpec) -> None:
        """Generate examples directory structure.
        
        Args:
            output_path: Module output directory
            spec: Resource specification
        """
        examples_dir = output_path / "examples"
        
        # Always generate basic example
        basic_dir = examples_dir / "basic"
        basic_dir.mkdir(parents=True, exist_ok=True)
        self._generate_example_files(basic_dir, spec, "basic")
        logger.debug("Generated examples/basic/")
        
        # Always generate complete example
        complete_dir = examples_dir / "complete"
        complete_dir.mkdir(parents=True, exist_ok=True)
        self._generate_example_files(complete_dir, spec, "complete")
        logger.debug("Generated examples/complete/")

    def _generate_example_files(
        self, example_dir: Path, spec: ResourceSpec, example_type: str
    ) -> None:
        """Generate example configuration files.
        
        Args:
            example_dir: Example directory path
            spec: Resource specification
            example_type: Type of example ("basic" or "complete")
        """
        # main.tf
        main_content = spec.example_usage
        (example_dir / "main.tf").write_text(main_content, encoding="utf-8")
        
        # variables.tf (minimal)
        variables_content = """variable "resource_group_name" {
  description = "Resource group name for the example"
  type        = string
}

variable "location" {
  description = "Azure region for the example"
  type        = string
  default     = "eastus"
}
"""
        (example_dir / "variables.tf").write_text(variables_content, encoding="utf-8")
        
        # terraform.tf
        terraform_content = f"""terraform {{
  required_version = "{self.config.terraform_version}"
  required_providers {{
    azurerm = {{
      source  = "hashicorp/azurerm"
      version = "{self.config.azurerm_version}"
    }}
  }}
}}

provider "azurerm" {{
  features {{}}
}}
"""
        (example_dir / "terraform.tf").write_text(terraform_content, encoding="utf-8")
        
        # outputs.tf
        outputs_content = f"""output "module_output" {{
  description = "Output from the {spec.resource_type} module"
  value       = module.example
}}
"""
        (example_dir / "outputs.tf").write_text(outputs_content, encoding="utf-8")
        
        # README.md
        readme_content = f"""# {example_type.title()} Example

This example demonstrates {example_type} usage of the {spec.display_name} module.

## Usage

```bash
terraform init
terraform plan
terraform apply
```

## Clean Up

```bash
terraform destroy
```
"""
        (example_dir / "README.md").write_text(readme_content, encoding="utf-8")

    def _generate_monitoring_tf(self, output_path: Path, spec: ResourceSpec) -> None:
        """Generate monitoring.tf file for diagnostic settings.
        
        Args:
            output_path: Module output directory
            spec: Resource specification
        """
        content = spec.diagnostic_settings
        if content:
            (output_path / "monitoring.tf").write_text(content, encoding="utf-8")

    def _generate_networking_tf(self, output_path: Path, spec: ResourceSpec) -> None:
        """Generate networking.tf file for private endpoints.
        
        Args:
            output_path: Module output directory
            spec: Resource specification
        """
        content = spec.private_endpoint
        if content:
            (output_path / "networking.tf").write_text(content, encoding="utf-8")
