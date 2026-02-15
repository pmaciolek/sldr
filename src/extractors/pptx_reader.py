from __future__ import annotations

from collections.abc import Iterable

from pptx import Presentation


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


def _paragraph_to_markdown(paragraph) -> str:
    text = "".join(run.text for run in paragraph.runs).strip()
    if not text:
        return ""

    level = paragraph.level or 0
    if level > 0:
        return f"{'  ' * level}- {text}"
    return text


def _textframe_to_markdown(text_frame) -> str:
    lines: list[str] = []
    for paragraph in text_frame.paragraphs:
        md_line = _paragraph_to_markdown(paragraph)
        if md_line:
            lines.append(md_line)

    return "\n".join(lines).strip()


def extract_slide_markdown(slide) -> str:
    text_blocks: list[str] = []
    for shape in sorted_shapes(slide.shapes):
        if not getattr(shape, "has_text_frame", False):
            continue

        block = _textframe_to_markdown(shape.text_frame)
        if block:
            text_blocks.append(block)

    return "\n\n".join(text_blocks).strip()


def extract_speaker_notes(slide) -> str:
    if not getattr(slide, "has_notes_slide", False):
        return ""

    notes_slide = slide.notes_slide
    text_frame = getattr(notes_slide.notes_text_frame, "text", "")
    return text_frame.strip()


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

