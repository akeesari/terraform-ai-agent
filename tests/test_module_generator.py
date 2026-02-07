"""
Unit tests for module generator.
"""

import pytest
from pathlib import Path
from src.generators.module_generator import ModuleGenerator


def test_module_generator_initialization():
    """Test that ModuleGenerator initializes correctly."""
    generator = ModuleGenerator()
    assert generator is not None
    assert generator.config is not None


def test_module_generator_with_config():
    """Test ModuleGenerator with custom config."""
    # This test will be implemented when we have actual config files
    pass


def test_generate_storage_account_module(tmp_path):
    """Test generating a storage account module."""
    # This test will be implemented after resource specs are in place
    pass
