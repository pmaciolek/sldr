from __future__ import annotations

from collections.abc import Iterable
import re

from pptx import Presentation

from src.models import ShapeMetadata, SlideLayoutMetadata

BULLET_RE = re.compile(r"^\s*[•◦▪▫‣⁃●○◆◇■□\-*–—]\s+")
MONOSPACE_FONT_HINTS = (
    "courier",
    "consolas",
    "monaco",
    "menlo",
    "fira code",
    "jetbrains mono",
    "source code",
    "inconsolata",
    "lucida console",
)


def load_presentation(path: str) -> Presentation:
    return Presentation(path)


def sorted_shapes(shapes: Iterable) -> list:
    return sorted(
        shapes,
        key=lambda shape: (
            getattr(shape, "top", 0),
            getattr(shape, "left", 0),
            getattr(shape, "shape_id", 0),
        ),
    )


def _placeholder_role(shape) -> str:
    if not getattr(shape, "is_placeholder", False):
        return "body"
    placeholder_format = getattr(shape, "placeholder_format", None)
    placeholder_type = getattr(placeholder_format, "type", None)
    type_label = str(placeholder_type).upper() if placeholder_type is not None else ""
    if "TITLE" in type_label and "SUBTITLE" not in type_label:
        return "title"
    if "SUBTITLE" in type_label:
        return "subtitle"
    return "body"


def _run_to_markdown(run) -> str:
    text = (run.text or "").replace("\x0b", "\n")
    if not text:
        return ""

    leading_ws = text[: len(text) - len(text.lstrip())]
    trailing_ws = text[len(text.rstrip()) :]
    core_text = text.strip()
    if not core_text:
        return text

    hyperlink = getattr(getattr(run, "hyperlink", None), "address", None)
    if hyperlink:
        core_text = f"[{core_text}]({hyperlink})"

    is_bold = bool(getattr(getattr(run, "font", None), "bold", False))
    is_italic = bool(getattr(getattr(run, "font", None), "italic", False))
    if is_bold and is_italic:
        core_text = f"***{core_text}***"
    elif is_bold:
        core_text = f"**{core_text}**"
    elif is_italic:
        core_text = f"*{core_text}*"
    return f"{leading_ws}{core_text}{trailing_ws}"


def _normalize_list_text(text: str) -> str:
    return BULLET_RE.sub("", text).strip()


def _is_monospace_font_name(font_name: str | None) -> bool:
    if not font_name:
        return False
    normalized = font_name.strip().lower()
    return any(hint in normalized for hint in MONOSPACE_FONT_HINTS)


def _textframe_is_code(text_frame) -> bool:
    explicit_fonts: list[str] = []
    mono_count = 0
    for paragraph in text_frame.paragraphs:
        for run in paragraph.runs:
            run_text = (run.text or "").strip()
            if not run_text:
                continue
            font_name = getattr(getattr(run, "font", None), "name", None)
            if not font_name:
                continue
            explicit_fonts.append(font_name)
            if _is_monospace_font_name(font_name):
                mono_count += 1

    if not explicit_fonts:
        return False
    return (mono_count / len(explicit_fonts)) >= 0.6


def _textframe_to_code_block(text_frame) -> str:
    raw_lines: list[str] = []
    for paragraph in text_frame.paragraphs:
        line = "".join((run.text or "") for run in paragraph.runs).replace("\x0b", "\n")
        if "\n" in line:
            raw_lines.extend(line.splitlines())
        else:
            raw_lines.append(line)

    while raw_lines and raw_lines[0] == "":
        raw_lines.pop(0)
    while raw_lines and raw_lines[-1] == "":
        raw_lines.pop()
    if not raw_lines:
        return ""
    return "```text\n" + "\n".join(raw_lines) + "\n```"


def _paragraph_to_markdown(paragraph, *, list_context: bool = False) -> str:
    text = "".join(_run_to_markdown(run) for run in paragraph.runs).strip()
    if not text:
        return ""

    raw_level = paragraph.level or 0
    is_list_line = raw_level > 0 or bool(BULLET_RE.match(text)) or list_context
    normalized = _normalize_list_text(text)
    if is_list_line:
        return f"{'  ' * raw_level}- {normalized}"
    return normalized


def _textframe_to_markdown(text_frame, *, role: str = "body") -> str:
    if role == "body" and _textframe_is_code(text_frame):
        return _textframe_to_code_block(text_frame)

    lines: list[str] = []
    paragraphs = list(text_frame.paragraphs)
    nonempty_count = sum(1 for p in paragraphs if "".join(run.text for run in p.runs).strip())
    list_context = nonempty_count >= 3 and all((p.level or 0) == 0 for p in paragraphs)

    for idx, paragraph in enumerate(paragraphs):
        md_line = _paragraph_to_markdown(paragraph, list_context=list_context)
        if md_line:
            if role == "title" and idx == 0:
                md_line = f"# {md_line.lstrip('# ').strip()}"
            elif role == "subtitle" and idx == 0:
                md_line = f"## {md_line.lstrip('# ').strip()}"
            lines.append(md_line)

    return "\n".join(lines).strip()


def extract_slide_header_markdown(slide) -> str:
    header_blocks: list[str] = []
    for shape in sorted_shapes(slide.shapes):
        if not getattr(shape, "has_text_frame", False):
            continue
        role = _placeholder_role(shape)
        if role not in {"title", "subtitle"}:
            continue
        block = _textframe_to_markdown(shape.text_frame, role=role)
        if block:
            header_blocks.append(block)

    if header_blocks:
        return "\n\n".join(header_blocks).strip()

    # Fallback: first meaningful text block becomes header.
    for shape in sorted_shapes(slide.shapes):
        if not getattr(shape, "has_text_frame", False):
            continue
        block = _textframe_to_markdown(shape.text_frame, role="body")
        if block:
            first_line = block.splitlines()[0].strip()
            if first_line:
                return f"# {first_line.lstrip('# ').strip()}"
    return ""


def extract_slide_markdown(slide) -> str:
    text_blocks: list[str] = []
    header_ids: set[int] = set()
    for shape in sorted_shapes(slide.shapes):
        if not getattr(shape, "has_text_frame", False):
            continue
        if _placeholder_role(shape) in {"title", "subtitle"}:
            header_ids.add(getattr(shape, "shape_id", -1))

    used_fallback_header = False
    for shape in sorted_shapes(slide.shapes):
        if not getattr(shape, "has_text_frame", False):
            continue

        shape_id = getattr(shape, "shape_id", -1)
        if shape_id in header_ids:
            continue

        block = _textframe_to_markdown(shape.text_frame, role="body")
        if block:
            # If slide had no title/subtitle placeholders, the first block may be used as header fallback.
            if not header_ids and not used_fallback_header:
                used_fallback_header = True
                continue
            text_blocks.append(block)

    return "\n\n".join(text_blocks).strip()


def extract_speaker_notes(slide) -> str:
    if not getattr(slide, "has_notes_slide", False):
        return ""

    notes_slide = slide.notes_slide
    text_frame = getattr(notes_slide, "notes_text_frame", None)
    if text_frame is None:
        return ""
    return _textframe_to_markdown(text_frame)


def _shape_kind(shape) -> str:
    if getattr(shape, "image", None) is not None:
        return "image"
    if getattr(shape, "has_table", False):
        return "table"
    if getattr(shape, "has_chart", False):
        return "chart"
    if getattr(shape, "has_text_frame", False):
        return "text"
    return "other"


def extract_shape_metadata(slide) -> list[ShapeMetadata]:
    metadata: list[ShapeMetadata] = []
    for shape in sorted_shapes(slide.shapes):
        metadata.append(
            ShapeMetadata(
                name=getattr(shape, "name", f"shape-{getattr(shape, 'shape_id', 'unknown')}"),
                shape_kind=_shape_kind(shape),
                left=getattr(shape, "left", None),
                top=getattr(shape, "top", None),
                width=getattr(shape, "width", None),
                height=getattr(shape, "height", None),
            )
        )
    return metadata


def estimate_layout_metadata(
    slide,
    shape_metadata: list[ShapeMetadata],
    *,
    slide_width: int | None = None,
) -> SlideLayoutMetadata:
    shape_count = len(shape_metadata)
    text_count = sum(1 for shape in shape_metadata if shape.shape_kind == "text")
    image_count = sum(1 for shape in shape_metadata if shape.shape_kind == "image")
    table_count = sum(1 for shape in shape_metadata if shape.shape_kind == "table")
    chart_count = sum(1 for shape in shape_metadata if shape.shape_kind == "chart")
    other_count = sum(1 for shape in shape_metadata if shape.shape_kind == "other")

    image_centers = [
        (shape.left or 0) + (shape.width or 0) / 2
        for shape in shape_metadata
        if shape.shape_kind == "image"
    ]
    dominant_image_side = "none"
    if image_centers and slide_width:
        dominant_image_side = (
            "left" if (sum(image_centers) / len(image_centers)) < (slide_width / 2) else "right"
        )

    suggested_layout_hint = "auto"
    if image_count == 2 and text_count <= 1:
        suggested_layout_hint = "grid-2x1"
    elif image_count >= 4 and text_count <= 1:
        suggested_layout_hint = "grid-2x2"
    elif image_count >= 1 and text_count >= 1:
        suggested_layout_hint = "columns"
    elif image_count >= 1 and text_count == 0:
        suggested_layout_hint = "media-only"
    elif text_count >= 2 and image_count == 0:
        suggested_layout_hint = "columns"
    elif text_count >= 1 and any(_placeholder_role(shape) == "title" for shape in slide.shapes):
        suggested_layout_hint = "hero"

    return SlideLayoutMetadata(
        suggested_layout_hint=suggested_layout_hint,
        shape_count=shape_count,
        text_count=text_count,
        image_count=image_count,
        table_count=table_count,
        chart_count=chart_count,
        other_count=other_count,
        dominant_image_side=dominant_image_side,
    )


def extract_slide_warnings(slide) -> list[str]:
    warnings: list[str] = []
    for shape in sorted_shapes(slide.shapes):
        name = getattr(shape, "name", f"shape-{getattr(shape, 'shape_id', 'unknown')}")

        if getattr(shape, "has_chart", False):
            warnings.append(f'Unsupported chart object "{name}" was detected.')
            continue
        if getattr(shape, "has_table", False):
            warnings.append(f'Table object "{name}" was detected and may need manual conversion.')
            continue

        has_text = getattr(shape, "has_text_frame", False)
        has_image = getattr(shape, "image", None) is not None
        if not has_text and not has_image:
            shape_type = getattr(shape, "shape_type", None)
            if shape_type is not None:
                warnings.append(
                    f'Non-text/non-image shape "{name}" (type: {shape_type}) may require manual handling.'
                )

    # Keep warnings deterministic and compact.
    return sorted(set(warnings))

