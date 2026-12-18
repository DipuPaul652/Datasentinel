"""Configuration management and random seed utilities for DataSentinel."""

import random
import numpy as np
from typing import Any
from datasentinel.models import AuditConfig


def set_global_seed(seed: int) -> None:
    """
    Set global random seeds for reproducibility.

    Args:
        seed: Random seed integer
    """
    random.seed(seed)
    np.random.seed(seed)


def get_default_config() -> AuditConfig:
    """Get default audit configuration."""
    return AuditConfig()


def merge_config(base: AuditConfig, overrides: dict[str, Any]) -> AuditConfig:
    """
    Merge base configuration with overrides.

    Args:
        base: Base configuration
        overrides: Dictionary of override values

    Returns:
        New AuditConfig with merged values
    """
    data = base.model_dump()
    data.update(overrides)
    return AuditConfig(**data)