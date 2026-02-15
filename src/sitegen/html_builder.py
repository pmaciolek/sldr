from __future__ import annotations

import html
from pathlib import Path

import markdown

from src.models import SiteManifestRecord, SiteRenderConfig, SiteSlideRecord


def _render_markdown(text: str) -> str:
    if not text.strip():
        return ""
    return markdown.markdown(
        text,
        extensions=["extra", "sane_lists", "nl2br"],
        output_format="html5",
    )


def _layout_class(slide: SiteSlideRecord, default_layout_hint: str) -> str:
    value = (slide.instructions.layout_hint or default_layout_hint or "auto").strip().lower()
    if value not in {"auto", "hero", "columns"}:
        return "layout-auto"
    return f"layout-{value}"


def _render_assets(slide: SiteSlideRecord) -> str:
    if not slide.assets:
        return ""

    items: list[str] = []
    for asset in slide.assets:
        src = html.escape(asset.rel_path, quote=True)
        alt = html.escape(f"Slide {slide.index:02d} asset", quote=True)
        items.append(
            "\n".join(
                [
                    '<figure class="asset-card">',
                    f'  <img src="{src}" alt="{alt}" loading="lazy" />',
                    "</figure>",
                ]
            )
        )
    return f'<div class="slide-assets">{"".join(items)}</div>'


def _render_slide(slide: SiteSlideRecord, manifest: SiteManifestRecord) -> str:
    content_html = _render_markdown(slide.content_markdown) or "<p></p>"
    notes_html = _render_markdown(slide.speaker_notes) or ""
    layout_class = _layout_class(slide, manifest.default_layout_hint)
    assets_html = _render_assets(slide)

    return "\n".join(
        [
            (
                f'<section class="slide {layout_class}" '
                f'data-slide-index="{slide.index - 1}" id="slide-{slide.index:02d}">'
            ),
            '  <div class="slide-shell">',
            f'    <header class="slide-meta">Slide {slide.index:02d}</header>',
            '    <article class="slide-content">',
            content_html,
            "    </article>",
            assets_html if assets_html else "",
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
