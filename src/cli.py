"""
Command-line interface for Terraform AI Agent.
"""

import sys
from pathlib import Path
import click
from rich.console import Console
from rich.table import Table
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

console = Console()


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """Terraform AI Agent - Generate production-ready Azure Terraform modules."""
    pass


@cli.command()
@click.option("--resource", "-r", required=True, help="Azure resource type or description (e.g., 'storage-account' or 'SQL Database with encryption')")
@click.option("--name", "-n", help="Module name (defaults to resource type)")
@click.option("--output", "-o", default="./modules", help="Output directory")
@click.option("--config", "-c", help="Configuration file path")
@click.option("--use-ai", is_flag=True, help="Force AI generation even if spec exists")
@click.option("--save-spec", is_flag=True, help="Save generated spec to templates/ for reuse")
def create(resource, name, output, config, use_ai, save_spec):
    """Create a new Terraform module using AI or existing templates."""
    from src.generators.module_generator import ModuleGenerator

    console.print("[bold blue]Terraform AI Agent - Module Creator[/bold blue]\n")

    if not resource:
        console.print("[yellow]Please provide --resource parameter[/yellow]")
        sys.exit(1)

    # Use resource type as module name if not provided
    module_name = name or resource.lower().replace(" ", "-")

    try:
        generator = ModuleGenerator(config_path=config)
        module_path = generator.generate(
            resource_type=resource,
            module_name=module_name,
            output_dir=output,
            use_ai=use_ai,
            save_spec=save_spec
        )
        console.print(f"[green]Module created successfully:[/green] {module_path}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {str(e)}")
        sys.exit(1)


@cli.command()
@click.option("--path", "-p", required=True, help="Path to module directory")
def validate(path):
    """Validate a Terraform module (basic terraform fmt/validate only)."""
    from src.validators.module_validator import ModuleValidator

    console.print(f"[bold blue]Validating module:[/bold blue] {path}\n")

    try:
        validator = ModuleValidator()
        results = validator.validate(path)
        
        if results["valid"]:
            console.print("[green]✓ Module is valid[/green]")
        else:
            console.print("[red]✗ Module validation failed[/red]")
            for error in results.get("errors", []):
                console.print(f"  • {error}")
    except Exception as e:
        console.print(f"[red]✗[/red] Error: {str(e)}")
        sys.exit(1)


@cli.command("validate-ai")
@click.option("--path", "-p", required=True, help="Path to module directory")
@click.option(
    "--level",
    "-l",
    type=click.Choice(["QUICK", "STANDARD", "COMPREHENSIVE"], case_sensitive=False),
    default="STANDARD",
    help="Validation level (default: STANDARD)",
)
@click.option(
    "--show-all",
    is_flag=True,
    help="Show all issues including INFO level",
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["table", "json", "detailed"], case_sensitive=False),
    default="table",
    help="Output format (default: table)",
)
def validate_ai(path, level, show_all, format):
    """AI-powered validation with security, best practices, and cost checks."""
    from src.agent.validator_agent import ValidatorAgent
    from rich.table import Table as RichTable
    import json as json_lib

    console.print(f"[bold blue]AI-Powered Module Validation[/bold blue]\n")
    console.print(f"Module: {path}")
    console.print(f"Level: {level}\n")

    try:
        validator = ValidatorAgent()
        result = validator.execute({
            "task": "validate",
            "module_path": path,
            "validation_level": level.upper(),
            "include_terraform_validate": True,
        })

        if not result["success"]:
            console.print(f"[red]✗ Validation failed:[/red] {result['error']}")
            sys.exit(1)

        data = result["data"]
        issues = data["issues"]
        summary = data["summary"]

        # Filter issues if not showing all
        if not show_all:
            issues = [i for i in issues if i["severity"] != "INFO"]

        # Display results based on format
        if format == "json":
            console.print(json_lib.dumps(data, indent=2))
        elif format == "detailed":
            _display_detailed_validation(console, issues, summary)
        else:
            _display_table_validation(console, issues, summary)

        # Exit with error code if critical/high issues found
        if summary["critical"] > 0 or summary["high"] > 0:
            sys.exit(1)

    except Exception as e:
        console.print(f"[red]✗ Error:[/red] {str(e)}")
        sys.exit(1)


def _display_table_validation(console, issues, summary):
    """Display validation results in table format."""
    from rich.table import Table as RichTable
    
    # Summary
    console.print("[bold]Validation Summary[/bold]")
    console.print(f"Total Issues: {summary['total']}")
    console.print(f"  [red]Critical:[/red] {summary['critical']}")
    console.print(f"  [orange1]High:[/orange1] {summary['high']}")
    console.print(f"  [yellow]Medium:[/yellow] {summary['medium']}")
    console.print(f"  [blue]Low:[/blue] {summary['low']}")
    console.print(f"  [dim]Info:[/dim] {summary['info']}\n")

    if not issues:
        console.print("[green]✓ No issues found! Module looks great.[/green]")
        return

    # Issues table
    table = RichTable(show_header=True, header_style="bold magenta")
    table.add_column("Severity", style="bold", width=10)
    table.add_column("Category", width=15)
    table.add_column("Title", width=40)
    table.add_column("Location", width=35)

    severity_colors = {
        "CRITICAL": "red",
        "HIGH": "orange1",
        "MEDIUM": "yellow",
        "LOW": "blue",
        "INFO": "dim",
    }

    for issue in issues:
        severity = issue["severity"]
        color = severity_colors.get(severity, "white")
        table.add_row(
            f"[{color}]{severity}[/{color}]",
            issue["category"],
            issue["title"],
            issue["location"],
        )

    console.print(table)
    console.print(f"\n[dim]Run with --format detailed for full recommendations[/dim]")


def _display_detailed_validation(console, issues, summary):
    """Display validation results in detailed format."""
    # Summary
    console.print("[bold]Validation Summary[/bold]")
    console.print(f"Total Issues: {summary['total']}\n")

    if not issues:
        console.print("[green]✓ No issues found! Module looks great.[/green]")
        return

    # Group by severity
    by_severity = {}
    for issue in issues:
        sev = issue["severity"]
        if sev not in by_severity:
            by_severity[sev] = []
        by_severity[sev].append(issue)

    severity_order = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
    severity_colors = {
        "CRITICAL": "red",
        "HIGH": "orange1",
        "MEDIUM": "yellow",
        "LOW": "blue",
        "INFO": "dim",
    }

    for severity in severity_order:
        if severity not in by_severity:
            continue

        color = severity_colors[severity]
        console.print(f"\n[bold {color}]{severity} Issues ({len(by_severity[severity])})[/bold {color}]")
        console.print("─" * 70)

        for i, issue in enumerate(by_severity[severity], 1):
            console.print(f"\n[bold]{i}. {issue['title']}[/bold]")
            console.print(f"   Category: {issue['category']}")
            console.print(f"   Location: {issue['location']}")
            console.print(f"   {issue['description']}")

            if issue.get("current_code"):
                console.print(f"\n   [dim]Current:[/dim]")
                console.print(f"   {issue['current_code']}")

            if issue.get("recommended_code"):
                console.print(f"\n   [green]Recommended:[/green]")
                console.print(f"   {issue['recommended_code']}")

            if issue.get("reason"):
                console.print(f"\n   [dim]Why:[/dim] {issue['reason']}")

            if issue.get("references"):
                refs = ", ".join(issue["references"])
                console.print(f"   [dim]References:[/dim] {refs}")


@cli.command("plan")
@click.option("--path", "-p", required=True, help="Path to module directory")
@click.option(
    "--env",
    "-e",
    default="dev",
    help="Environment name (dev, staging, prod)",
)
@click.option(
    "--vars-file",
    "-v",
    help="Path to tfvars file (if not provided, will generate)",
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["summary", "detailed", "json"], case_sensitive=False),
    default="summary",
    help="Output format",
)
def plan(path, env, vars_file, format):
    """Analyze Terraform plan with AI (change impact, cost, risks)."""
    from src.agent.plan_agent import PlanAgent
    import json as json_lib
    
    console.print(f"[bold blue]Terraform Plan Analysis[/bold blue]\n")
    console.print(f"Module: {path}")
    console.print(f"Environment: {env}\n")
    
    try:
        agent = PlanAgent()
        result = agent.execute({
            "task": "analyze",
            "module_path": path,
            "environment": env,
            "vars_file": vars_file,
        })
        
        if not result["success"]:
            console.print(f"[red]✗ Analysis failed:[/red] {result['error']}")
            sys.exit(1)
        
        data = result["data"]
        
        # Display results based on format
        if format == "json":
            console.print(json_lib.dumps(data, indent=2))
        elif format == "detailed":
            _display_detailed_plan(console, data)
        else:
            _display_summary_plan(console, data)
        
        # Exit with error code if critical/high risks
        has_critical_risks = any(
            r["severity"] in ["CRITICAL", "HIGH"] for r in data.get("risks", [])
        )
        if has_critical_risks:
            sys.exit(1)
            
    except Exception as e:
        console.print(f"[red]✗ Error:[/red] {str(e)}")
        sys.exit(1)


def _display_summary_plan(console, data):
    """Display plan analysis in summary format."""
    from rich.table import Table as RichTable
    
    summary = data["summary"]
    risks = data.get("risks", [])
    cost_impact = data.get("cost_impact", {})
    recommendations = data.get("recommendations", {})
    
    # Summary
    console.print("[bold]Change Summary[/bold]")
    console.print(f"Total Changes: {summary['total_changes']}")
    console.print(f"  [green]Create:[/green] {summary['resources_to_create']}")
    console.print(f"  [yellow]Update:[/yellow] {summary['resources_to_update']}")
    console.print(f"  [orange1]Replace:[/orange1] {summary['resources_to_replace']}")
    console.print(f"  [red]Delete:[/red] {summary['resources_to_delete']}\n")
    
    # Cost Impact
    if cost_impact:
        monthly_change = cost_impact.get("estimated_monthly_change", 0)
        confidence = cost_impact.get("confidence", "UNKNOWN")
        color = "green" if monthly_change < 0 else "red" if monthly_change > 0 else "dim"
        console.print(f"[bold]Cost Impact[/bold]")
        console.print(f"  [{color}]${abs(monthly_change):.2f}/month {'+' if monthly_change > 0 else '-'}[/{color}]")
        console.print(f"  Confidence: {confidence}\n")
    
    # Risks
    if risks:
        console.print(f"[bold]Risks Found: {len(risks)}[/bold]")
        risk_table = RichTable(show_header=True, header_style="bold magenta")
        risk_table.add_column("Severity", width=10)
        risk_table.add_column("Category", width=15)
        risk_table.add_column("Title", width=50)
        
        severity_colors = {
            "CRITICAL": "red",
            "HIGH": "orange1",
            "MEDIUM": "yellow",
            "LOW": "blue",
        }
        
        for risk in risks[:5]:  # Show top 5
            severity = risk["severity"]
            color = severity_colors.get(severity, "white")
            risk_table.add_row(
                f"[{color}]{severity}[/{color}]",
                risk["category"],
                risk["title"],
            )
        
        console.print(risk_table)
        
        if len(risks) > 5:
            console.print(f"\n[dim]... and {len(risks) - 5} more risks[/dim]")
    
    # Recommendations
    console.print(f"\n[bold]Recommendations[/bold]")
    requires_approval = recommendations.get("requires_approval", False)
    if requires_approval:
        console.print(f"  [red]⚠️ Manual approval required[/red]")
        console.print(f"  Reason: {recommendations.get('approval_reason', 'N/A')}")
    else:
        console.print(f"  [green]✓ No approval required[/green]")
    
    console.print(f"  Strategy: {recommendations.get('deployment_strategy', 'direct')}")
    console.print(f"\n[dim]Run with --format detailed for full analysis[/dim]")


def _display_detailed_plan(console, data):
    """Display plan analysis in detailed format."""
    import json as json_lib
    
    # Summary
    _display_summary_plan(console, data)
    
    # Detailed changes
    changes = data.get("changes", [])
    if changes:
        console.print(f"\n[bold]Detailed Changes ({len(changes)})[/bold]")
        console.print("─" * 70)
        
        for i, change in enumerate(changes, 1):
            risk_color = {
                "CRITICAL": "red",
                "HIGH": "orange1",
                "MEDIUM": "yellow",
                "LOW": "blue",
                "INFO": "dim",
            }.get(change["risk_level"], "white")
            
            console.print(f"\n[bold]{i}. {change['resource_address']}[/bold]")
            console.print(f"   Action: [{risk_color}]{change['action']}[/{risk_color}]")
            console.print(f"   Risk: {change['risk_level']}")
            console.print(f"   {change['description']}")
            
            if change.get("attributes_changed"):
                attrs = ", ".join(change["attributes_changed"])
                console.print(f"   Changed: {attrs}")
    
    # Security Implications
    security = data.get("security_implications", [])
    if security:
        console.print(f"\n[bold]Security Implications ({len(security)})[/bold]")
        console.print("─" * 70)
        
        for i, sec in enumerate(security, 1):
            console.print(f"\n[bold]{i}. {sec['title']}[/bold]")
            console.print(f"   Severity: {sec['severity']}")
            console.print(f"   {sec['description']}")
            console.print(f"   Recommendation: {sec['recommendation']}")
    
    # Testing & Monitoring
    recs = data.get("recommendations", {})
    testing = recs.get("testing_required", [])
    monitoring = recs.get("monitoring", [])
    
    if testing:
        console.print(f"\n[bold]Testing Required[/bold]")
        for test in testing:
            console.print(f"  • {test}")
    
    if monitoring:
        console.print(f"\n[bold]Monitoring[/bold]")
        for metric in monitoring:
            console.print(f"  • {metric}")


@cli.command("apply")
@click.option("--path", "-p", required=True, help="Path to module directory")
@click.option(
    "--env",
    "-e",
    default="dev",
    help="Environment name (dev, staging, prod)",
)
@click.option(
    "--vars-file",
    "-v",
    help="Path to tfvars file",
)
@click.option(
    "--auto-approve",
    is_flag=True,
    help="Skip interactive approval (use with caution)",
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["summary", "detailed", "json"], case_sensitive=False),
    default="summary",
    help="Output format",
)
def apply(path, env, vars_file, auto_approve, format):
    """Deploy Terraform changes (terraform apply) with AI validation."""
    from src.agent.deploy_agent import DeployAgent
    from src.agent.plan_agent import PlanAgent
    import json as json_lib
    
    console.print(f"[bold blue]Terraform Deployment[/bold blue]\n")
    console.print(f"Module: {path}")
    console.print(f"Environment: {env}")
    
    if auto_approve:
        console.print(f"[yellow]⚠️ Auto-approve enabled[/yellow]\n")
    else:
        console.print(f"[dim]Manual approval required[/dim]\n")
    
    try:
        # First, run plan analysis
        console.print("[dim]Running plan analysis...[/dim]")
        plan_agent = PlanAgent()
        plan_result = plan_agent.execute({
            "task": "analyze",
            "module_path": path,
            "environment": env,
            "vars_file": vars_file,
        })
        
        plan_analysis = plan_result.get("data") if plan_result["success"] else None
        
        # Run apply agent
        console.print("[dim]Validating deployment readiness...[/dim]\n")
        agent = DeployAgent()
        result = agent.execute({
            "task": "apply",
            "module_path": path,
            "environment": env,
            "auto_approve": auto_approve,
            "vars_file": vars_file,
            "plan_analysis": plan_analysis,
        })
        
        if result.get("approval_required"):
            # Approval needed
            validation = result.get("validation", {})
            _display_approval_request(console, validation)
            console.print(f"\n[yellow]⚠️ Manual approval required[/yellow]")
            console.print(f"[dim]Run with --auto-approve to proceed (use with caution)[/dim]")
            sys.exit(1)
        
        if not result["success"]:
            console.print(f"[red]✗ Deployment failed:[/red] {result['error']}\n")
            
            # Show failure analysis if available
            if "failure_analysis" in result.get("data", {}):
                _display_failure_analysis(console, result["data"]["failure_analysis"], format)
            
            sys.exit(1)
        
        # Success - display results
        data = result["data"]
        
        if format == "json":
            console.print(json_lib.dumps(data, indent=2))
        elif format == "detailed":
            _display_detailed_deployment(console, data)
        else:
            _display_summary_deployment(console, data)
        
        console.print(f"\n[green]✓ Deployment successful![/green]")
        
    except Exception as e:
        console.print(f"[red]✗ Error:[/red] {str(e)}")
        sys.exit(1)


def _display_approval_request(console, validation):
    """Display approval request with validation details."""
    from rich.table import Table as RichTable
    
    console.print("[bold]Pre-Deployment Validation[/bold]\n")
    
    # Warnings
    warnings = validation.get("warnings", [])
    if warnings:
        console.print("[yellow]Warnings:[/yellow]")
        for warning in warnings:
            console.print(f"  • [{warning['severity']}] {warning['title']}")
            console.print(f"    {warning['description']}")
        console.print()
    
    # Checklist
    checklist = validation.get("pre_deployment_checklist", [])
    if checklist:
        console.print("[bold]Pre-Deployment Checklist:[/bold]")
        for item in checklist:
            status = "✓" if item["completed"] else "⚠️" if item["required"] else "○"
            console.print(f"  {status} {item['task']}")
        console.print()
    
    # Rollback plan
    rollback = validation.get("rollback_plan", {})
    if rollback:
        console.print(f"[bold]Rollback Strategy:[/bold] {rollback.get('strategy', 'N/A')}")
        console.print(f"[bold]Estimated Rollback Time:[/bold] {rollback.get('estimated_time', 'N/A')}")
        console.print(f"[bold]Data Loss Risk:[/bold] {rollback.get('data_loss_risk', 'N/A')}\n")


def _display_summary_deployment(console, data):
    """Display deployment summary."""
    deployment = data.get("deployment", {})
    duration = data.get("duration_seconds", 0)
    
    console.print("\n[bold]Deployment Summary[/bold]")
    console.print(f"Duration: {duration:.1f}s")
    console.print(f"  [green]Created:[/green] {deployment.get('resources_created', 0)}")
    console.print(f"  [yellow]Updated:[/yellow] {deployment.get('resources_updated', 0)}")
    console.print(f"  [red]Destroyed:[/red] {deployment.get('resources_destroyed', 0)}")


def _display_detailed_deployment(console, data):
    """Display detailed deployment results."""
    _display_summary_deployment(console, data)
    
    validation = data.get("validation", {})
    monitoring = validation.get("monitoring_requirements", [])
    
    if monitoring:
        console.print(f"\n[bold]Post-Deployment Monitoring[/bold]")
        for metric in monitoring:
            console.print(f"  • {metric}")


def _display_failure_analysis(console, analysis, format):
    """Display failure analysis."""
    import json as json_lib
    
    if format == "json":
        console.print(json_lib.dumps(analysis, indent=2))
        return
    
    console.print(f"[bold red]Failure Analysis[/bold red]\n")
    console.print(f"Category: {analysis.get('failure_category', 'UNKNOWN')}")
    console.print(f"Root Cause: {analysis.get('root_cause', 'Unknown')}\n")
    
    # Impact
    impact = analysis.get("impact_assessment", {})
    console.print(f"[bold]Impact:[/bold]")
    console.print(f"  Resources Created: {impact.get('resources_created', 0)}")
    console.print(f"  Resources Failed: {impact.get('resources_failed', 0)}")
    console.print(f"  Partial Deployment: {impact.get('partial_deployment', False)}\n")
    
    # Immediate actions
    actions = analysis.get("immediate_actions", [])
    if actions:
        console.print(f"[bold]Immediate Actions:[/bold]")
        for action in actions:
            priority = action["priority"]
            color = {"CRITICAL": "red", "HIGH": "orange1", "MEDIUM": "yellow"}.get(priority, "white")
            console.print(f"  [{color}]{priority}:[/{color}] {action['action']}")
            if action.get("command"):
                console.print(f"    [dim]{action['command']}[/dim]")
        console.print()
    
    # Rollback
    if analysis.get("rollback_required"):
        console.print(f"[bold red]Rollback Required[/bold red]")
        steps = analysis.get("rollback_steps", [])
        for i, step in enumerate(steps, 1):
            console.print(f"  {i}. {step}")


@cli.command("list-resources")
def list_resources():
    """List available Azure resource types."""
    console.print("[bold blue]Available Azure Resources[/bold blue]\n")

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Resource Type", style="cyan")
    table.add_column("Description")
    table.add_column("Status", justify="center")

    resources = [
        ("storage-account", "Azure Storage Account", "✓"),
        ("virtual-network", "Virtual Network", "✓"),
        ("aks", "Azure Kubernetes Service", "✓"),
        ("app-service", "App Service / Web App", "✓"),
        ("sql-database", "Azure SQL Database", "✓"),
        ("key-vault", "Azure Key Vault", "✓"),
        ("container-registry", "Azure Container Registry", "✓"),
        ("function-app", "Azure Functions", "✓"),
    ]

    for resource_type, description, status in resources:
        table.add_row(resource_type, description, status)

    console.print(table)


def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
