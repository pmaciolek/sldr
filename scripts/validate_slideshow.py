from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def _is_slide_dir(path: Path) -> bool:
    return path.is_dir() and bool(re.fullmatch(r"slide-\d{2}", path.name))


def validate(slideshow_dir: Path) -> list[str]:
    errors: list[str] = []

    if not slideshow_dir.exists():
        return [f"Output directory does not exist: {slideshow_dir}"]

    manifest_path = slideshow_dir / "manifest.md"
    if not manifest_path.exists():
        errors.append("Missing manifest.md")
    else:
        manifest_text = manifest_path.read_text(encoding="utf-8")
        if "# Slideshow Manifest" not in manifest_text:
            errors.append("manifest.md does not contain expected title.")

    slide_dirs = sorted(path for path in slideshow_dir.iterdir() if _is_slide_dir(path))
    if not slide_dirs:
        errors.append("No slide-XX directories were found.")

    for idx, slide_dir in enumerate(slide_dirs, start=1):
        expected_name = f"slide-{idx:02d}"
        if slide_dir.name != expected_name:
            errors.append(
                f"Slide directories are not sequential. Expected {expected_name}, got {slide_dir.name}."
            )

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate generated slideshow directory.")
    parser.add_argument("slideshow_dir", help="Path to generated slideshow output")
    args = parser.parse_args(argv)

    errors = validate(Path(args.slideshow_dir).expanduser().resolve())
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    print("Validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
