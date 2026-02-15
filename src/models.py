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
    header_markdown: str
    content_markdown: str
    speaker_notes: str
    assets: list[AssetRecord] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    shape_metadata: list["ShapeMetadata"] = field(default_factory=list)
    layout_metadata: "SlideLayoutMetadata | None" = None


@dataclass
class ShapeMetadata:
    name: str
    shape_kind: str
    left: int | None = None
    top: int | None = None
    width: int | None = None
    height: int | None = None


@dataclass
class SlideLayoutMetadata:
    suggested_layout_hint: str = "auto"
    shape_count: int = 0
    text_count: int = 0
    image_count: int = 0
    table_count: int = 0
    chart_count: int = 0
    other_count: int = 0
    dominant_image_side: str = "none"


@dataclass
class ManifestDefaults:
    default_asset_mode: str = "keep"
    default_layout_hint: str = "auto"
    default_page_height_mode: str = "viewport"
    default_image_max_height_vh: int = 60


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
    page_height_mode: str | None = None
    image_max_height_vh: int | None = None
    asset_overrides: dict[str, str] = field(default_factory=dict)


@dataclass
class SiteSlideRecord:
    index: int
    dir_name: str
    content_markdown: str
    speaker_notes: str
    header_markdown: str = ""
    assets: list[AssetRecord] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    instructions: SiteSlideInstructions = field(default_factory=SiteSlideInstructions)
    suggested_layout_hint: str | None = None
    layout_metadata: dict[str, str] = field(default_factory=dict)


@dataclass
class SiteManifestRecord:
    source_file: str
    generated_at_utc: str
    default_asset_mode: str = "keep"
    default_layout_hint: str = "auto"
    default_page_height_mode: str = "viewport"
    default_image_max_height_vh: int = 60
    slides: list[SiteSlideRecord] = field(default_factory=list)


@dataclass
class SiteRenderConfig:
    notes_delay_ms: int = 320
    transition_ms: int = 700
