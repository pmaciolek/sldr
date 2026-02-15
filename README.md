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
  - `content_markdown` (slide text converted to markdown-like content)
  - `speaker_notes`
  - `assets` list with relative paths and media types
  - extraction warnings for unsupported objects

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

