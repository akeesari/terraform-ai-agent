# Terraform AI Agent - AI Coding Guide

## Project Overview
AI-powered Terraform module generator for Azure infrastructure. Generates production-ready, enterprise-grade Terraform modules with secure-by-default configurations using a template-driven approach with Jinja2.

## Architecture & Data Flow

### Core Components
- **CLI Layer** ([src/cli.py](../src/cli.py)) - Rich-based Click commands: `generate`, `validate`, `list-resources`
- **Generator** ([src/generators/module_generator.py](../src/generators/module_generator.py)) - Orchestrates template rendering via Jinja2
- **Validator** ([src/validators/module_validator.py](../src/validators/module_validator.py)) - Runs `terraform fmt` and `terraform validate`
- **Models** ([src/models/](../src/models/)) - Pydantic schemas for configuration and resource specs
- **Templates** ([templates/](../templates/)) - Jinja2 templates (.j2) and YAML resource specifications

### Generation Flow
1. User runs CLI: `python -m src.cli create --resource storage-account` (name defaults to resource type)
2. `ModuleGenerator` loads config from `config/default.yaml` (or custom path)
3. Reads resource spec from `templates/resources/{resource-type}.yaml` → parses into `ResourceSpec` Pydantic model
4. Renders Jinja2 templates (main.tf.j2, variables.tf.j2, outputs.tf.j2, terraform.tf.j2, README.md.j2)
5. Generates examples structure with basic/ and complete/ subdirectories
6. Writes generated files to `./modules/{resource-type}/`

## Generated Module Structure (Industry Standard)

```
module-name/
├── main.tf                # Main resource definitions
├── variables.tf           # Data sources, locals, and input variables
├── outputs.tf             # Output values
├── terraform.tf           # Provider version constraints
├── README.md              # Module documentation
├── .terraform-docs.yml    # terraform-docs configuration
├── examples/
│   ├── basic/             # Basic usage example (always generated)
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   ├── outputs.tf
│   │   ├── terraform.tf
│   │   └── README.md
│   └── complete/          # Full-featured example (always generated)
│       └── ...
├── monitoring.tf          # Optional: diagnostic settings
└── networking.tf          # Optional: private endpoints
```

## Critical Conventions

### Documentation Standards
- **No icons/emojis in generated files**: When creating or updating `.md` files or any documentation, do NOT use emojis, icons, or special unicode characters (❤️, 🚀, ✅, etc.)
- Keep documentation professional and text-only

### Resource Specification Pattern
Resource specs ([templates/resources/](../templates/resources/)) define the source of truth for generated modules:
- **YAML structure**: `variables`, `outputs`, `locals`, `main_resource_block`, `additional_resources`, `example_usage`
- **HCL blocks are strings**: `main_resource_block: |` contains literal Terraform HCL
- All variables must have: `name`, `type`, `description`, `required`, optional `default` and `validation`
- Outputs include `sensitive: true` for secrets (access keys, connection strings)

### Enterprise Module Patterns (Advanced)
For production-grade modules, support these patterns:
- **Multi-resource with `for_each`**: Single module creates multiple resources from map variable
- **File separation**: Core files are `main.tf`, `variables.tf` (includes data sources and locals), `outputs.tf`, `terraform.tf`. Optional enterprise files: `monitoring.tf`, `networking.tf`
- **Nested child resources**: Secrets, certificates, access policies within parent resource
- **Optional complex objects**: Use Terraform `optional()` for flexible configuration
- **Conditional resources**: Use `for_each` with filters for optional features (diagnostics, private endpoints)
- **Data sources and locals**: Included at top of `variables.tf` for cohesion
- **Lifecycle management**: Include lifecycle blocks for `ignore_changes` on dynamic fields (tags)
- **Examples structure**: Generate `examples/basic/` and `examples/complete/` directories with working configurations
- **Documentation**: Include `.terraform-docs.yml` for automatic documentation generation

Example pattern from [storage-account.yaml](../templates/resources/storage-account.yaml):
```yaml
variables:
  - name: enable_https_traffic_only
    type: bool
    description: Boolean flag which forces HTTPS if enabled.
    default: true
    required: false

main_resource_block: |
  resource "azurerm_storage_account" "this" {
    enable_https_traffic_only = var.enable_https_traffic_only
    # ... rest of HCL block
  }
```

### Security-First Defaults
All modules enforce:
- No hardcoded credentials or resource names
- HTTPS-only traffic (`enable_https_traffic_only: true`)
- Minimum TLS 1.2 (`min_tls_version: TLS1_2`)
- Public access disabled by default (`allow_blob_public_access: false`)
- Blob versioning and soft delete enabled (7 day retention)

### Tagging Strategy
Two-layer tagging via locals block in every resource spec:
```hcl
locals {
  default_tags = {
    ManagedBy = "Terraform"
    Module    = "{module-name}"
  }
  tags = merge(local.default_tags, var.tags)
}
```

### Configuration Hierarchy
1. Hardcoded defaults in `ModuleConfig` ([src/models/module_config.py](../src/models/module_config.py))
2. `config/default.yaml` for project-level settings
3. Custom config via `--config` flag
4. Provider versions: Terraform `>=1.5.0`, AzureRM `~> 3.0`

## Development Workflows

### Running the CLI
```bash
# Generate module (uses resource type as name by default)
python -m src.cli create --resource storage-account

# Generate with custom name
python -m src.cli create --resource storage-account --name my-custom-storage

# Validate module (requires Terraform CLI installed)
python -m src.cli validate --path ./modules/storage-account

# List available resources
python -m src.cli list-resources
```

### Testing
```bash
# Run tests with coverage
pytest  # Uses config from pyproject.toml

# Test config: testpaths = ["tests"], coverage HTML reports
# Tests currently skeletal - expand when implementing new features
```

### Code Formatting
Black with 100 char line length (configured in [pyproject.toml](../pyproject.toml)):
```bash
black src/ tests/
```

### Adding New Resource Types
1. Create `templates/resources/{resource-type}.yaml` following `storage-account.yaml` structure
2. Define all variables with validation rules
3. Write `main_resource_block` with secure defaults
4. Add outputs (mark secrets as `sensitive: true`)
5. Include realistic `example_usage`
6. Test generation: `python -m src.cli create --resource {resource-type} --name test-module`

## AI Integration (Planned)
- **CreateAgent** ([src/agent/create_agent.py](../src/agent/create_agent.py)) - Currently stub implementations
- Intended for natural language → resource spec generation
- Dependencies installed: openai, anthropic, langchain, langchain-openai
- Not yet integrated with generator pipeline

## File Naming & Imports
- Use absolute imports: `from src.models.module_config import ModuleConfig`
- No relative imports across package boundaries
- Entry point: `python -m src.cli` (see `project.scripts` in pyproject.toml)

## What NOT to Change
- Terraform file names: `main.tf`, `variables.tf`, `outputs.tf`, `terraform.tf` are standard conventions
- Resource naming: Always use `resource "azurerm_*" "this"` for single-resource modules
- Pydantic validation: `ModuleConfig` and `ResourceSpec` enforce schema contracts
- Examples structure: Always include `examples/basic/` at minimum
