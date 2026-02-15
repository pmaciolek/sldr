from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AssetRecord:
    filename: str
    rel_path: str
    media_type: str
    mode: str = "keep"


@dataclass
class SlideRecord:
    index: int
    dir_name: str
    content_markdown: str
    speaker_notes: str
    assets: list[AssetRecord] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class ManifestDefaults:
    default_asset_mode: str = "keep"
    default_layout_hint: str = "auto"


@dataclass
class DeckRecord:
    source_file: str
    generated_at_utc: str
    defaults: ManifestDefaults = field(default_factory=ManifestDefaults)
    slides: list[SlideRecord] = field(default_factory=list)


@dataclass
class SiteSlideInstructions:
    asset_mode: str = "keep"
    layout_hint: str = "auto"
    asset_overrides: dict[str, str] = field(default_factory=dict)


@dataclass
class SiteSlideRecord:
    index: int
    dir_name: str
    content_markdown: str
    speaker_notes: str
    assets: list[AssetRecord] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    instructions: SiteSlideInstructions = field(default_factory=SiteSlideInstructions)


@dataclass
class SiteManifestRecord:
    source_file: str
    generated_at_utc: str
    default_asset_mode: str = "keep"
    default_layout_hint: str = "auto"
    slides: list[SiteSlideRecord] = field(default_factory=list)


@dataclass
class SiteRenderConfig:
    notes_delay_ms: int = 320
    transition_ms: int = 700
