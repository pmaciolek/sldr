from __future__ import annotations

from pathlib import Path

from src.models import DeckRecord


def _fenced_block(kind: str, content: str) -> str:
    body = content.rstrip() if content.strip() else ""
    return f"```{kind}\n{body}\n```"


def _slide_section(slide) -> str:
    assets_lines = (
        "\n".join(
            f"- `{asset.rel_path}` (type: {asset.media_type}, mode: {asset.mode})"
            for asset in slide.assets
        )
        if slide.assets
        else "- _No assets extracted_"
    )

    warnings_lines = (
        "\n".join(f"- {item}" for item in slide.warnings)
        if slide.warnings
        else "- _None_"
    )

    instructions_block = _fenced_block(
        "yaml",
        "\n".join(
            [
                "asset_mode: keep",
                "layout_hint: auto",
                "asset_overrides: {}",
            ]
        ),
    )
    content_block = _fenced_block("markdown", slide.content_markdown)
    notes_block = _fenced_block("markdown", slide.speaker_notes)

    return "\n".join(
        [
            f"## Slide {slide.index:02d} (`{slide.dir_name}`)",
            "",
            "### instructions",
            instructions_block,
            "",
            "### content_markdown",
            content_block,
            "",
            "### speaker_notes",
            notes_block,
            "",
            "### assets",
            assets_lines,
            "",
            "### warnings",
            warnings_lines,
        ]
    )


def build_manifest_markdown(deck: DeckRecord) -> str:
    defaults = _fenced_block(
        "yaml",
        "\n".join(
            [
                f"default_asset_mode: {deck.defaults.default_asset_mode}",
                f"default_layout_hint: {deck.defaults.default_layout_hint}",
            ]
        ),
    )

    sections = [
        "# Slideshow Manifest",
        "",
        f"- source_file: `{deck.source_file}`",
        f"- generated_at_utc: `{deck.generated_at_utc}`",
        "",
        "## defaults",
        defaults,
        "",
        (
            "> Edit this file to control website conversion in Part 2. "
            "Set per-slide `instructions.asset_mode` to `markdown` if assets "
            "should be converted to markdown instead of embedded directly."
        ),
        "",
    ]

    for slide in deck.slides:
        sections.append(_slide_section(slide))
        sections.append("")

    return "\n".join(sections).rstrip() + "\n"


def write_manifest(output_root: Path, deck: DeckRecord) -> Path:
    manifest_path = output_root / "manifest.md"
    manifest_path.write_text(build_manifest_markdown(deck), encoding="utf-8")
    return manifest_path
