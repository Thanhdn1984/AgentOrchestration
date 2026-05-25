#!/usr/bin/env python3
"""Verify the exact registry-published image digest before release."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Sequence


def run(cmd: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=True, text=True, capture_output=True)


def inspect_digest(image_ref: str) -> str:
    proc = run(["docker", "buildx", "imagetools", "inspect", image_ref, "--format", "{{json .}}"])
    data = json.loads(proc.stdout)
    digest = data.get("manifest", {}).get("digest") or data.get("digest")
    if not digest:
        raise RuntimeError(f"could not resolve registry digest for {image_ref}")
    return digest


def load_metadata(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run smoke tests against a registry-pulled image digest.")
    parser.add_argument("--image", required=True, help="Published image ref, e.g. ghcr.io/org/app:tag")
    parser.add_argument("--metadata", required=True, type=Path, help="Release metadata JSON containing image_digest")
    parser.add_argument("--smoke-cmd", action="append", default=[], help="Command to run with {image} placeholder")
    args = parser.parse_args()

    metadata = load_metadata(args.metadata)
    expected = metadata.get("image_digest") or metadata.get("digest")
    if not expected:
        raise RuntimeError("release metadata must include image_digest")

    actual = inspect_digest(args.image)
    if actual != expected:
        raise RuntimeError(f"digest mismatch: metadata={expected} registry={actual}")

    digest_ref = f"{args.image.split(':', 1)[0]}@{actual}"
    run(["docker", "pull", digest_ref])

    for smoke_cmd in args.smoke_cmd or ["docker run --rm {image} --help"]:
        run(smoke_cmd.format(image=digest_ref).split())

    print(json.dumps({"image": digest_ref, "digest": actual, "smoke": "passed"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
