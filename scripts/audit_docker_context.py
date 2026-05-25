#!/usr/bin/env python3
"""Audit Docker build context size before image builds."""
from __future__ import annotations

import argparse
import fnmatch
import os
from pathlib import Path

DEFAULT_BUDGET = 10 * 1024 * 1024
DEFAULT_PROHIBITED = (
    ".git",
    ".pytest_cache",
    "__pycache__",
    "*.pyc",
    "build",
    "dist",
    "*.egg-info",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
)


def parse_size(value: str) -> int:
    text = value.strip().lower()
    units = {"b": 1, "kb": 1024, "mb": 1024**2, "gb": 1024**3}
    for suffix, factor in sorted(units.items(), key=lambda item: -len(item[0])):
        if text.endswith(suffix):
            return int(float(text[: -len(suffix)]) * factor)
    return int(text)


def human_size(size: int) -> str:
    for unit in ("B", "KiB", "MiB", "GiB"):
        if size < 1024 or unit == "GiB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{size} B"
        size /= 1024
    return f"{size} B"


def matches(path: str, patterns: tuple[str, ...]) -> bool:
    parts = Path(path).parts
    return any(
        fnmatch.fnmatch(path, pattern) or any(fnmatch.fnmatch(part, pattern) for part in parts)
        for pattern in patterns
    )


def audit(root: Path, budget: int, prohibited: tuple[str, ...], top: int) -> tuple[int, list[tuple[str, int]], list[str]]:
    entries: list[tuple[str, int]] = []
    blocked: set[str] = set()
    total = 0
    for current, dirs, files in os.walk(root):
        rel_dir = Path(current).relative_to(root).as_posix()
        if rel_dir == ".":
            rel_dir = ""
        for dirname in list(dirs):
            rel = f"{rel_dir}/{dirname}".strip("/")
            if matches(rel, prohibited):
                blocked.add(rel)
        for filename in files:
            path = Path(current, filename)
            rel = path.relative_to(root).as_posix()
            try:
                size = path.stat().st_size
            except OSError:
                continue
            total += size
            entries.append((rel, size))
            if matches(rel, prohibited):
                blocked.add(rel)
    entries.sort(key=lambda item: item[1], reverse=True)
    return total, entries[:top], sorted(blocked)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("context", nargs="?", default=".")
    parser.add_argument("--budget", default=os.getenv("DOCKER_CONTEXT_BUDGET", str(DEFAULT_BUDGET)))
    parser.add_argument("--prohibited", action="append", default=[])
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args()

    root = Path(args.context).resolve()
    budget = parse_size(args.budget)
    prohibited = tuple(DEFAULT_PROHIBITED) + tuple(args.prohibited)
    total, top_entries, blocked = audit(root, budget, prohibited, args.top)

    print(f"Docker build context: {human_size(total)} / budget {human_size(budget)}")
    print("Top context entries:")
    for rel, size in top_entries:
        print(f"  {human_size(size):>10}  {rel}")

    failed = False
    if total > budget:
        print(f"ERROR: Docker build context exceeds budget by {human_size(total - budget)}")
        failed = True
    if blocked:
        print("ERROR: prohibited generated paths present:")
        for rel in blocked:
            print(f"  {rel}")
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
