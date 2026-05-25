import pytest

from src.common.config import Config, ConfigError


def test_ingress_timeout_must_exceed_heartbeat_and_retry_windows():
    config = Config()
    config.set("worker.heartbeat_interval_seconds", 30)
    config.set("worker.retry_window_seconds", 45)
    config.set("ingress.timeout_seconds", 45)

    with pytest.raises(ConfigError, match="ingress.timeout_seconds"):
        config.validate_ingress_timeouts()


def test_ingress_timeout_allows_long_running_heartbeat_window():
    config = Config()
    config.set("worker.heartbeat_interval_seconds", 30)
    config.set("worker.retry_window_seconds", 45)
    config.set("ingress.timeout_seconds", 46)

    config.validate_ingress_timeouts()


def test_ingress_timeout_default_uses_worker_timing_source():
    config = Config()
    config.set("worker.heartbeat_interval_seconds", 30)
    config.set("worker.retry_window_seconds", 45)

    config.apply_ingress_timeout_defaults()

    assert config.get("ingress.timeout_seconds") == 46
