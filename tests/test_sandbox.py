import pytest

from src.agent.sandbox import ResourceLimits


class TestResourceLimits:
    @pytest.mark.parametrize(
        ("field", "kwargs"),
        [
            ("cpu_time", {"cpu_time": 0}),
            ("cpu_time", {"cpu_time": -1}),
            ("memory_mb", {"memory_mb": 0}),
            ("memory_mb", {"memory_mb": -1}),
            ("disk_mb", {"disk_mb": 0}),
            ("disk_mb", {"disk_mb": -1}),
        ],
    )
    def test_requires_positive_integer_limits(self, field, kwargs):
        with pytest.raises(ValueError, match=f"{field} must be a positive integer"):
            ResourceLimits(**kwargs)

    @pytest.mark.parametrize(
        ("field", "kwargs"),
        [
            ("cpu_time", {"cpu_time": 1.5}),
            ("memory_mb", {"memory_mb": "512"}),
            ("disk_mb", {"disk_mb": True}),
        ],
    )
    def test_rejects_non_integer_limits(self, field, kwargs):
        with pytest.raises(ValueError, match=f"{field} must be a positive integer"):
            ResourceLimits(**kwargs)

    def test_accepts_positive_integer_limits(self):
        limits = ResourceLimits(cpu_time=1, memory_mb=2, disk_mb=3)

        assert limits.cpu_time == 1
        assert limits.memory_mb == 2
        assert limits.disk_mb == 3
