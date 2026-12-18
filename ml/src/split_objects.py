"""Split human-labelled frames by physical object, never by individual view.

Names are <taxonomy-class>_<object-id>_<view-number>.(jpg|jpeg|png|webp).
The original parse_name() and split(input_dir, output_dir, taxonomy_path,
val_fraction, seed) APIs remain available. No data is downloaded or invented.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import random
import re
import sys
from typing import Iterable

from PIL import Image, ImageOps
import yaml

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
DEFAULT_TAXONOMY = Path(__file__).resolve().parents[2] / "rules" / "taxonomy.yaml"
DEFAULT_SEED = 42
DEFAULT_VAL_FRACTION = 0.15
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\Z")
PUBLIC_LIMITATION = (
    "Public images without physical-object IDs use one source-scoped relative "
    "file path per assumed object (random 85/15 at the default fraction). "
    "Identical normalized content is deduplicated and linked, but distinct "
    "photos of the same unknown physical object cannot be detected; "
    "object-level independence is therefore not guaranteed for public data."
)


def load_classes(taxonomy_path: Path) -> list[str]:
    taxonomy = yaml.safe_load(Path(taxonomy_path).read_text(encoding="utf-8"))
    if not isinstance(taxonomy, dict) or not isinstance(taxonomy.get("classes"), list):
        raise ValueError("Taxonomy must contain an ordered classes list.")
    classes = [row.get("id") if isinstance(row, dict) else None for row in taxonomy["classes"]]
    if not classes or any(not isinstance(c, str) or not SAFE_ID.fullmatch(c) for c in classes):
        raise ValueError("Taxonomy class IDs must be safe, nonempty identifiers.")
    if len(set(classes)) != len(classes):
        raise ValueError("Taxonomy contains duplicate class IDs.")
    return classes


def parse_name(path: Path, classes: list[str]):
    """Read an explicit human label; do not infer it from image content."""
    stem = Path(path).stem
    for label in sorted(classes, key=len, reverse=True):
        prefix = label + "_"
        if stem.startswith(prefix):
            remainder = stem[len(prefix):]
            if "_" not in remainder:
                continue
            object_id, view = remainder.rsplit("_", 1)
            if SAFE_ID.fullmatch(object_id) and view.isascii() and view.isdigit() and int(view) > 0:
                return label, object_id
    return None


def validate_source_id(source: str) -> str:
    if not isinstance(source, str) or not SAFE_ID.fullmatch(source):
        raise ValueError("Source ID must be a safe identifier (letters, digits, '-' and '_').")
    return source


def validate_roots(inputs: Iterable[Path], output_dir: Path) -> tuple[list[Path], Path]:
    """Reject overlap, traversal and existing output; never remove caller paths."""
    raw_inputs = [Path(p).absolute() for p in inputs]
    raw_output = Path(output_dir).absolute()
    for path in raw_inputs + [raw_output]:
        if ".." in path.parts:
            raise ValueError(f"Parent traversal is not allowed: {path}")
        if any(parent.is_symlink() for parent in (path, *path.parents)):
            raise ValueError(f"Symlink path components are not allowed: {path}")
    resolved_inputs = [p.resolve(strict=True) for p in raw_inputs]
    output = raw_output.resolve()
    if output.exists() or output.is_symlink():
        raise ValueError(f"Output already exists; choose a new directory: {output}")
    for root in resolved_inputs:
        if output == root or output.is_relative_to(root) or root.is_relative_to(output):
            raise ValueError(f"Input and output must be disjoint (not nested): {root}, {output}")
    for index, root in enumerate(resolved_inputs):
        for other in resolved_inputs[index + 1:]:
            if root == other or root.is_relative_to(other) or other.is_relative_to(root):
                raise ValueError(f"Input source roots must also be disjoint: {root}, {other}")
    return resolved_inputs, output


def discover_files(root: Path, extensions: set[str]) -> list[Path]:
    root = Path(root)
    if not root.is_dir():
        raise ValueError(f"Input must be a directory: {root}")
    paths = sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix())
    for path in paths:
        if path.is_symlink():
            raise ValueError(f"Symlink input is not allowed: {path}")
    return [p for p in paths if p.is_file() and p.suffix.lower() in extensions]


def clean_image_bytes(path: Path, *, jpeg: bool = False) -> bytes:
    """Bake EXIF orientation, strip all metadata, and encode reproducibly.

    PNG is lossless and canonical for preparation/hashing; extraction requires
    JPEG filenames. A fresh image prevents inherited EXIF, GPS, ICC and comments.
    Multi-frame images are rejected rather than silently taking the first view.
    """
    try:
        with Image.open(path) as original:
            if getattr(original, "n_frames", 1) != 1:
                raise ValueError("Multi-frame images are not supported")
            image = ImageOps.exif_transpose(original)
            image.load()
            has_alpha = "A" in image.getbands() or "transparency" in image.info
            converted = image.convert("RGBA" if has_alpha and not jpeg else "RGB")
            clean = Image.new(converted.mode, converted.size)
            clean.paste(converted)
            buffer = BytesIO()
            if jpeg:
                clean.save(buffer, format="JPEG", quality=95, subsampling=0, optimize=False, exif=b"")
            else:
                clean.save(buffer, format="PNG", compress_level=6, optimize=False)
            return buffer.getvalue()
    except Exception as exc:
        raise ValueError(f"Cannot safely decode image {path}: {exc}") from exc


@dataclass(frozen=True)
class Sample:
    path: Path
    label: str
    object_id: str
    source: str
    relative_path: str
    sha256: str
    source_sha256: str

    @property
    def object_key(self) -> tuple[str, str]:
        return self.source, self.object_id


def make_sample(path: Path, label: str, object_id: str, source: str, root: Path) -> Sample:
    path = Path(path)
    data = clean_image_bytes(path)
    return Sample(
        path=path, label=label, object_id=object_id, source=validate_source_id(source),
        relative_path=path.relative_to(root).as_posix(),
        sha256=hashlib.sha256(data).hexdigest(),
        source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )


def extra_samples(root: Path, classes: list[str], source: str = "train_extra") -> list[Sample]:
    """Nested directories namespace physical IDs (e.g. each contributor)."""
    samples = []
    for path in discover_files(root, IMAGE_EXTS):
        parsed = parse_name(path, classes)
        if not parsed:
            raise ValueError(f"Cannot parse class/object/view from filename: {path}")
        label, object_id = parsed
        parent = path.relative_to(root).parent.as_posix()
        scoped_id = f"object:{object_id}" if parent == "." else f"object:{parent}/{object_id}"
        samples.append(make_sample(path, label, scoped_id, source, root))
    if not samples:
        raise ValueError(f"No image files found under {root}; collect real photos first.")
    return samples


def build_plan(samples: list[Sample], classes: list[str], output_dir: Path,
               val_fraction: float = DEFAULT_VAL_FRACTION, seed: int = DEFAULT_SEED,
               *, allow_missing: bool = False, provenance: dict | None = None,
               skipped: list[dict] | None = None, limitations: list[str] | None = None) -> dict:
    """Deduplicate, link shared-content objects, then split connected groups."""
    if not math.isfinite(val_fraction) or not 0 < val_fraction < 0.5:
        raise ValueError("val_fraction must be finite, >0 and <0.5.")
    if (not classes or len(set(classes)) != len(classes)
            or any(not isinstance(c, str) or not SAFE_ID.fullmatch(c) for c in classes)):
        raise ValueError("Classes must be unique safe taxonomy identifiers.")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer.")
    if not samples:
        raise ValueError("No usable images found; collect verified real data first.")
    samples = sorted(samples, key=lambda s: (s.source, s.relative_path, s.label, s.object_id))
    parent = {s.object_key: s.object_key for s in samples}
    object_labels: dict[tuple[str, str], str] = {}

    def find(key):
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    def union(left, right):
        a, b = find(left), find(right)
        if a != b:
            parent[max(a, b)] = min(a, b)

    unique: dict[str, Sample] = {}
    duplicate_pairs = []
    for sample in samples:
        if sample.label not in classes:
            raise ValueError(f"Unknown label {sample.label!r}: {sample.path}")
        previous_label = object_labels.setdefault(sample.object_key, sample.label)
        if previous_label != sample.label:
            raise ValueError(f"Contradictory labels for physical object {sample.object_key}: "
                             f"{previous_label}, {sample.label}")
        previous = unique.get(sample.sha256)
        if previous is None:
            unique[sample.sha256] = sample
        else:
            if previous.label != sample.label:
                raise ValueError(f"Contradictory duplicate labels: {previous.path} ({previous.label}) "
                                 f"and {sample.path} ({sample.label}); SHA-256={sample.sha256}")
            union(previous.object_key, sample.object_key)
            duplicate_pairs.append((sample, previous))

    groups: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for sample in samples:
        groups[sample.label].add(find(sample.object_key))
    missing = [label for label in classes if not groups[label]]
    if missing and not allow_missing:
        raise ValueError(f"All taxonomy classes are required; missing: {', '.join(missing)}. "
                         "Only prepare_data.py permits --allow-missing for incomplete preparation.")
    assignment = {}
    rng = random.Random(seed)
    for label in classes:
        keys = sorted(groups[label])
        if not keys and allow_missing:
            continue
        if len(keys) < 2:
            raise ValueError(f"Class {label} needs at least two distinct objects/independent "
                             f"groups after deduplication; got {len(keys)}.")
        rng.shuffle(keys)
        n_val = min(len(keys) - 1, max(1, round(len(keys) * val_fraction)))
        val_keys = set(keys[:n_val])
        assignment.update({key: "val" if key in val_keys else "train" for key in keys})

    def describe(sample):
        group = find(sample.object_key)
        group_id = hashlib.sha256(json.dumps(group, separators=(",", ":")).encode()).hexdigest()
        return {"input_path": str(sample.path), "relative_path": sample.relative_path,
                "class": sample.label, "object_id": f"{sample.source}:{sample.object_id}",
                "source_object_id": sample.object_id, "source": sample.source,
                "split": assignment[group], "split_group": group_id,
                "sha256": sample.sha256, "source_sha256": sample.source_sha256}

    records = []
    destinations = set()
    for sample in unique.values():
        record = describe(sample)
        identity = json.dumps([sample.source, sample.relative_path], separators=(",", ":"))
        name = f"{sample.source}_{hashlib.sha256(identity.encode()).hexdigest()}.png"
        relative_output = f"{record['split']}/{sample.label}/{name}"
        if relative_output in destinations:
            raise ValueError(f"Output naming collision: {relative_output}")
        destinations.add(relative_output)
        record["path"] = relative_output
        records.append(record)
    duplicate_records = []
    for duplicate, kept in duplicate_pairs:
        record = describe(duplicate)
        record["kept_input_path"] = str(kept.path)
        duplicate_records.append(record)

    counts = {}
    for label in classes:
        counts[label] = {}
        for subset in ("train", "val"):
            kept = [r for r in records if r["class"] == label and r["split"] == subset]
            original = [s for s in samples if s.label == label and assignment[find(s.object_key)] == subset]
            counts[label][subset] = {
                "images": len(kept),
                "objects": len({(r["source"], r["object_id"]) for r in kept}),
                "input_objects": len({s.object_key for s in original}),
                "split_groups": len({r["split_group"] for r in kept}),
            }
    # Explicit invariants also guard future changes to the grouping algorithm.
    train_hashes = {r["sha256"] for r in records if r["split"] == "train"}
    val_hashes = {r["sha256"] for r in records if r["split"] == "val"}
    if train_hashes & val_hashes:
        raise AssertionError("Identical-content leakage between train and val.")
    for label in classes:
        if label not in missing and any(counts[label][s]["images"] == 0 for s in ("train", "val")):
            raise AssertionError(f"Empty split for present class: {label}")

    return {
        "schema_version": 1, "output_dir": str(output_dir), "class_order": classes,
        "label_to_index": {label: index for index, label in enumerate(classes)},
        "complete_for_training": not missing, "missing_classes": missing,
        "policy": {"seed": seed, "val_fraction": val_fraction,
                   "validation_count": "min(n-1, max(1, round(n * val_fraction))) per class",
                   "rounding": "Python round (ties to even); n is independent object groups",
                   "split_unit": "source-scoped physical object, linked by identical normalized content",
                   "deduplication": "SHA-256 of orientation-corrected metadata-free lossless PNG bytes",
                   "image_encoding": "PNG; EXIF/GPS/ICC/comments removed; no augmentation",
                   "allow_missing": allow_missing,
                   "benchmark": "Calibration/test are not inputs and must remain separate."},
        "imagefolder_label_note": "ImageFolder normally sorts classes alphabetically. Training must "
                                  "explicitly remap targets to this taxonomy order / labels.json.",
        "sources": provenance or {}, "limitations": limitations or [],
        "counts": counts,
        "totals": {"input_images": len(samples), "written_images": len(records),
                   "duplicate_images_removed": len(duplicate_records),
                   "input_objects": len(parent),
                   "independent_groups": len({find(key) for key in parent}),
                   "train_images": sum(r["split"] == "train" for r in records),
                   "val_images": sum(r["split"] == "val" for r in records)},
        "skipped": skipped or [], "records": records, "duplicates": duplicate_records,
    }


def write_plan(plan: dict, *, dry_run: bool = False) -> dict:
    output = Path(plan["output_dir"])
    if output.exists() or output.is_symlink():
        raise ValueError(f"Output already exists; choose a new directory: {output}")
    for label in plan["class_order"]:
        if not isinstance(label, str) or not SAFE_ID.fullmatch(label):
            raise ValueError(f"Unsafe output class identifier: {label!r}")
    for record in plan["records"]:
        relative = Path(record["path"])
        if (relative.is_absolute() or ".." in relative.parts or len(relative.parts) != 3
                or relative.parts[:2] != (record["split"], record["class"])
                or record["split"] not in {"train", "val"}
                or record["class"] not in plan["class_order"]):
            raise ValueError(f"Unsafe output record path: {record['path']}")
    if not dry_run:
        # Exclusive creation, not rmtree: failure leaves a clearly marked new tree.
        output.mkdir(parents=True, exist_ok=False)
        marker = output / ".incomplete"
        marker.write_text("Preparation incomplete. Inspect this new tree; no input was deleted.\n", encoding="utf-8")
        for subset in ("train", "val"):
            for label in plan["class_order"]:
                (output / subset / label).mkdir(parents=True, exist_ok=False)
        for record in plan["records"]:
            source = Path(record["input_path"])
            if hashlib.sha256(source.read_bytes()).hexdigest() != record["source_sha256"]:
                raise ValueError(f"Source bytes changed during preparation: {source}")
            data = clean_image_bytes(source)
            if hashlib.sha256(data).hexdigest() != record["sha256"]:
                raise ValueError(f"Input changed during preparation: {record['input_path']}")
            with (output / record["path"]).open("xb") as handle:
                handle.write(data)
        for name, data in (("manifest.json", plan), ("labels.json", plan["class_order"])):
            with (output / name).open("x", encoding="utf-8") as handle:
                json.dump(data, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
        marker.unlink()
    print(f"{'DRY RUN: planned' if dry_run else 'Wrote'} object split; "
          f"seed={plan['policy']['seed']}, val_fraction={plan['policy']['val_fraction']}")
    for label in plan["class_order"]:
        train, val = plan["counts"][label]["train"], plan["counts"][label]["val"]
        print(f"  {label}: train={train['images']} images/{train['objects']} objects; "
              f"val={val['images']} images/{val['objects']} objects")
    print(f"Duplicates removed: {plan['totals']['duplicate_images_removed']}; output: {output}")
    if not plan["complete_for_training"]:
        print("INCOMPLETE PREPARATION ONLY; missing classes: " + ", ".join(plan["missing_classes"]))
    for limitation in plan["limitations"]:
        print("LIMITATION: " + limitation)
    return plan


def split(input_dir: Path, output_dir: Path, taxonomy_path: Path,
          val_fraction: float, seed: int, *, dry_run: bool = False):
    """Compatibility wrapper for named extra frames; all classes are required."""
    roots, output = validate_roots([input_dir], output_dir)
    classes = load_classes(taxonomy_path)
    samples = extra_samples(roots[0], classes)
    plan = build_plan(samples, classes, output, val_fraction, seed,
                      limitations=["Extra labels are supplied in filenames by humans; this script "
                                    "does not verify label correctness. Reuse an object ID for all "
                                    "its views within the same relative parent directory."])
    return write_plan(plan, dry_run=dry_run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True, help="New, disjoint output directory; never overwritten.")
    parser.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    parser.add_argument("--val-fraction", type=float, default=DEFAULT_VAL_FRACTION)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--dry-run", action="store_true", help="Validate and plan without creating any files.")
    args = parser.parse_args()
    try:
        split(args.input_dir, args.output_dir, args.taxonomy, args.val_fraction, args.seed, dry_run=args.dry_run)
    except (ValueError, OSError, yaml.YAMLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
