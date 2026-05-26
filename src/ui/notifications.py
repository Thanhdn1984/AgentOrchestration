"""Notification toast rendering helpers."""

from __future__ import annotations

from html import escape
from typing import Literal

ToastVariant = Literal["success", "failure", "info", "warning"]

_ALLOWED_VARIANTS = {"success", "failure", "info", "warning"}


def _escape_text(value: object) -> str:
    """Escape user-controlled text for safe insertion into inert toast HTML."""
    return escape(str(value), quote=True)


def render_task_toast(task_name: str, variant: ToastVariant = "success") -> str:
    """Render a task notification toast with escaped task names.

    The surrounding markup is fixed/owned by the application; task_name is
    user-controlled and must never be interpolated as raw HTML.
    """
    if variant not in _ALLOWED_VARIANTS:
        raise ValueError(f"unsupported toast variant: {variant}")

    verb = "completed" if variant == "success" else "failed" if variant == "failure" else "updated"
    safe_name = _escape_text(task_name)
    safe_variant = _escape_text(variant)
    return (
        f'<div class="toast toast--{safe_variant}" role="status">'
        f'Task <strong>{safe_name}</strong> {verb}.'
        "</div>"
    )
