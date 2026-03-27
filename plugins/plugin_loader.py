"""
JARVIS Plugin Loader
Dynamic plugin discovery and registration system.
"""

import os
import importlib
import importlib.util
from typing import Optional
from config import config
from core.command_schema import command_registry
from utils.logger import setup_logger

log = setup_logger("plugins.loader")


class PluginLoader:
    """Discovers and loads plugins from the plugins directory."""

    def __init__(self, plugin_dir: str = None):
        self.plugin_dir = plugin_dir or config.plugin_dir
        self._loaded: dict[str, object] = {}

    def discover_and_load(self):
        """Scan plugin directory and load all valid plugins."""
        if not os.path.isdir(self.plugin_dir):
            log.info(f"Plugin directory not found: {self.plugin_dir}")
            return

        for filename in os.listdir(self.plugin_dir):
            if (filename.endswith(".py") and
                    not filename.startswith("_") and
                    filename != "plugin_loader.py"):
                self._load_plugin(filename)

        log.info(f"Loaded {len(self._loaded)} plugin(s)")

    def _load_plugin(self, filename: str):
        """Load a single plugin file."""
        name = filename[:-3]  # Remove .py
        filepath = os.path.join(self.plugin_dir, filename)

        try:
            spec = importlib.util.spec_from_file_location(
                f"plugins.{name}", filepath
            )
            if spec is None or spec.loader is None:
                log.warning(f"Could not load plugin spec: {filename}")
                return

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Plugin must expose a register() function
            if hasattr(module, "register"):
                module.register(command_registry)
                self._loaded[name] = module
                log.info(f"Loaded plugin: {name}")
            else:
                log.warning(f"Plugin '{name}' has no register() function, skipping")

        except Exception as e:
            log.error(f"Failed to load plugin '{name}': {e}")

    def reload_plugin(self, name: str) -> bool:
        """Reload a specific plugin."""
        filename = f"{name}.py"
        filepath = os.path.join(self.plugin_dir, filename)

        if not os.path.exists(filepath):
            log.warning(f"Plugin file not found: {filepath}")
            return False

        self._load_plugin(filename)
        return name in self._loaded

    @property
    def loaded_plugins(self) -> list[str]:
        return list(self._loaded.keys())


# Global plugin loader
plugin_loader = PluginLoader()
