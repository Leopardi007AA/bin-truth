"""Split train_extra frames by physical object into train/val ImageFolder trees.

Expected flat filenames: <taxonomy-class>_<object-id>_<view-number>.jpg|png.
The script stops on empty or unparseable input; it never invents samples or labels.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import random
import shutil
import sys
import yaml

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def parse_name(path: Path, classes: list[str]):
    stem = path.stem
    for label in sorted(classes, key=len, reverse=True):
        prefix = label + "_"
        if not stem.startswith(prefix):
            continue
        remainder = stem[len(prefix):]
        if "_" not in remainder:
            continue
        object_id, view = remainder.rsplit("_", 1)
        if object_id and view.isdigit():
            return label, object_id
    return None


def split(input_dir: Path, output_dir: Path, taxonomy_path: Path, val_fraction: float, seed: int):
    taxonomy = yaml.safe_load(taxonomy_path.read_text(encoding="utf-8"))
    classes = [row["id"] for row in taxonomy["classes"]]
    files = sorted(p for p in input_dir.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
    if not files:
        raise ValueError(f"No image files found under {input_dir}; collect real photos first.")
    groups: dict[str, dict[str, list[Path]]] = defaultdict(lambda: defaultdict(list))
    for path in files:
        parsed = parse_name(path, classes)
        if not parsed:
            raise ValueError(f"Cannot parse class/object/view from filename: {path.name}")
        label, object_id = parsed
        groups[label][object_id].append(path)

    rng = random.Random(seed)
    assignment: dict[tuple[str, str], str] = {}
    for label in classes:
        object_ids = sorted(groups.get(label, {}))
        if len(object_ids) < 2:
            raise ValueError(f"Class {label} needs at least two distinct objects for a train/val split; got {len(object_ids)}.")
        rng.shuffle(object_ids)
        n_val = max(1, round(len(object_ids) * val_fraction))
        n_val = min(n_val, len(object_ids) - 1)
        val_ids = set(object_ids[:n_val])
        assignment.update({(label, object_id): ("val" if object_id in val_ids else "train") for object_id in object_ids})

    if output_dir.exists():
        shutil.rmtree(output_dir)
    counts = {"train": Counter(), "val": Counter()}
    object_sets = {"train": set(), "val": set()}
    for label, objects in groups.items():
        for object_id, paths in objects.items():
            subset = assignment[(label, object_id)]
            object_sets[subset].add((label, object_id))
            for path in paths:
                destination = output_dir / subset / label / path.name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, destination)
                counts[subset][label] += 1
    overlap = object_sets["train"] & object_sets["val"]
    if overlap:
        raise AssertionError(f"Object leakage between train and val: {sorted(overlap)}")
    print(f"Objects split by class with seed={seed}, val_fraction={val_fraction}:")
    for label in classes:
        train_objects = sum(assignment.get((label, oid)) == "train" for oid in groups.get(label, {}))
        val_objects = sum(assignment.get((label, oid)) == "val" for oid in groups.get(label, {}))
        print(f"  {label}: train={counts['train'][label]} images/{train_objects} objects; val={counts['val'][label]} images/{val_objects} objects")
    print(f"Wrote ImageFolder split to {output_dir} (generated data is not committed).")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--taxonomy", type=Path, default=Path(__file__).resolve().parents[2] / "rules" / "taxonomy.yaml")
    parser.add_argument("--val-fraction", type=float, default=0.15)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if not 0 < args.val_fraction < 0.5:
        parser.error("--val-fraction must be >0 and <0.5")
    try:
        split(args.input_dir, args.output_dir, args.taxonomy, args.val_fraction, args.seed)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
