from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from src.models import SiteRenderConfig
from src.sitegen.html_builder import build_index_html
from src.sitegen.manifest_parser import parse_manifest
from src.sitegen.runtime import build_app_js
from src.sitegen.theme import build_styles_css


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a static website from a Part 1 slideshow directory."
    )
    parser.add_argument(
        "slideshow_dir",
        help='Path to slideshow directory containing "manifest.md" and "slide-XX" folders',
    )
    parser.add_argument("--out", default="site", help='Output site directory (default: "site")')
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite output directory if it already exists",
    )
    parser.add_argument(
        "--notes-delay-ms",
        type=int,
        default=320,
        help="Delay in milliseconds before speaker notes reveal (default: 320)",
    )
    parser.add_argument(
        "--transition-ms",
        type=int,
        default=700,
        help="Slide transition duration in milliseconds (default: 700)",
    )
    parser.add_argument("--verbose", action="store_true", help="Print generation progress")
    return parser


def _prepare_output_dir(output_dir: Path, overwrite: bool) -> None:
    if output_dir.exists():
        if not overwrite:
            raise FileExistsError(
                f'Output directory "{output_dir}" already exists. '
                "Use --overwrite to replace it."
            )
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)


def _copy_slide_assets(slideshow_dir: Path, output_dir: Path, verbose: bool) -> None:
    for child in sorted(slideshow_dir.iterdir()):
        if child.is_dir() and child.name.startswith("slide-"):
            destination = output_dir / child.name
            shutil.copytree(child, destination)
            if verbose:
                print(f"Copied assets: {child.name}")


def generate_site(
    slideshow_dir: Path, output_dir: Path, config: SiteRenderConfig, overwrite: bool, verbose: bool
) -> Path:
    manifest_path = slideshow_dir / "manifest.md"
    if not slideshow_dir.exists() or not slideshow_dir.is_dir():
        raise FileNotFoundError(f'Slideshow directory "{slideshow_dir}" does not exist.')
    if not manifest_path.exists():
        raise FileNotFoundError(f'Manifest not found: "{manifest_path}"')

    _prepare_output_dir(output_dir, overwrite)
    _copy_slide_assets(slideshow_dir, output_dir, verbose)

    manifest = parse_manifest(manifest_path, verbose=verbose)
    if not manifest.slides:
        raise ValueError("Manifest contains no slide sections.")

    (output_dir / "index.html").write_text(
        build_index_html(manifest, config, slideshow_dir), encoding="utf-8"
    )
    (output_dir / "styles.css").write_text(build_styles_css(), encoding="utf-8")
    (output_dir / "app.js").write_text(build_app_js(), encoding="utf-8")
    shutil.copy2(manifest_path, output_dir / "manifest.md")

    if verbose:
        print(f"Generated website in {output_dir}")
    return output_dir


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    slideshow_dir = Path(args.slideshow_dir).expanduser().resolve()
    output_dir = Path(args.out).expanduser().resolve()
    config = SiteRenderConfig(
        notes_delay_ms=max(0, int(args.notes_delay_ms)),
        transition_ms=max(120, int(args.transition_ms)),
    )

    try:
        result = generate_site(
            slideshow_dir=slideshow_dir,
            output_dir=output_dir,
            config=config,
            overwrite=args.overwrite,
            verbose=args.verbose,
        )
        print(f"Website generation complete: {result}")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"Website generation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
