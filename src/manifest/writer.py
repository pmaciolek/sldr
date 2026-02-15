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

    instructions_block = _fenced_block(
        "yaml",
        "\n".join(
            [
                "asset_mode: keep",
                "layout_hint: auto",
                "page_height_mode: viewport",
                "image_max_height_vh: 60",
                "asset_overrides: {}",
            ]
        ),
    )
    header_block = _fenced_block("markdown", slide.header_markdown)
    content_block = _fenced_block("markdown", slide.content_markdown)
    notes_block = _fenced_block("markdown", slide.speaker_notes)
    layout_metadata_block = _fenced_block(
        "yaml",
        "\n".join(
            [
                (
                    f"suggested_layout_hint: {slide.layout_metadata.suggested_layout_hint}"
                    if slide.layout_metadata
                    else "suggested_layout_hint: auto"
                ),
                (
                    f"extracted_text_count: {slide.layout_metadata.text_count}"
                    if slide.layout_metadata
                    else "extracted_text_count: 0"
                ),
                (
                    f"extracted_image_count: {slide.layout_metadata.image_count}"
                    if slide.layout_metadata
                    else "extracted_image_count: 0"
                ),
                (
                    f"dominant_image_side: {slide.layout_metadata.dominant_image_side}"
                    if slide.layout_metadata
                    else "dominant_image_side: none"
                ),
            ]
        ),
    )

    return "\n".join(
        [
            f"## Slide {slide.index:02d} (`{slide.dir_name}`)",
            "",
            "### instructions",
            instructions_block,
            "",
            "### header_markdown",
            header_block,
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
            "### layout_metadata",
            layout_metadata_block,
        ]
    )


def build_manifest_markdown(deck: DeckRecord) -> str:
    defaults = _fenced_block(
        "yaml",
        "\n".join(
            [
                f"default_asset_mode: {deck.defaults.default_asset_mode}",
                f"default_layout_hint: {deck.defaults.default_layout_hint}",
                f"default_page_height_mode: {deck.defaults.default_page_height_mode}",
                f"default_image_max_height_vh: {deck.defaults.default_image_max_height_vh}",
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
