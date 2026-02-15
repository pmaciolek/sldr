from __future__ import annotations

import ast
import re
from pathlib import Path

from src.models import AssetRecord, SiteManifestRecord, SiteSlideInstructions, SiteSlideRecord

SLIDE_RE = re.compile(r"^## Slide\s+(\d+)\s+\(`([^`]+)`\)\s*$", re.MULTILINE)
ASSET_RE = re.compile(
    r"^- `([^`]+)` \(type: ([^,]+), mode: ([^)]+)\)\s*$", re.MULTILINE
)
KV_RE = re.compile(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*:\s*(.*)$")


def _extract_fenced_block(section: str, heading: str, kind: str) -> str:
    pattern = re.compile(
        rf"^### {re.escape(heading)}\s*\n```{re.escape(kind)}\n(.*?)\n```",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(section)
    if not match:
        return ""
    return match.group(1).strip()


def _extract_subsection(section: str, heading: str) -> str:
    pattern = re.compile(
        rf"^### {re.escape(heading)}\s*\n(.*?)(?=^### |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(section)
    return match.group(1).strip() if match else ""


def _parse_simple_yaml_map(yaml_text: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in yaml_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        kv_match = KV_RE.match(stripped)
        if not kv_match:
            continue
        key, value = kv_match.group(1), kv_match.group(2).strip()
        result[key] = value
    return result


def _parse_instructions(yaml_text: str) -> SiteSlideInstructions:
    values = _parse_simple_yaml_map(yaml_text)
    overrides: dict[str, str] = {}
    raw_overrides = values.get("asset_overrides", "{}")
    if raw_overrides and raw_overrides != "{}":
        try:
            parsed = ast.literal_eval(raw_overrides)
            if isinstance(parsed, dict):
                overrides = {str(k): str(v) for k, v in parsed.items()}
        except (ValueError, SyntaxError):
            overrides = {}

    return SiteSlideInstructions(
        asset_mode=values.get("asset_mode", "keep"),
        layout_hint=values.get("layout_hint", "auto"),
        asset_overrides=overrides,
    )


def _parse_defaults(manifest_text: str) -> tuple[str, str]:
    pattern = re.compile(r"^## defaults\s*\n```yaml\n(.*?)\n```", re.MULTILINE | re.DOTALL)
    match = pattern.search(manifest_text)
    if not match:
        return "keep", "auto"
    defaults = _parse_simple_yaml_map(match.group(1).strip())
    return defaults.get("default_asset_mode", "keep"), defaults.get(
        "default_layout_hint", "auto"
    )


def _parse_assets(slide_dir: str, assets_text: str) -> list[AssetRecord]:
    assets: list[AssetRecord] = []
    for asset_match in ASSET_RE.finditer(assets_text):
        rel_path, media_type, mode = asset_match.groups()
        filename = Path(rel_path).name
        assets.append(
            AssetRecord(
                filename=filename,
                rel_path=rel_path,
                media_type=media_type.strip(),
                mode=mode.strip(),
            )
        )

    # Handle cases where line only includes a path.
    if not assets:
        for line in assets_text.splitlines():
            stripped = line.strip()
            if stripped.startswith("- `") and stripped.endswith("`"):
                rel_path = stripped[3:-1]
                if rel_path and rel_path != "_No assets extracted_":
                    assets.append(
                        AssetRecord(
                            filename=Path(rel_path).name,
                            rel_path=rel_path,
                            media_type="application/octet-stream",
                            mode="keep",
                        )
                    )
    return assets


def _parse_warnings(warnings_text: str) -> list[str]:
    warnings: list[str] = []
    for line in warnings_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("- "):
            continue
        value = stripped[2:].strip()
        if value and value != "_None_":
            warnings.append(value)
    return warnings


def parse_manifest(manifest_path: Path, verbose: bool = False) -> SiteManifestRecord:
    text = manifest_path.read_text(encoding="utf-8")

    source_match = re.search(r"^- source_file:\s*`([^`]+)`\s*$", text, re.MULTILINE)
    generated_match = re.search(
        r"^- generated_at_utc:\s*`([^`]+)`\s*$", text, re.MULTILINE
    )
    source_file = source_match.group(1) if source_match else ""
    generated_at_utc = generated_match.group(1) if generated_match else ""
    default_asset_mode, default_layout_hint = _parse_defaults(text)

    slide_matches = list(SLIDE_RE.finditer(text))
    slides: list[SiteSlideRecord] = []
    for i, match in enumerate(slide_matches):
        start = match.start()
        end = slide_matches[i + 1].start() if i + 1 < len(slide_matches) else len(text)
        section = text[start:end]

        index = int(match.group(1))
        dir_name = match.group(2)
        content_md = _extract_fenced_block(section, "content_markdown", "markdown")
        notes_md = _extract_fenced_block(section, "speaker_notes", "markdown")
        instructions_block = _extract_fenced_block(section, "instructions", "yaml")
        instructions = _parse_instructions(instructions_block)
        assets_text = _extract_subsection(section, "assets")
        warnings_text = _extract_subsection(section, "warnings")
        assets = _parse_assets(dir_name, assets_text)
        warnings = _parse_warnings(warnings_text)

        if verbose and not content_md:
            print(f"Warning: Slide {index:02d} has empty content_markdown.")

        slides.append(
            SiteSlideRecord(
                index=index,
                dir_name=dir_name,
                content_markdown=content_md,
                speaker_notes=notes_md,
                assets=assets,
                warnings=warnings,
                instructions=instructions,
            )
        )

    return SiteManifestRecord(
        source_file=source_file,
        generated_at_utc=generated_at_utc,
        default_asset_mode=default_asset_mode,
        default_layout_hint=default_layout_hint,
        slides=slides,
    )
