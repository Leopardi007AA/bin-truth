"""Prepare existing, human-verified public class folders plus optional extra frames.

This command never downloads data. Supply a YAML class mapping and a JSON
provenance manifest, then review --dry-run before creating a NEW output tree.
The planned policy is seed 42 and validation fraction 0.15 per object group.
--allow-missing is for incomplete preparation only, not final training.
"""
from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import sys
from urllib.parse import urlparse

import yaml

try:  # Support both python -m ml.src.prepare_data and direct script execution.
    from .split_objects import (
        DEFAULT_SEED, DEFAULT_TAXONOMY, DEFAULT_VAL_FRACTION, IMAGE_EXTS,
        PUBLIC_LIMITATION, build_plan, discover_files, extra_samples,
        load_classes, make_sample, validate_roots, validate_source_id, write_plan,
    )
except ImportError:
    from split_objects import (
        DEFAULT_SEED, DEFAULT_TAXONOMY, DEFAULT_VAL_FRACTION, IMAGE_EXTS,
        PUBLIC_LIMITATION, build_plan, discover_files, extra_samples,
        load_classes, make_sample, validate_roots, validate_source_id, write_plan,
    )


def _text(value, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Provenance {field} must be a nonempty string.")
    value = value.strip()
    if any(marker in value.lower() for marker in ("replace_me", "todo", "<", ">")):
        raise ValueError(f"Provenance {field} still contains a template placeholder.")
    return value


def load_provenance(path: Path, source_ids: list[str]) -> dict:
    """Require explicit human confirmation of exact version, license and mapping.

    The license assertion must cover contents/individual images, not just a
    database or toolkit license. This is not automatic legal verification.
    No network request is made, including to the supplied dataset/license URLs.
    """
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(document, dict) or not isinstance(document.get("sources"), dict):
        raise ValueError("Source manifest must contain a sources object keyed by source ID.")
    verified = {}
    for source in source_ids:
        row = document["sources"].get(source)
        if not isinstance(row, dict):
            raise ValueError(f"Missing provenance for source {source!r}.")
        row = dict(row)
        for field in ("title", "url", "version", "license", "license_url", "access_date"):
            row[field] = _text(row.get(field), f"{source}.{field}")
        for field in ("url", "license_url"):
            parsed = urlparse(row[field])
            if parsed.scheme not in {"https", "http"} or not parsed.netloc:
                raise ValueError(f"{source}.{field} must be an explicit HTTP(S) URL.")
        try:
            accessed = date.fromisoformat(row["access_date"])
        except ValueError as exc:
            raise ValueError(f"{source}.access_date must be an ISO YYYY-MM-DD date.") from exc
        if accessed.isoformat() != row["access_date"] or accessed > date.today():
            raise ValueError(f"{source}.access_date must be a non-future YYYY-MM-DD date.")
        verification = row.get("verification")
        if not isinstance(verification, dict) or verification.get("human_confirmed") is not True:
            raise ValueError(f"{source} requires verification.human_confirmed=true AFTER human review.")
        verification = dict(verification)
        for field in ("verified_by", "notes"):
            verification[field] = _text(verification.get(field), f"{source}.verification.{field}")
        row["verification"] = verification
        verified[source] = row
    return verified


def load_mapping(path: Path, classes: list[str]) -> tuple[dict[str, str], dict[str, str]]:
    document = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(document, dict) or not isinstance(document.get("mapping"), dict):
        raise ValueError("Mapping YAML must contain a mapping object and an explicit skip object.")
    mapping = document["mapping"]
    skipped = document.get("skip", {})
    if not isinstance(skipped, dict):
        raise ValueError("Mapping skip must be an object of source folder -> reason.")
    for folder in list(mapping) + list(skipped):
        if not isinstance(folder, str) or not folder or folder in {".", ".."} or "/" in folder or "\\" in folder:
            raise ValueError(f"Unsafe public class-folder name in mapping: {folder!r}")
    overlap = set(mapping) & set(skipped)
    if overlap:
        raise ValueError(f"Folders cannot be both mapped and skipped: {sorted(overlap)}")
    for folder, label in mapping.items():
        if folder.strip().casefold() == "plastic":
            raise ValueError("Generic public 'plastic' must be explicitly skipped, never automatically split or relabelled.")
        if label not in classes:
            raise ValueError(f"Unknown taxonomy target {label!r} for public folder {folder!r}.")
    for folder, reason in skipped.items():
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"Skipped folder {folder!r} needs a human-readable reason.")
    return mapping, skipped


def public_samples(root: Path, classes: list[str], mapping: dict[str, str],
                   skip: dict[str, str], source: str):
    files = discover_files(root, IMAGE_EXTS)
    if not files:
        raise ValueError(f"No public image files found under {root}.")
    samples = []
    skipped_counts = {}
    for path in files:
        relative = path.relative_to(root)
        if len(relative.parts) < 2:
            raise ValueError(f"Public image is not inside a class folder: {path}")
        folder = relative.parts[0]
        if folder.strip().casefold() == "plastic" and folder not in skip:
            raise ValueError("Generic public 'plastic' must have an explicit skip entry.")
        if folder in skip:
            skipped_counts[folder] = skipped_counts.get(folder, 0) + 1
            continue
        if folder not in mapping:
            raise ValueError(f"Unmapped public folder {folder!r}; add an explicit mapping or skip reason.")
        # Without official object IDs, each full source-relative file is an
        # assumed object. Include nested paths to avoid basename collisions.
        object_id = "file:" + relative.as_posix()
        samples.append(make_sample(path, mapping[folder], object_id, source, root))
    skipped = [{"source": source, "folder": folder, "images": count, "reason": skip[folder]}
               for folder, count in sorted(skipped_counts.items())]
    return samples, skipped


def prepare_data(public_dir: Path, output_dir: Path, mapping_path: Path,
                 source_manifest_path: Path, *, extra_dir: Path | None = None,
                 taxonomy_path: Path = DEFAULT_TAXONOMY, public_source_id: str = "public",
                 extra_source_id: str = "train_extra", allow_missing: bool = False,
                 dry_run: bool = False) -> dict:
    public_source_id = validate_source_id(public_source_id)
    source_ids = [public_source_id]
    input_roots = [public_dir]
    if extra_dir is not None:
        extra_source_id = validate_source_id(extra_source_id)
        if extra_source_id == public_source_id:
            raise ValueError("Public and extra source namespaces must be different.")
        source_ids.append(extra_source_id)
        input_roots.append(extra_dir)
    roots, output = validate_roots(input_roots, output_dir)
    # Verification is required even in dry-run; the example is deliberately blocked.
    provenance = load_provenance(source_manifest_path, source_ids)
    classes = load_classes(taxonomy_path)
    mapping, skip = load_mapping(mapping_path, classes)
    samples, skipped = public_samples(roots[0], classes, mapping, skip, public_source_id)
    if extra_dir is not None:
        samples.extend(extra_samples(roots[1], classes, extra_source_id))
    limitations = [PUBLIC_LIMITATION,
                   "Source verification is a human assertion, not an automated license check. "
                   "Image-content rights must be checked separately from database/toolkit licenses. "
                   "No commercial-use approval is implied, no labels are inferred and no data is downloaded."]
    if extra_dir is not None:
        limitations.append("Extra object IDs are scoped by source and relative parent directory. "
                           "Use a globally consistent ID within each such directory for every view "
                           "of a physical object; do not move its views across contributor namespaces.")
    plan = build_plan(samples, classes, output, DEFAULT_VAL_FRACTION, DEFAULT_SEED,
                      allow_missing=allow_missing, provenance=provenance,
                      skipped=skipped, limitations=limitations)
    plan["inputs"] = {"public_dir": str(roots[0]),
                      "extra_dir": str(roots[1]) if extra_dir is not None else None,
                      "mapping_path": str(Path(mapping_path).resolve()),
                      "source_manifest_path": str(Path(source_manifest_path).resolve())}
    plan["class_mapping"] = mapping
    plan["explicit_skips"] = skip
    return write_plan(plan, dry_run=dry_run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-dir", type=Path, required=True, help="Existing local class-folder image tree.")
    parser.add_argument("--output-dir", type=Path, required=True, help="NEW directory, disjoint from all inputs.")
    parser.add_argument("--mapping", type=Path, required=True, help="Human-reviewed YAML mapping/skip configuration.")
    parser.add_argument("--source-manifest", type=Path, required=True, help="Verified JSON source provenance.")
    parser.add_argument("--extra-dir", type=Path, help="Optional human-labelled class_objectid_view frames.")
    parser.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    parser.add_argument("--public-source-id", default="public")
    parser.add_argument("--extra-source-id", default="train_extra")
    parser.add_argument("--allow-missing", action="store_true", help="Incomplete preparation only; present classes still need >=2 independent objects.")
    parser.add_argument("--dry-run", action="store_true", help="Validate, hash and print planned counts without writing.")
    args = parser.parse_args()
    try:
        prepare_data(args.public_dir, args.output_dir, args.mapping, args.source_manifest,
                     extra_dir=args.extra_dir, taxonomy_path=args.taxonomy,
                     public_source_id=args.public_source_id, extra_source_id=args.extra_source_id,
                     allow_missing=args.allow_missing, dry_run=args.dry_run)
    except (ValueError, OSError, yaml.YAMLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
