"""Create orientation-corrected RGB images without EXIF/GPS, preserving raw originals."""
from __future__ import annotations
import argparse
from pathlib import Path
from PIL import Image, ImageOps


def strip_metadata(input_dir: Path, output_dir: Path) -> int:
    source, target = input_dir.resolve(), output_dir.resolve()
    if source == target or target.is_relative_to(source) or source.is_relative_to(target):
        raise ValueError("Use separate, non-overlapping input/output directories")
    if target.exists():
        raise ValueError("Output already exists; do not overwrite original photos")
    files = sorted(p for p in source.rglob("*") if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})
    if not files:
        raise ValueError("No real image files found")
    # Decode all originals before creating the destination tree.
    for path in files:
        with Image.open(path) as image:
            image.verify()
    target.mkdir(parents=True)
    for path in files:
        destination = target / path.relative_to(source)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(path) as image:
            oriented = ImageOps.exif_transpose(image).convert("RGB")
            clean = Image.frombytes("RGB", oriented.size, oriented.tobytes())
            options = {"quality": 95} if destination.suffix.lower() in {".jpg", ".jpeg", ".webp"} else {}
            clean.save(destination, **options)
    return len(files)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(f"Processed {strip_metadata(args.input_dir, args.output_dir)} images; originals unchanged")
        return 0
    except (ValueError, OSError) as exc:
        parser.exit(2, f"ERROR: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
