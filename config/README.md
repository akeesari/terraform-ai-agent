# Configuration Files

This directory contains configuration files for the Terraform AI Agent.

## Files

- **default.yaml** - Default configuration used when no config is specified
- **production.yaml** - Production-grade configuration with enhanced security

## Usage

Specify a configuration file when generating modules:

```bash
python -m src.cli create --resource storage-account --name my-module --config config/production.yaml
```

## Configuration Options

### terraform_version
Required Terraform version constraint.

**Example:** `>=1.5.0`

### azurerm_version
AzureRM provider version constraint.

**Example:** `~> 3.0`

### naming_prefix
Prefix to apply to all resource names. Set to `null` for no prefix.

**Example:** `prod`, `dev`, `test`

### default_tags
Tags to apply to all resources by default.

**Example:**
```yaml
default_tags:
  ManagedBy: "Terraform"
  Environment: "Production"
  CostCenter: "IT"
```

### enable_diagnostics
Enable diagnostic settings by default for supported resources.

**Values:** `true` or `false`

### enable_private_endpoint
Enable private endpoint configuration by default for supported resources.

**Values:** `true` or `false`

## Creating Custom Configurations

Create a new YAML file in this directory with your custom settings:

```yaml
terraform_version: ">=1.6.0"
azurerm_version: "~> 3.0"

naming_prefix: "myorg"

default_tags:
  ManagedBy: "Terraform"
  Environment: "Development"
  Team: "Platform Engineering"

enable_diagnostics: true
enable_private_endpoint: false
```
