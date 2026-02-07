# Terraform AI Agent

![Python Version](https://img.shields.io/badge/python-3.10%2B-blue)
![Code Style](https://img.shields.io/badge/code%20style-black-000000.svg)
![Type Checker](https://img.shields.io/badge/type%20checker-mypy-blue)

AI-powered Terraform module generator for Azure infrastructure. Generate production-ready, enterprise-grade Terraform modules from natural language descriptions using Azure OpenAI, OpenAI, or Anthropic.

## Features

### Complete AI-Powered Terraform Lifecycle

**Four specialized AI agents guide you through the entire infrastructure workflow:**

1. **CreateAgent (Generate)**: Natural language → production-ready Terraform modules
   - Describe infrastructure in plain English
   - Generates secure-by-default configurations
   - Optional spec caching for reuse

2. **ValidatorAgent (Validate)**: Intelligent security and compliance auditing
   - 3 validation levels: QUICK, STANDARD, COMPREHENSIVE
   - Security audits, best practices, compliance checks
   - Actionable recommendations with code examples

3. **PlanAgent (Analyze)**: AI-powered change impact analysis
   - Cost estimation and forecasting
   - Risk detection and security implications
   - Change classification (critical/high/medium/low)

4. **DeployAgent (Deploy)**: Safe deployment with AI guidance
   - Pre-deployment validation and approval workflow
   - Manual approval by default (safety-first)
   - Failure analysis with recovery recommendations
   - 10-minute timeout protection

### Core Capabilities

- **Enterprise-Ready**: Secure-by-default (HTTPS, TLS 1.2+, encryption, private endpoints)
- **Multi-Provider AI**: Azure OpenAI (Foundry), OpenAI GPT-4, Anthropic Claude
- **Production-Grade**: Lifecycle management, tagging strategies, monitoring integration
- **Safety Features**: Manual approval required, blocking issues prevention, rollback planning

## Project Structure

```
terraform-ai-agent/
├── src/                           # Core application code
│   ├── agent/
│   │   ├── base.py               # Base abstractions for multi-agent
│   │   ├── config.py             # Configuration management
│   │   ├── prompts.py            # Prompt templates
│   │   ├── create_agent.py       # AI agent with Azure OpenAI/OpenAI/Anthropic support
│   │   ├── validator_agent.py    # AI-powered validation agent
│   │   ├── plan_agent.py         # AI-powered plan analysis agent
│   │   ├── deploy_agent.py       # AI-powered deployment agent
│   │   ├── providers/            # AI provider implementations
│   │   │   ├── openai_provider.py
│   │   │   ├── anthropic_provider.py
│   │   │   └── azure_openai_provider.py
│   │   └── __init__.py
│   ├── generators/
│   │   ├── __init__.py
│   │   └── module_generator.py   # Core module generation logic
│   ├── models/
│   │   ├── __init__.py
│   │   ├── module_config.py      # Pydantic configuration models
│   │   └── resource_spec.py      # Resource specification schemas
│   ├── validators/
│   │   ├── __init__.py
│   │   └── module_validator.py   # Terraform validation logic
│   ├── exceptions.py              # Custom exception classes
│   ├── logger.py                  # Logging infrastructure
│   ├── py.typed                   # PEP 561 type marker
│   ├── __init__.py
│   └── cli.py                     # Click-based CLI interface
├── templates/                     # Jinja2 template files
│   ├── base/
│   │   ├── main.tf.j2            # Main resource template
│   │   ├── variables.tf.j2       # Variables + data sources + locals
│   │   ├── outputs.tf.j2         # Outputs template
│   │   ├── terraform.tf.j2       # Provider requirements
│   │   └── README.md.j2          # Module documentation template
│   └── resources/                # Optional YAML spec cache (AI-generated)
│       ├── storage-account.yaml  # Example cached spec
│       └── virtual-network.yaml  # Example cached spec
├── config/                        # Configuration files
│   ├── default.yaml              # Default generation settings
│   ├── production.yaml           # Production environment config
│   └── README.md
├── modules/                       # Generated Terraform modules (gitignored)
│   ├── azure-key-vault/          # Example generated module
│   └── storage-account/          # Example generated module
├── tests/                         # Test suite
│   ├── __init__.py
│   ├── test_module_generator.py
│   └── test_module_validator.py
├── .github/
│   ├── copilot-instructions.md   # AI coding guidelines
│   └── workflows/
│       └── ci.yml                # GitHub Actions CI/CD pipeline
├── .pre-commit-config.yaml        # Pre-commit hooks configuration
├── .gitignore                     # Git ignore patterns
├── .env.example                   # Environment variables template
├── pyproject.toml                 # Project metadata and dependencies
├── requirements.txt               # Python package dependencies
└── README.md                      # This file
```

## Installation

```bash
# Clone the repository
git clone https://github.com/your-org/terraform-ai-agent.git
cd terraform-ai-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env and add your Azure OpenAI (Microsoft Foundry) credentials
```

## Quick Start

### 1. Set Azure OpenAI Credentials (Microsoft Foundry)

**Option 1: .env file (Recommended)**
```bash
AZURE_OPENAI_API_KEY=your-foundry-api-key
AZURE_OPENAIPI Credentials

```bash
# Azure OpenAI (Microsoft Foundry) - Recommended
AZURE_OPENAI_API_KEY=your-key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=gpt-4

# OR Standard OpenAI
OPENAI_API_KEY=sk-your-key

# OR Anthropic Claude
ANTHROPIC_API_KEY=sk-ant-your-key
```

### 2. Complete Workflow Example

```bash
# Step 1: Generate module from natural language
python -m src.cli create --resource "Azure SQL Database with encryption"

# Step 2: AI-powered validation (security, best practices)
python -m src.cli validate-ai --path ./modules/azure-sql-database --level STANDARD

# Step 3: Analyze deployment plan (changes, costs, risks)
python -m src.cli plan --path ./modules/azure-sql-database --env dev

# Step 4: Deploy with approval workflow (safe)
python -m src.cli apply --path ./modules/azure-sql-database --env dev

# Optional: Save spec for reuse
python -m src.cli create --resource "Key Vault with RBAC" --save-spec

# Optional: Custom module name
python -m src.cli create --resource "Redis Cache" --name my-redis-module
```

## How It Works

### Architecture Overview

The Terraform AI Agent provides a complete infrastructure-as-code lifecycle with four specialized agents:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        TERRAFORM AI AGENT WORKFLOW                          │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│  USER INPUT                                                                 │
│  "Create Azure SQL Database with encryption and private endpoints"         │
└───────────────────────────────────┬─────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  AGENT 1: CreateAgent (GENERATE)                                            │
├─────────────────────────────────────────────────────────────────────────────┤
│  • Natural Language → Terraform Module                                      │
│  • AI Models: GPT-4, Claude, Azure OpenAI                                   │
│  • Template Engine: Jinja2                                                  │
│  • Output: main.tf, variables.tf, outputs.tf, README.md, examples/         │
└───────────────────────────────────┬─────────────────────────────────────────┘
                                    │
                                    ▼
                          ┌─────────────────┐
                          │ Generated Module │
                          │   ./modules/     │
                          │   sql-database/  │
                          └────────┬─────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  AGENT 2: ValidatorAgent (VALIDATE)                                         │
├─────────────────────────────────────────────────────────────────────────────┤
│  • Security Audit (encryption, authentication, network)                     │
│  • Best Practices (naming, tagging, organization)                           │
│  • Compliance Check (HIPAA, PCI-DSS, SOC 2)                                 │
│  • Cost Optimization (SKU, lifecycle policies)                              │
│  • 3 Levels: QUICK (30s) | STANDARD (2min) | COMPREHENSIVE (5min)          │
│                                                                              │
│  Output: Severity-ranked issues (CRITICAL/HIGH/MEDIUM/LOW/INFO)            │
└───────────────────────────────────┬─────────────────────────────────────────┘
                                    │
                              Pass / Fix Issues
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  AGENT 3: PlanAgent (ANALYZE)                                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  • Auto-generates: dev.auto.tfvars / prod.auto.tfvars                       │
│  • Runs: terraform init && terraform plan                                   │
│  • AI Analysis:                                                             │
│    - Change Summary (create/update/replace/delete)                          │
│    - Cost Impact (estimated monthly Δ)                                      │
│    - Risk Assessment (CRITICAL/HIGH/MEDIUM/LOW)                             │
│    - Security Implications (posture changes)                                │
│    - Deployment Recommendations (strategy)                                  │
│                                                                              │
│  Output: JSON with summary, changes[], risks[], cost_impact,                │
│          security_implications[], recommendations                           │
└───────────────────────────────────┬─────────────────────────────────────────┘
                                    │
                              Risk Level Check
                                    │
                      ┌─────────────┼─────────────┐
                      │                           │
                 Low/Medium                  Critical/High
                      │                           │
                      ▼                           ▼
              ┌──────────────┐          ┌──────────────────┐
              │  Auto-Proceed │          │ Requires Approval │
              └───────┬───────┘          └────────┬──────────┘
                      │                           │
                      └──────────┬────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  AGENT 4: DeployAgent (DEPLOY)                                              │
├─────────────────────────────────────────────────────────────────────────────┤
│  • Pre-Deployment Validation:                                               │
│    ✓ Check blocking issues (quota, conflicts, auth)                         │
│    ✓ Display pre-deployment checklist                                       │
│    ✓ Show rollback plan & monitoring requirements                           │
│                                                                              │
│  • Approval Gate:                                                           │
│    [Manual Approval Required] ←─ Default (Safety-First)                     │
│    [--auto-approve flag]      ←─ CI/CD Pipelines                            │
│                                                                              │
│  • Deployment Execution:                                                    │
│    terraform apply -auto-approve (with 10-min timeout)                      │
│                                                                              │
│  • If Failure Detected:                                                     │
│    ├─ AI Failure Analysis (categorize: CONFIG/AUTH/QUOTA/NETWORK/etc)      │
│    ├─ Root Cause Identification                                             │
│    ├─ Impact Assessment (partial deployment, data loss risk)                │
│    ├─ Immediate Recovery Actions (priority: CRITICAL/HIGH/MEDIUM)           │
│    ├─ Rollback Steps (if needed)                                            │
│    └─ Prevention Recommendations                                            │
└───────────────────────────────────┬─────────────────────────────────────────┘
                                    │
                                    ▼
                          ┌─────────────────┐
                          │ SUCCESS          │
                          │ Infrastructure   │
                          │ Deployed         │
                          └──────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│  SAFETY FEATURES (Throughout Workflow)                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│  - Manual Approval by Default          - Secure-by-Default Config          │
│  - Blocking Issues Prevention          - 10-Minute Timeout Protection       │
│  - Pre-Deployment Checklist            - Rollback Planning                  │
│  - AI Failure Analysis                 - Cost Estimation                    │
│  - Secrets Marked Sensitive            - Terraform Native Operations        │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│  AI PROVIDERS (Auto-Detected)                                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  Azure OpenAI (Foundry)  │  OpenAI          │  Anthropic Claude            │
│  GPT-4, GPT-4o           │  GPT-4, GPT-3.5  │  Claude 3.5 Sonnet          │
│  AZURE_OPENAI_API_KEY    │  OPENAI_API_KEY  │  ANTHROPIC_API_KEY          │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Agent Details

### Agent 1: CreateAgent (Generate)

Converts natural language descriptions into production-ready Terraform modules.

**Input**: `"Azure Storage Account with private endpoints and encryption"`

**Output**: Complete module with:
- `main.tf` - Resource definitions with secure defaults
- `variables.tf` - Input variables with validation
- `outputs.tf` - Exposed values (secrets marked sensitive)
- `terraform.tf` - Provider requirements
- `README.md` - Auto-generated documentation
- `examples/` - Working usage examples

**AI Models**: GPT-4, Claude, or Azure OpenAI (auto-detected from credentials)

---

### Agent 2: ValidatorAgent (Validate)

Performs intelligent security audits and best practice reviews.

**Validation Categories**:
- Security (encryption, authentication, network exposure)
- Best Practices (naming, tagging, resource organization)
- Compliance (HIPAA, PCI-DSS, SOC 2 readiness)
- Cost Optimization (SKU recommendations, lifecycle policies)
- Reliability (availability zones, redundancy, backups)

**Output**: Severity-ranked issues with code recommendations

---

### Agent 3: PlanAgent (Analyze)

Analyzes terraform plan output to predict deployment impact.

**Analysis Includes**:
- **Change Summary**: Resources to create/update/replace/delete
- **Cost Impact**: Estimated monthly cost change with confidence level
- **Risk Assessment**: Change risk classification (CRITICAL/HIGH/MEDIUM/LOW)
- **Security Implications**: Security posture changes
- **Deployment Strategy**: Recommendations (direct, blue-green, approval required)

**Auto-generates tfvars** for each environment (dev, staging, prod)

---

### Agent 4: DeployAgent (Deploy)

Safely deploys infrastructure with AI-guided approval workflow.

**Pre-Deployment Validation**:
1. Checks for blocking issues (missing credentials, quota limits, conflicts)
2. Displays warnings and pre-deployment checklist
3. Shows rollback plan and estimated rollback time
4. Requires manual approval (unless `--auto-approve` flag used)

**Safety Features**:
- **Manual approval by default** - prevents accidental deployments
- **Blocking issues** - stops deployment if critical problems detected
- **10-minute timeout** - prevents hanging terraform processes
- **Failure analysis** - AI categorizes failures and provides recovery steps

**If Deployment Fails**:
- Categorizes failure (CONFIGURATION, AUTHENTICATION, QUOTA, etc.)
- Identifies root cause
- Assesses impact (partial deployment, data loss risk)
- Provides immediate recovery actions with priority levels
- Recommends rollback steps if needed

## Usage

### Generate Modules

```bash
# Natural language description
python -m src.cli create --resource "Storage Account with lifecycle policies"

# Custom module name
python -m src.cli create --resource "Redis Cache" --name my-redis

# Force AI generation (bypass cached specs)
python -m src.cli create --resource storage-account --use-ai

# Save generated spec for reuse
python -m src.cli create --resource "Container Registry" --save-spec
```

### Validate Modules

```bash
# Basic validation (terraform fmt/validate only)
python -m src.cli validate --path ./modules/my-module

# AI-powered validation with 3 levels:

# QUICK: Essential checks only (30s)
python -m src.cli validate-ai --path ./modules/my-module --level QUICK

# STANDARD: Comprehensive security audit (2-3 min) [DEFAULT]
python -m src.cli validate-ai --path ./modules/my-module --level STANDARD

# COMPREHENSIVE: Full review + cost optimization (5+ min)
python -m src.cli validate-ai --path ./modules/my-module --level COMPREHENSIVE

# Output formats:

# Table format (default)
python -m src.cli validate-ai --path ./modules/my-module --format table

# Detailed with code recommendations
python -m src.cli validate-ai --path ./modules/my-module --format detailed

# JSON for automation
python -m src.cli validate-ai --path ./modules/my-module --format json

# Show all issues including INFO level
python -m src.cli validate-ai --path ./modules/my-module --show-all
```

### Analyze Deployment Plans

```bash
# Auto-generate tfvars and analyze plan
python -m src.cli plan --path ./modules/my-module --env dev

# AI analyzes:
# - Change summary (create/update/replace/delete)
# - Cost impact (estimated monthly change)
# - Risk assessment (CRITICAL/HIGH/MEDIUM/LOW)
# - Security implications
# - Deployment recommendations

# Use custom tfvars file
python -m src.cli plan --path ./modules/my-module --vars-file prod.tfvars

# Output formats:

# Summary format (default) - quick metrics table
python -m src.cli plan --path ./modules/my-module --env dev --format summary

# Detailed format - full analysis with recommendations
python -m src.cli plan --path ./modules/my-module --env dev --format detailed

# JSON format - for CI/CD automation
python -m src.cli plan --path ./modules/my-module --env dev --format json

# Environment-specific plans
python -m src.cli plan --path ./modules/my-module --env prod --format detailed
```

### Deploy Infrastructure

```bash
# Deploy with interactive approval (RECOMMENDED for production)
python -m src.cli apply --path ./modules/my-module --env dev

# AI validates deployment:
# - Checks for blocking issues (prevents deployment if found)
# - Displays pre-deployment checklist
# - Shows rollback plan and monitoring requirements
# - Requires manual approval before proceeding

# Auto-approve for CI/CD pipelines (use with caution)
python -m src.cli apply --path ./modules/my-module --env prod --auto-approve

# Deploy with custom tfvars
python -m src.cli apply --path ./modules/my-module --vars-file prod.tfvars --auto-approve

# Output formats:

# Summary format (default) - resource counts and duration
python -m src.cli apply --path ./modules/my-module --env dev --format summary

# Detailed format - full deployment analysis
python -m src.cli apply --path ./modules/my-module --env dev --format detailed

# JSON format - for automation and logging
python -m src.cli apply --path ./modules/my-module --env dev --format json --auto-approve

# If deployment fails:
# - AI analyzes the failure (CONFIGURATION, AUTHENTICATION, etc.)
# - Provides root cause analysis
# - Shows immediate recovery actions
# - Recommends rollback steps if needed
# - Suggests prevention measures
```

### List Available Resources

```bash
python -m src.cli list-resources
```

## Generated Module Structure

```
module-name/
├── main.tf                # Core resource definitions
├── variables.tf           # Data sources, locals, input variables
├── outputs.tf             # Output values with sensitivity markers
├── terraform.tf           # Provider version constraints
├── README.md              # Auto-generated documentation
├── .terraform-docs.yml    # terraform-docs configuration
├── examples/
│   ├── basic/             # Minimal usage example
│   └── complete/          # Full-featured example
├── monitoring.tf          # Optional: diagnostic settings
└── networking.tf          # Optional: private endpoints
```

## Common Use Cases

### Platform Engineering Teams

```bash
# Generate standardized modules for self-service
python -m src.cli create --resource "Azure Kubernetes Service with monitoring" --save-spec

# Validate all modules in repository
for module in modules/*; do
  python -m src.cli validate-ai --path "$module" --level STANDARD --format json > "$module/validation-report.json"
done

# CI/CD integration
python -m src.cli plan --path ./modules/aks --env prod --format json | jq '.summary.total_changes'
```

### DevOps/SRE Teams

```bash
# Quick infrastructure prototyping
python -m src.cli create --resource "Redis Cache with geo-replication"
python -m src.cli validate-ai --path ./modules/redis-cache --level QUICK

# Change impact analysis before deployment
python -m src.cli plan --path ./modules/database --env prod --format detailed

# Safe production deployments
python -m src.cli apply --path ./modules/database --env prod  # Requires manual approval
```

### Security/Compliance Teams

```bash
# Comprehensive security audits
python -m src.cli validate-ai --path ./modules/storage-account --level COMPREHENSIVE --format detailed

# Check for compliance violations
python -m src.cli validate-ai --path ./modules/* --show-all | grep "CRITICAL"

# Review deployment risks
python -m src.cli plan --path ./modules/app-service --env prod --format detailed | grep "security_implications"
```

### Cost Optimization

```bash
# Estimate cost impact before deployment
python -m src.cli plan --path ./modules/vm-scale-set --env prod --format json | jq '.cost_impact'

# Validate cost optimization best practices
python -m src.cli validate-ai --path ./modules/database --level COMPREHENSIVE | grep "cost"
```

## Configuration

Edit `config/default.yaml` to customize:

- Terraform/AzureRM versions
- Default tags
- Security policies
- Module naming conventions

## Architecture & Safety Features

### Multi-Agent System

The tool uses a **four-agent architecture** aligned with the standard Terraform workflow:

```
┌───────────────────────────────────────────────────────────────────────┐
│                     COMPONENT ARCHITECTURE                            │
└───────────────────────────────────────────────────────────────────────┘

                         ┌─────────────────┐
                         │   CLI Layer     │
                         │   (src/cli.py)  │
                         └────────┬─────────┘
                                  │
                    ┌─────────────┼─────────────┐
                    │                           │
         ┌──────────▼──────────┐     ┌──────────▼──────────┐
         │  ModuleGenerator    │     │   ModuleValidator   │
         │  (Orchestrator)     │     │   (Basic Checks)    │
         └──────────┬──────────┘     └─────────────────────┘
                    │
         ┌──────────┼──────────────────┬──────────────────┐
         │          │                  │                  │
    ┌────▼─────┐ ┌──▼──────────┐ ┌────▼─────┐ ┌─────────▼────┐
    │Terraform │ │ Validator   │ │  Plan    │ │    Apply     │
    │  Agent   │ │   Agent     │ │  Agent   │ │    Agent     │
    └────┬─────┘ └──┬──────────┘ └────┬─────┘ └─────────┬────┘
         │          │                  │                  │
         └──────────┼──────────────────┼──────────────────┘
                    │
              ┌─────▼─────┐
              │  BaseAgent│
              │ (Abstract)│
              └─────┬─────┘
                    │
         ┌──────────┼──────────────┐
         │          │              │
    ┌────▼─────┐ ┌──▼──────┐ ┌────▼────────┐
    │  OpenAI  │ │Anthropic│ │Azure OpenAI │
    │ Provider │ │Provider │ │  Provider   │
    └──────────┘ └─────────┘ └─────────────┘
         │          │              │
         └──────────┼──────────────┘
                    │
              ┌─────▼─────┐
              │   AI API  │
              │ (GPT-4,   │
              │  Claude)  │
              └───────────┘

┌───────────────────────────────────────────────────────────────────────┐
│  DATA FLOW                                                            │
├───────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  User Input → CLI → Agent → AI Provider → AI Model → Response        │
│                ↓                                                      │
│           Template Engine (Jinja2)                                    │
│                ↓                                                      │
│           Generated Files (main.tf, variables.tf, etc.)               │
│                ↓                                                      │
│           Validation/Analysis                                         │
│                ↓                                                      │
│           Terraform Execution                                         │
│                                                                       │
└───────────────────────────────────────────────────────────────────────┘
```

Each agent is specialized and independent, using:
- **Base abstractions** (`BaseAgent`, `AgentCapability`, `AgentResult`) for consistency
- **Prompt management** (`PromptManager`) for maintainability and version control
- **Provider abstraction** for multi-AI support (OpenAI, Anthropic, Azure OpenAI)
- **Configuration management** (`AgentRuntimeConfig`) for flexible deployment

### Safety-First Design

**Approval Workflow**:
- Manual approval required by default
- `--auto-approve` flag for CI/CD pipelines
- Blocking issues prevent deployment
- Pre-deployment checklist validation

**Failure Recovery**:
- AI analyzes terraform errors
- Categorizes failure type
- Provides immediate recovery actions
- Shows rollback steps if needed
- Recommends prevention measures

**Timeout Protection**:
- 10-minute timeout for `terraform apply`
- Prevents hung processes
- Graceful failure handling

**State Management**:
- Never modifies state files directly
- Uses native terraform state operations
- Rollback plan includes state considerations

### AI Provider Support

The tool automatically detects and uses the configured AI provider:

| Provider | Models | Auto-Detection |
|----------|--------|----------------|
| **Azure OpenAI** (Foundry) | GPT-4, GPT-4o, GPT-4 Turbo | `AZURE_OPENAI_API_KEY` environment variable |
| **OpenAI** | GPT-4, GPT-4o, GPT-3.5 Turbo | `OPENAI_API_KEY` environment variable |
| **Anthropic** | Claude 3.5 Sonnet, Claude 3 Opus | `ANTHROPIC_API_KEY` environment variable or `claude` in model name |

All agents use **temperature 0.1-0.2** for consistent, deterministic outputs.

## License

MIT License

## Contributing

Contributions welcome! Please open an issue or submit a pull request.