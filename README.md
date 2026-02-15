# PPTX to Slideshow + Static Site

This project implements:

- Part 1: convert `.pptx` into an editable `slideshow/` package
- Part 2: generate a static scrolling website from that package

## Part 1

Part 1 pipeline:

- Extract text and speaker notes from a `.pptx`
- Create a `slideshow/` directory with per-slide subdirectories
- Export slide assets into each slide folder
- Generate an editable `manifest.md` that will drive Part 2 static website generation
- Preserve richer text semantics from PPTX:
  - title/subtitle -> markdown headings
  - bullet-like paragraphs -> markdown lists
  - run emphasis (bold/italic)
  - hyperlinks -> markdown links
  - monospace font blocks (e.g. Courier/Consolas) -> fenced code blocks

## Requirements

- Python 3.10+
- Dependencies from `requirements.txt`

Install:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

Run the converter:

```bash
python -m src.pptx_to_slideshow path/to/deck.pptx --out slideshow
```

Options:

- `--overwrite`: remove and recreate the output directory if it exists
- `--verbose`: print extraction progress

## Output Structure

```text
slideshow/
  manifest.md
  slide-01/
    asset-001.png
    asset-002.jpeg
  slide-02/
    ...
```

## Manifest Contract

`slideshow/manifest.md` contains:

- global defaults for conversion behavior
- one section per slide with:
  - `instructions` (editable conversion hints)
  - `header_markdown` (separate extracted slide header/title)
  - `content_markdown` (slide text converted to markdown-like content)
  - `speaker_notes`
  - `assets` list with relative paths and media types
  - `layout_metadata` with extracted-content counts and suggested layout hint

To influence Part 2 website generation, edit each slide's `instructions` block:

- `asset_mode: keep` means embed assets as-is
- `asset_mode: markdown` means convert assets to markdown during website generation

## Part 1 Validation

After conversion, run:

```bash
python scripts/validate_slideshow.py slideshow
```

This validates:

- `manifest.md` presence and basic shape
- `slide-XX` directory presence and sequence

## Part 2 Usage

Generate a static scrolling website from an existing `slideshow/` directory:

```bash
python -m src.slideshow_to_site slideshow --out site
```

Options:

- `--overwrite`: remove and recreate the output directory if it exists
- `--notes-delay-ms`: delay before speaker notes reveal (default: `320`)
- `--transition-ms`: transition duration for slide movement and zoom effects (default: `700`)
- `--verbose`: print generation progress

### Part 2 Output

```text
site/
  index.html
  styles.css
  app.js
  manifest.md
  slide-01/
  slide-02/
  ...
```

Website behavior:

- One full-screen section per slide
- Mouse wheel / trackpad transitions between consecutive slides
- Subtle zoom in/out effect for active/inactive slides
- `content_markdown` shown immediately
- `speaker_notes` revealed shortly after with a downward fade-in animation
- YouTube links in `content_markdown` (plain URL or markdown link) auto-render as embedded video players

## Part 2 Manifest Layout Controls

Part 2 reads controls from `slideshow/manifest.md` defaults and per-slide `instructions`.

### Defaults block (global)

```yaml
default_asset_mode: keep
default_layout_hint: auto
default_page_height_mode: viewport
default_image_max_height_vh: 60
```

### Per-slide instructions

```yaml
asset_mode: keep
layout_hint: auto
page_height_mode: viewport
image_max_height_vh: 60
asset_overrides: {}
```

Supported `layout_hint` values:

- `auto`
- `hero`
- `columns`
- `text-2col`
- `text-only`
- `media-only`
- `grid-2x1`
- `grid-2x2`

When `layout_hint: auto`, the site generator will use `layout_metadata.suggested_layout_hint` (if present) before falling back to plain `auto`.
When `layout_hint: columns`, the site uses a text/media split: `content_markdown` renders in one column and assets render in the other, while `header_markdown` renders above both.
When `layout_hint: text-2col`, `content_markdown` is split into two reading columns.

Supported `page_height_mode` values:

- `viewport` (same fixed viewport-height slide pages)
- `content` (auto content-height mode)

`image_max_height_vh` limits image height in viewport units (clamped to safe range).
