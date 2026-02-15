from __future__ import annotations

from pathlib import Path

from src.extractors.pptx_reader import sorted_shapes
from src.models import AssetRecord


def _slide_dir_name(index: int) -> str:
    return f"slide-{index:02d}"


def _ext_or_default(ext: str | None) -> str:
    if ext and ext.strip():
        return ext.lower().strip(".")
    return "bin"


def _media_type_for_ext(ext: str) -> str:
    if ext == "jpg":
        return "image/jpeg"
    if ext in {"png", "gif", "bmp", "webp", "tiff", "svg", "jpeg"}:
        return f"image/{ext}"
    return "application/octet-stream"


def export_slide_assets(presentation, output_root: Path) -> dict[int, list[AssetRecord]]:
    assets_by_slide: dict[int, list[AssetRecord]] = {}

    for index, slide in enumerate(presentation.slides, start=1):
        slide_dir = output_root / _slide_dir_name(index)
        slide_dir.mkdir(parents=True, exist_ok=True)

        exported_assets: list[AssetRecord] = []
        asset_count = 0

        for shape in sorted_shapes(slide.shapes):
            image = getattr(shape, "image", None)
            if image is None:
                continue

            asset_count += 1
            ext = _ext_or_default(getattr(image, "ext", None))
            filename = f"asset-{asset_count:03d}.{ext}"
            file_path = slide_dir / filename
            file_path.write_bytes(image.blob)

            exported_assets.append(
                AssetRecord(
                    filename=filename,
                    rel_path=f"{slide_dir.name}/{filename}",
                    media_type=_media_type_for_ext(ext),
                )
            )

        assets_by_slide[index] = exported_assets

    return assets_by_slide
