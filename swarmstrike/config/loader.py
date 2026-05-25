# Configs go here
from __future__ import annotations

from copy import deepcopy

from pathlib import Path

from typing import Any

import yaml

import json

from ..models.sources import PYTHON_SOURCES, JS_SOURCES
from ..models.sinks import PYTHON_SINKS, JS_SINKS
from ..models.sanitizers import PYTHON_SANITIZERS, JS_SANITIZERS
from ..models.ast_model import Severity

class ConfigError(Exception):
    """Raised when the CLI/config input is invalid."""
    pass

# Default config used when the user does not provide overrides.
# Keep this small for now, it can grow as the project grows. 
DEFAULT_CONFIG: dict[str, Any] = {
    "sources": {
        "python": PYTHON_SOURCES,
        "javascript": JS_SOURCES
    },
    "sinks": {
        "python": PYTHON_SINKS,
        "javascript": JS_SINKS
    },
    "sanitizers": {
        "python": PYTHON_SANITIZERS,
        "javascript": JS_SANITIZERS
    },
    "flow_detection_rules": [],
    "dynamic_testing": {
        "enabled": True,
    },
    "output_dir": "./output/",
    "import_results": "./output/",
    "dynamic_testing": {
        "enabled": True,
        "compose_file": None,
        "port": None,
    },
    "webapp_port": 7777,
}

effective_config = {}

def _merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """
    Recursively merge two dictionaries. 

    Values from 'overide' replace values in 'base'.
    Nested dictionaries are merged instead of fully replaced.
    """

    merged = deepcopy(base)

    for key, value in override.items():
        if (
            key in merged
            and isinstance(merged[key], dict)
            and isinstance(value, dict)
        ):
            merged[key] = _merge_dicts(merged[key], value)
        else:
            merged[key] = value
    return merged

def _resolve_local_path(path_str: str) -> Path:
    """
    Resolve a path on the local filesystem.

    We reject URL-like inputs because the Input Handler should only work with local files/directories.
    """

    if "://" in path_str: 
        raise ConfigError("Only local filesystem paths are allowed.")
    
    path = Path(path_str).expanduser().resolve()

    if not path.exists():
        raise ConfigError(f"Path does not exist: {path}")
    
    return path

def save_config(config_path, config):
    # Saves config to config_path.yaml
    path = Path(config_path).expanduser().resolve()
    save_data = {
        k: v for k, v in config.items()
        if k not in ("target_path", "config_path")
    }
    for lang in ("python", "javascript"):
        if lang in save_data.get("sinks", {}):
            save_data["sinks"][lang] = {
                name: [vuln_class, severity.name] if isinstance(severity, Severity) else [vuln_class, severity]
                for name, (vuln_class, severity) in save_data["sinks"][lang].items()
            }

    with path.open("w", encoding="utf-8") as f:
        yaml.dump(save_data, f, default_flow_style=False, allow_unicode=True)


def load_config_file(config_path:str | None) -> dict[str, Any]:
    """
    Load an optional YAML config file.

    Returns an empty dict if no config file is provided.
    """

    if config_path is None:
        return {} 
    path = _resolve_local_path(config_path)

    if not path.is_file():
        raise ConfigError(f"Config path must be a file: {path}")
    
    try:
        with path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

    except yaml.YAMLError as e:
        raise ConfigError(f"Failed to parse YAML config: {e}") from e
    
    if not isinstance(data, dict):
        raise ConfigError(f"Top-level YAML config must be a dictionary/object. ")

    return data

def load_reports(directory):
    out_dir = Path(directory)
    if not out_dir.exists():
        return []

    reports = []
    for report_file in sorted(out_dir.glob("report_*.json"), reverse=True):
        reports.append(json.loads(report_file.read_text(encoding="utf-8")))

    return reports

def build_effective_config(
        target_path: str,
        config_path: str | None = None,
) -> dict[str, Any]:
    """
    Build the final config passed to the rest of the pipeline.

    Steps: 
    1. Validate the local target path
    2. load optional user config 
    3. Merge user config on top of defaults
    4. Attach resolved paths for downstream stages
    """

    resolved_target = _resolve_local_path(target_path)
    user_config = load_config_file(config_path)

    effective_config = _merge_dicts(DEFAULT_CONFIG, user_config)

    # Get sinks and severity set up
    for lang in ("python", "javascript"):
        if lang in effective_config.get("sinks", {}):
            sinks = {}
            for name, value in effective_config["sinks"][lang].items():
                if isinstance(value, tuple):
                    sinks[name] = value
                else:
                    vuln_class, severity_name = value
                    try:
                        severity = Severity[severity_name.upper()]
                    except KeyError:
                        raise ConfigError(
                            f"Unknown severity '{severity_name}' for sink '{name}'. "
                            f"Valid values: {[s.name for s in Severity]}"
                        )
                    sinks[name] = (vuln_class, severity)
            effective_config["sinks"][lang] = sinks

    # Store resolved paths so later stages do not need to re-parse input. 
    effective_config["target_path"] = str(resolved_target)
    effective_config["config_path"] = (
        str(_resolve_local_path(config_path)) if config_path else None
    ) 

    return effective_config


