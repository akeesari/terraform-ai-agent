"""
Unit tests for module validator.
"""

import pytest
from pathlib import Path
from src.validators.module_validator import ModuleValidator


def test_validator_initialization():
    """Test that ModuleValidator initializes correctly."""
    validator = ModuleValidator()
    assert validator is not None
    assert len(validator.required_files) > 0


def test_validate_nonexistent_path():
    """Test validation of a non-existent path."""
    validator = ModuleValidator()
    result = validator.validate("/nonexistent/path")
    assert result["valid"] is False
    assert len(result["errors"]) > 0


def test_validate_missing_required_files(tmp_path):
    """Test validation when required files are missing."""
    validator = ModuleValidator()
    result = validator.validate(str(tmp_path))
    assert result["valid"] is False
    assert any("Missing required file" in error for error in result["errors"])
