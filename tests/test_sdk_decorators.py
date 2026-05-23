import pytest

from src.sdk.decorators import task


def test_task_rejects_zero_timeout():
    with pytest.raises(ValueError, match="timeout must be positive"):
        task(timeout=0)


def test_task_rejects_negative_timeout():
    with pytest.raises(ValueError, match="timeout must be positive"):
        task(timeout=-1)


def test_task_rejects_non_numeric_timeout():
    with pytest.raises(TypeError, match="timeout must be a number"):
        task(timeout="5")
