"""Configuration management module."""

import os
import json
from typing import Any, Dict, Optional


class ConfigError(ValueError):
    """Raised when configuration values are inconsistent."""


class Config:
    def __init__(self, config_path: Optional[str] = None):
        self._data: Dict[str, Any] = {}
        if config_path:
            self.load(config_path)
        self._load_env_overrides()

    def load(self, path: str) -> None:
        with open(path) as f:
            self._data = json.load(f)

    def _load_env_overrides(self) -> None:
        prefix = "AO_"
        for key, value in os.environ.items():
            if key.startswith(prefix):
                config_key = key[len(prefix):].lower().replace("_", ".")
                self._set_nested(config_key, value)

    def _set_nested(self, key: str, value: Any) -> None:
        parts = key.split(".")
        current = self._data
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        current[parts[-1]] = value

    def validate_ingress_timeouts(self) -> None:
        """Fail fast if ingress can time out healthy heartbeat updates."""
        heartbeat_interval = self._get_positive_number("worker.heartbeat_interval_seconds")
        retry_window = self._get_positive_number("worker.retry_window_seconds")
        ingress_timeout = self._get_positive_number("ingress.timeout_seconds")
        minimum_timeout = max(heartbeat_interval, retry_window)
        if ingress_timeout <= minimum_timeout:
            raise ConfigError(
                "ingress.timeout_seconds must be greater than both "
                "worker.heartbeat_interval_seconds and worker.retry_window_seconds"
            )

    def apply_ingress_timeout_defaults(self) -> None:
        """Derive ingress timeout from heartbeat/retry config when unset."""
        if self.get("ingress.timeout_seconds") is not None:
            self.validate_ingress_timeouts()
            return
        heartbeat_interval = self._get_positive_number("worker.heartbeat_interval_seconds")
        retry_window = self._get_positive_number("worker.retry_window_seconds")
        self.set("ingress.timeout_seconds", max(heartbeat_interval, retry_window) + 1)

    def _get_positive_number(self, key: str) -> float:
        value = self.get(key)
        if isinstance(value, bool) or value is None:
            raise ConfigError(f"{key} must be a positive number")
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise ConfigError(f"{key} must be a positive number") from exc
        if number <= 0:
            raise ConfigError(f"{key} must be a positive number")
        return number

    def get(self, key: str, default: Any = None) -> Any:
        parts = key.split(".")
        current = self._data
        for part in parts:
            if isinstance(current, dict):
                current = current.get(part)
                if current is None:
                    return default
            else:
                return default
        return current

    def set(self, key: str, value: Any) -> None:
        self._set_nested(key, value)

    def to_dict(self) -> Dict:
        return self._data
