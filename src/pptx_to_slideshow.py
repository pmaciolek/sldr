from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from src.extractors.assets import export_slide_assets
from src.extractors.pptx_reader import (
    estimate_layout_metadata,
    extract_shape_metadata,
    extract_slide_header_markdown,
    extract_slide_markdown,
    extract_slide_warnings,
    extract_speaker_notes,
    load_presentation,
)
from src.manifest.writer import write_manifest
from src.models import DeckRecord, SlideRecord


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert a PPTX file into a slideshow directory package."
    )
    parser.add_argument("input", help="Path to the input .pptx file")
    parser.add_argument(
        "--out",
        default="slideshow",
        help='Output directory (default: "slideshow")',
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite output directory if it already exists",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print extraction progress",
    )
    return parser


def _prepare_output_dir(path: Path, overwrite: bool) -> None:
    if path.exists():
        if not overwrite:
            raise FileExistsError(
                f'Output directory "{path}" already exists. '
                "Use --overwrite to replace it."
            )
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def convert(input_path: Path, output_dir: Path, overwrite: bool, verbose: bool) -> Path:
    if not input_path.exists():
        raise FileNotFoundError(f'Input file "{input_path}" does not exist.')
    if input_path.suffix.lower() != ".pptx":
        raise ValueError("Input file must be a .pptx file.")

    _prepare_output_dir(output_dir, overwrite)

    if verbose:
        print(f"Reading presentation: {input_path}")
    presentation = load_presentation(str(input_path))

    assets_by_slide = export_slide_assets(presentation, output_dir)
    slides: list[SlideRecord] = []

    for index, slide in enumerate(presentation.slides, start=1):
        dir_name = f"slide-{index:02d}"
        # Ensure slide folders exist even when no assets are extracted.
        (output_dir / dir_name).mkdir(parents=True, exist_ok=True)

        header_markdown = extract_slide_header_markdown(slide)
        content_markdown = extract_slide_markdown(slide)
        speaker_notes = extract_speaker_notes(slide)
        warnings = extract_slide_warnings(slide)
        shape_metadata = extract_shape_metadata(slide)
        layout_metadata = estimate_layout_metadata(
            slide,
            shape_metadata,
            slide_width=getattr(presentation, "slide_width", None),
        )
        assets = assets_by_slide.get(index, [])

        slides.append(
            SlideRecord(
                index=index,
                dir_name=dir_name,
                header_markdown=header_markdown,
                content_markdown=content_markdown,
                speaker_notes=speaker_notes,
                assets=assets,
                warnings=warnings,
                shape_metadata=shape_metadata,
                layout_metadata=layout_metadata,
            )
        )

    deck = DeckRecord(
        source_file=input_path.name,
        generated_at_utc=datetime.now(timezone.utc).isoformat(),
        slides=slides,
    )

    manifest_path = write_manifest(output_dir, deck)
    if verbose:
        print(f"Wrote manifest: {manifest_path}")
    return manifest_path


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    input_path = Path(args.input).expanduser().resolve()
    output_dir = Path(args.out).expanduser().resolve()

    try:
        manifest_path = convert(
            input_path=input_path,
            output_dir=output_dir,
            overwrite=args.overwrite,
            verbose=args.verbose,
        )
        print(f"Conversion complete. Manifest: {manifest_path}")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"Conversion failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
