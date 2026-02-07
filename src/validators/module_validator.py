"""
Module validator for Terraform code.
"""

from pathlib import Path
from typing import Dict, List, Any
import subprocess
import json


class ModuleValidator:
    """Validates Terraform modules for correctness and best practices."""

    def __init__(self):
        """Initialize the validator."""
        self.required_files = ["main.tf", "variables.tf", "outputs.tf", "terraform.tf"]

    def validate(self, module_path: str) -> Dict[str, Any]:
        """Validate a Terraform module."""
        path = Path(module_path)
        
        if not path.exists() or not path.is_dir():
            return {"valid": False, "errors": [f"Module path does not exist: {module_path}"]}

        errors = []

        errors.extend(self._check_required_files(path))
        errors.extend(self._check_terraform_fmt(path))
        errors.extend(self._check_terraform_validate(path))

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": [],
        }

    def _check_required_files(self, path: Path) -> List[str]:
        """Check if all required files exist."""
        errors = []
        for file_name in self.required_files:
            if not (path / file_name).exists():
                errors.append(f"Missing required file: {file_name}")
        return errors

    def _check_terraform_fmt(self, path: Path) -> List[str]:
        """Check Terraform formatting."""
        try:
            result = subprocess.run(
                ["terraform", "fmt", "-check", "-recursive", str(path)],
                capture_output=True,
                text=True,
                cwd=str(path),
            )
            if result.returncode != 0:
                return ["Code is not properly formatted. Run 'terraform fmt' to fix."]
        except FileNotFoundError:
            return ["Terraform CLI not found. Please install Terraform."]
        except Exception as e:
            return [f"Error checking format: {str(e)}"]
        return []

    def _check_terraform_validate(self, path: Path) -> List[str]:
        """Run terraform validate."""
        try:
            subprocess.run(
                ["terraform", "init", "-backend=false"],
                capture_output=True,
                cwd=str(path),
                check=True,
            )
            
            result = subprocess.run(
                ["terraform", "validate", "-json"],
                capture_output=True,
                text=True,
                cwd=str(path),
            )
            
            if result.returncode != 0:
                validation_output = json.loads(result.stdout)
                errors = []
                for diag in validation_output.get("diagnostics", []):
                    errors.append(f"{diag['severity']}: {diag['summary']}")
                return errors
        except FileNotFoundError:
            return []
        except Exception as e:
            return [f"Error running validation: {str(e)}"]
        return []
