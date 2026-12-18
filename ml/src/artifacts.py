"""Artifact provenance and benchmark validation. No samples or results are fabricated."""
from __future__ import annotations
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, value: Any, *, exclusive: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x" if exclusive else "w", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")


def taxonomy_labels(taxonomy_path: str | Path = ROOT / "rules/taxonomy.yaml") -> list[str]:
    value = yaml.safe_load(Path(taxonomy_path).read_text(encoding="utf-8"))
    labels = [row["id"] for row in value["classes"]]
    if not labels or len(labels) != len(set(labels)) or any(not isinstance(x, str) or not x for x in labels):
        raise ValueError("Taxonomy must contain distinct, non-empty class IDs")
    return labels


def read_labels(artifacts_dir: str | Path, taxonomy_path: str | Path = ROOT / "rules/taxonomy.yaml") -> list[str]:
    labels = json.loads((Path(artifacts_dir) / "labels.json").read_text(encoding="utf-8"))
    if labels != taxonomy_labels(taxonomy_path):
        raise ValueError("labels.json must exactly match taxonomy order, not alphabetical ImageFolder order")
    return labels


def safe_photo_path(photos_dir: str | Path, photo_id: str) -> Path:
    name = PurePosixPath(photo_id)
    if not photo_id or "\\" in photo_id or name.is_absolute() or ".." in name.parts:
        raise ValueError(f"Unsafe photo_id: {photo_id!r}")
    root = Path(photos_dir).resolve()
    path = (root / str(name)).resolve()
    if not path.is_relative_to(root) or path.suffix.lower() not in IMAGE_EXTS:
        raise ValueError(f"Invalid photo path: {photo_id!r}")
    return path


def validate_benchmark(csv_path: str | Path, photos_dir: str | Path,
                       taxonomy_path: str | Path = ROOT / "rules/taxonomy.yaml",
                       verify_files: bool = True) -> list[dict[str, str]]:
    """Check human labels, object isolation and duplicates without running a model."""
    labels = set(taxonomy_labels(taxonomy_path))
    with Path(csv_path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"photo_id", "object_id", "split", "item", "checked_by"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Benchmark CSV requires: " + ", ".join(sorted(required)))
        rows = [{k: (v or "").strip() for k, v in row.items() if k is not None} for row in reader]
    if not rows:
        raise ValueError("Benchmark has no real labelled photos; collect and human-check data first")
    photos: set[str] = set()
    paths: set[Path] = set()
    objects: dict[str, tuple[str, str]] = {}
    hashes: dict[str, str] = {}
    for row in rows:
        photo_id = row["photo_id"]
        if photo_id in photos:
            raise ValueError(f"Duplicate photo_id: {photo_id}")
        photos.add(photo_id)
        if not row["object_id"] or row["split"] not in {"calib", "test"} or row["item"] not in labels:
            raise ValueError(f"Invalid object/split/item for {photo_id}")
        if not row["checked_by"] or (row.get("person") and row["checked_by"] == row["person"]):
            raise ValueError(f"Independent human check missing for {photo_id}")
        identity = (row["split"], row["item"])
        if objects.setdefault(row["object_id"], identity) != identity:
            raise ValueError(f"Object leakage or inconsistent class: {row['object_id']}")
        for attr in ("soiled", "has_cap_or_lid", "is_black_plastic", "has_metallic_layer"):
            if row.get(attr, "").lower() not in {"", "true", "false", "0", "1"}:
                raise ValueError(f"Invalid boolean {attr} for {photo_id}; use true/false or leave unknown empty")
        if row.get("glass_color", "") not in {"", "clear", "green", "brown", "unknown"}:
            raise ValueError(f"Invalid glass_color for {photo_id}")
        path = safe_photo_path(photos_dir, photo_id)
        if path in paths:
            raise ValueError(f"Two photo IDs resolve to the same file: {photo_id}")
        paths.add(path)
        if verify_files:
            if not path.is_file():
                raise ValueError(f"Missing photo: {path}")
            digest = sha256_file(path)
            if digest in hashes:
                raise ValueError(f"Byte-identical benchmark photos: {hashes[digest]} and {photo_id}")
            hashes[digest] = photo_id
            from PIL import Image
            with Image.open(path) as image:
                image.verify()
    return rows


def _rule_hashes(rules_dir: Path) -> dict[str, str]:
    files = [rules_dir / "taxonomy.yaml", *sorted((rules_dir / "municipalities").glob("*.yaml"))]
    if len(files) < 2:
        raise ValueError("Freeze requires taxonomy and municipality rules")
    return {str(path.relative_to(rules_dir)): sha256_file(path) for path in files}


def freeze_manifest(artifacts_dir: str | Path, rules_dir: str | Path = ROOT / "rules") -> dict:
    """Record a final model/calibration/rule snapshot; refuse to overwrite a freeze."""
    art, rules = Path(artifacts_dir), Path(rules_dir)
    if (art / "freeze.json").exists():
        raise ValueError("Model already frozen. Keep the original experiment and its test record")
    read_labels(art, rules / "taxonomy.yaml")
    files = {name: sha256_file(art / name) for name in ("model.onnx", "labels.json", "calibration.json")}
    calibration = json.loads((art / "calibration.json").read_text(encoding="utf-8"))
    temperature, tau = float(calibration["temperature"]), float(calibration["tau"])
    if not np.isfinite(temperature) or temperature <= 0 or not np.isfinite(tau) or not (0 <= tau <= 1 or tau == 1.01):
        raise ValueError("Invalid temperature or tau")
    if calibration.get("calibrated") is not True or calibration.get("model_sha256") != files["model.onnx"]:
        raise ValueError("Freeze requires real calibration provenance for this exact model")
    if not calibration.get("model_version"):
        raise ValueError("Calibration must identify the model version")
    verify_logits_provenance(art, "calib")
    manifest = {"schema_version": 1, "frozen_at": utc_now(), "model_version": calibration["model_version"],
                "files": files, "rules": _rule_hashes(rules),
                "preprocess_sha256": sha256_file(ROOT / "backend/app/preprocess.py")}
    write_json(art / "freeze.json", manifest, exclusive=True)
    return manifest


def verify_freeze(artifacts_dir: str | Path, rules_dir: str | Path = ROOT / "rules") -> dict:
    art, rules = Path(artifacts_dir), Path(rules_dir)
    manifest = json.loads((art / "freeze.json").read_text(encoding="utf-8"))
    expected = {name: sha256_file(art / name) for name in ("model.onnx", "labels.json", "calibration.json")}
    if manifest.get("files") != expected or manifest.get("rules") != _rule_hashes(rules):
        raise ValueError("Model/calibration/rules changed after freeze; this is not the frozen experiment")
    if manifest.get("preprocess_sha256") != sha256_file(ROOT / "backend/app/preprocess.py"):
        raise ValueError("Preprocessing changed after freeze")
    read_labels(art, rules / "taxonomy.yaml")
    return manifest


def verify_logits_provenance(artifacts_dir: str | Path, split: str) -> dict:
    art = Path(artifacts_dir)
    if split not in {"calib", "test"}:
        raise ValueError("split must be calib or test")
    ev = art / "eval"
    record = json.loads((ev / f"{split}_provenance.json").read_text(encoding="utf-8"))
    if record.get("split") != split or record.get("model_sha256") != sha256_file(art / "model.onnx") or record.get("labels_sha256") != sha256_file(art / "labels.json"):
        raise ValueError("Logits do not belong to the current model/label order")
    required = {f"{split}_{suffix}" for suffix in ("logits.npy", "y.npy", "groups.npy", "meta.csv")}
    if set(record.get("arrays", {})) != required:
        raise ValueError("Incomplete logits provenance")
    for name, digest in record["arrays"].items():
        if sha256_file(ev / name) != digest:
            raise ValueError(f"Saved evaluation data changed: {name}")
    if split == "test":
        freeze_hash = sha256_file(art / "freeze.json")
        ledger = json.loads((ev / "test_run.json").read_text(encoding="utf-8"))
        if record.get("freeze_sha256") != freeze_hash or ledger.get("freeze_sha256") != freeze_hash or ledger.get("status") != "complete":
            raise ValueError("Test inference is not a completed run of this frozen model")
    return record
