import pytest

from src.ui.notifications import render_task_toast


@pytest.mark.parametrize(
    "payload, escaped",
    [
        ("<img src=x onerror=alert(1)>", "&lt;img src=x onerror=alert(1)&gt;"),
        ('<svg><script>alert(1)</script></svg>', "&lt;svg&gt;&lt;script&gt;alert(1)&lt;/script&gt;&lt;/svg&gt;"),
        ('\" autofocus onfocus=alert(1) x=\"', "&quot; autofocus onfocus=alert(1) x=&quot;"),
    ],
)
def test_task_toast_escapes_user_controlled_task_names(payload, escaped):
    html = render_task_toast(payload, "success")

    assert escaped in html
    assert payload not in html
    assert "<script" not in html.lower()
    assert "<svg" not in html.lower()
    assert "<img" not in html.lower()


def test_task_toast_escapes_failure_variant_too():
    html = render_task_toast("deploy <b>prod</b>", "failure")

    assert "deploy &lt;b&gt;prod&lt;/b&gt;" in html
    assert "<b>prod</b>" not in html
    assert "failed" in html


def test_task_toast_rejects_unknown_variant():
    with pytest.raises(ValueError):
        render_task_toast("safe", "<img onerror=alert(1)>")
