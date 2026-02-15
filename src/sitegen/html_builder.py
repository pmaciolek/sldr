from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import markdown

from src.models import SiteManifestRecord, SiteRenderConfig, SiteSlideRecord


STRUCTURAL_MD_RE = re.compile(r"^\s*(#{1,6}\s|[-*+]\s|\d+\.\s|>\s|```)", re.MULTILINE)
ALLOWED_LAYOUTS = {
    "auto",
    "hero",
    "columns",
    "text-2col",
    "text-only",
    "media-only",
    "grid-2x1",
    "grid-2x2",
}
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}


def _is_title_like(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if stripped.startswith("http://") or stripped.startswith("https://"):
        return False
    if len(stripped) > 80:
        return False
    if stripped.endswith((".", "!", "?")):
        return False
    if len(stripped.split()) > 12:
        return False
    return True


def _prepare_markdown(text: str) -> str:
    normalized = text.replace("\x0b", "\n").strip()
    if not normalized:
        return ""

    if STRUCTURAL_MD_RE.search(normalized):
        return normalized

    lines = normalized.splitlines()
    output: list[str] = []
    first_non_empty_written = False
    list_mode = False

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            output.append("")
            list_mode = False
            continue

        if not first_non_empty_written:
            if _is_title_like(line):
                output.append(f"# {line}")
            else:
                output.append(line)
            first_non_empty_written = True
            list_mode = False
            continue

        if list_mode and not line.startswith("http"):
            output.append(f"- {line}")
            continue

        output.append(line)
        list_mode = line.endswith(":")

    return "\n".join(output).strip()


def _youtube_video_id(url: str) -> str | None:
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return None

    host = (parsed.netloc or "").lower()
    if host not in YOUTUBE_HOSTS:
        return None

    path = (parsed.path or "").strip("/")
    if host == "youtu.be":
        return path.split("/")[0] if path else None

    if path == "watch":
        query_values = parse_qs(parsed.query or "")
        video_id = query_values.get("v", [None])[0]
        return video_id
    if path.startswith("embed/"):
        return path.split("/", 1)[1] or None
    if path.startswith("shorts/"):
        return path.split("/", 1)[1] or None
    return None


def _embed_youtube_links(rendered_html: str) -> str:
    if not rendered_html:
        return rendered_html

    linked_pattern = re.compile(r'<p>\s*<a href="([^"]+)">([^<]*)</a>\s*</p>')
    plain_pattern = re.compile(r"<p>\s*(https?://[^\s<]+)\s*</p>")

    def _render_embed_block(url: str, label: str) -> str:
        safe_url = html.escape(url, quote=True)
        safe_label = html.escape(label, quote=True)
        video_id = _youtube_video_id(url)
        if not video_id:
            return ""
        embed_src = f"https://www.youtube.com/embed/{video_id}"
        return (
            '<div class="video-embed">'
            f'<iframe src="{embed_src}" title="YouTube video player" '
            'loading="lazy" '
            'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" '
            "allowfullscreen></iframe>"
            f'<p class="video-link"><a href="{safe_url}" target="_blank" rel="noreferrer">{safe_label}</a></p>'
            "</div>"
        )

    def replace_linked_paragraph(match: re.Match[str]) -> str:
        url = match.group(1)
        label = match.group(2).strip() or "YouTube"
        block = _render_embed_block(url, label)
        if not block:
            return match.group(0)
        return block

    def replace_plain_paragraph(match: re.Match[str]) -> str:
        url = match.group(1).strip().rstrip(").,;")
        block = _render_embed_block(url, url)
        if not block:
            return match.group(0)
        return block

    rendered_html = linked_pattern.sub(replace_linked_paragraph, rendered_html)
    rendered_html = plain_pattern.sub(replace_plain_paragraph, rendered_html)
    return rendered_html


def _split_markdown_blocks(markdown_text: str) -> list[str]:
    lines = markdown_text.splitlines()
    blocks: list[str] = []
    current: list[str] = []
    in_fence = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            current.append(line)
            continue

        if not in_fence and stripped == "":
            if current:
                block = "\n".join(current).strip()
                if block:
                    blocks.append(block)
                current = []
            continue

        current.append(line)

    if current:
        block = "\n".join(current).strip()
        if block:
            blocks.append(block)

    return blocks


def _render_text_two_columns(content_markdown: str) -> str:
    blocks = _split_markdown_blocks(content_markdown.strip())
    if not blocks:
        return '<div class="slide-text-2col"><article class="slide-content"></article><article class="slide-content"></article></div>'

    left_blocks: list[str] = []
    right_blocks: list[str] = []
    left_weight = 0
    right_weight = 0

    for block in blocks:
        block_weight = len(block)
        if left_weight <= right_weight:
            left_blocks.append(_render_markdown(block))
            left_weight += block_weight
        else:
            right_blocks.append(_render_markdown(block))
            right_weight += block_weight

    return "\n".join(
        [
            '<div class="slide-text-2col">',
            f'  <article class="slide-content slide-col-left">{"".join(left_blocks)}</article>',
            f'  <article class="slide-content slide-col-right">{"".join(right_blocks)}</article>',
            "</div>",
        ]
    )


def _render_markdown(text: str) -> str:
    prepared = _prepare_markdown(text)
    if not prepared:
        return ""
    rendered = markdown.markdown(
        prepared,
        extensions=["extra", "sane_lists"],
        output_format="html5",
    )
    return _embed_youtube_links(rendered)


def _layout_class(slide: SiteSlideRecord, default_layout_hint: str) -> str:
    value = (slide.instructions.layout_hint or default_layout_hint or "auto").strip().lower()
    if value in {"media-left", "media-right"}:
        value = "columns"
    if value not in ALLOWED_LAYOUTS:
        value = "auto"
    if value == "auto":
        suggested = (
            slide.suggested_layout_hint
            or slide.layout_metadata.get("suggested_layout_hint")
            or "auto"
        ).strip().lower()
        if suggested in ALLOWED_LAYOUTS and suggested != "auto":
            value = suggested
    return f"layout-{value}"


def _height_mode_class(slide: SiteSlideRecord, manifest: SiteManifestRecord) -> str:
    value = (
        slide.instructions.page_height_mode
        or manifest.default_page_height_mode
        or "viewport"
    ).strip().lower()
    if value not in {"viewport", "content"}:
        value = "viewport"
    return f"height-{value}"


def _image_max_height_vh(slide: SiteSlideRecord, manifest: SiteManifestRecord) -> int:
    raw = slide.instructions.image_max_height_vh or manifest.default_image_max_height_vh or 60
    return max(20, min(95, int(raw)))


def _render_assets(slide: SiteSlideRecord, image_max_height_vh: int) -> str:
    if not slide.assets:
        return ""

    asset_count = len(slide.assets)
    items: list[str] = []
    for asset in slide.assets:
        src = html.escape(asset.rel_path, quote=True)
        alt = html.escape(f"Slide {slide.index:02d} asset", quote=True)
        items.append(
            "\n".join(
                [
                    '<figure class="asset-card">',
                    (
                        f'  <img src="{src}" alt="{alt}" loading="lazy" '
                        f'style="--asset-max-height:{image_max_height_vh}vh;" />'
                    ),
                    "</figure>",
                ]
            )
        )
    return (
        f'<div class="slide-assets assets-count-{asset_count}">'
        f'{"".join(items)}'
        "</div>"
    )


def _render_slide(slide: SiteSlideRecord, manifest: SiteManifestRecord) -> str:
    header_html = _render_markdown(slide.header_markdown) or ""
    content_html = _render_markdown(slide.content_markdown) or "<p></p>"
    notes_html = _render_markdown(slide.speaker_notes) or ""
    layout_class = _layout_class(slide, manifest.default_layout_hint)
    height_class = _height_mode_class(slide, manifest)
    image_max_height_vh = _image_max_height_vh(slide, manifest)
    assets_html = _render_assets(slide, image_max_height_vh)
    columns_main_html = "\n".join(
        [
            '<div class="slide-columns">',
            f'  <article class="slide-content slide-column-text">{content_html}</article>',
            (
                f'  <div class="slide-column-media">{assets_html}</div>'
                if assets_html
                else '  <div class="slide-column-media"></div>'
            ),
            "</div>",
        ]
    )

    return "\n".join(
        [
            (
                f'<section class="slide {layout_class} {height_class}" '
                f'data-slide-index="{slide.index - 1}" id="slide-{slide.index:02d}">'
            ),
            '  <div class="slide-shell">',
            f'    <header class="slide-meta">Slide {slide.index:02d}</header>',
            f'    <div class="slide-header">{header_html}</div>' if header_html else "",
            '    <div class="slide-main">',
            (
                f"      {columns_main_html}"
                if layout_class == "layout-columns"
                else (
                    "\n".join(
                        [
                            f"      {_render_text_two_columns(slide.content_markdown)}",
                            f"      {assets_html}" if assets_html else "",
                        ]
                    )
                    if layout_class == "layout-text-2col"
                    else (
                        "\n".join(
                            [
                                '      <article class="slide-content">',
                                content_html,
                                "      </article>",
                                f"      {assets_html}" if assets_html else "",
                            ]
                        )
                    )
                )
            ),
            "    </div>",
            '    <aside class="slide-notes" data-notes="true">',
            notes_html,
            "    </aside>",
            "  </div>",
            "</section>",
        ]
    )


def build_index_html(
    manifest: SiteManifestRecord, config: SiteRenderConfig, source_dir: Path
) -> str:
    title = (
        html.escape(Path(manifest.source_file).stem)
        if manifest.source_file
        else "Slideshow Website"
    )
    slides_html = "\n".join(_render_slide(slide, manifest) for slide in manifest.slides)
    slide_count = len(manifest.slides)

    return "\n".join(
        [
            "<!doctype html>",
            '<html lang="en">',
            "<head>",
            '  <meta charset="utf-8" />',
            '  <meta name="viewport" content="width=device-width,initial-scale=1" />',
            f"  <title>{title}</title>",
            '  <meta name="color-scheme" content="light" />',
            f'  <meta name="description" content="Generated slideshow website for {title}" />',
            '  <link rel="stylesheet" href="styles.css" />',
            "</head>",
            "<body>",
            '  <div class="site-bg"></div>',
            (
                f'  <main id="slides-root" data-notes-delay-ms="{config.notes_delay_ms}" '
                f'data-transition-ms="{config.transition_ms}" '
                f'data-slide-count="{slide_count}">'
            ),
            slides_html,
            "  </main>",
            '  <nav class="progress" aria-label="Slide progress">',
            '    <div class="progress-track"><div id="progress-fill"></div></div>',
            "  </nav>",
            '  <script src="app.js"></script>',
            "</body>",
            "</html>",
        ]
    )
