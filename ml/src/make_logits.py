"""Run the deployed ONNX model on human-labelled calibration or frozen test photos."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from backend.app.preprocess import preprocess
from ml.src.artifacts import (read_labels, safe_photo_path, sha256_file, utc_now,
                              validate_benchmark, verify_freeze, write_json)


def generate_logits(split: str, artifacts_dir: Path, csv_path: Path, photos_dir: Path,
                    rules_dir: Path, *, open_test: bool = False, check_only: bool = False,
                    training_manifest: Path | None = None) -> dict:
    if split not in {"calib", "test"}:
        raise ValueError("split must be calib or test")
    labels = read_labels(artifacts_dir, rules_dir / "taxonomy.yaml")
    rows = validate_benchmark(csv_path, photos_dir, rules_dir / "taxonomy.yaml")
    selected = [row for row in rows if row["split"] == split]
    if not selected:
        raise ValueError(f"No human-labelled photos for {split}")
    if training_manifest is not None:
        if training_manifest.suffix.lower() == ".json":
            document = json.loads(training_manifest.read_text(encoding="utf-8"))
            training_rows = document if isinstance(document, list) else document.get("records", document.get("samples", []))
        else:
            with training_manifest.open(encoding="utf-8", newline="") as stream:
                training_rows = list(csv.DictReader(stream))
        if not training_rows:
            raise ValueError("Training manifest must contain real image records")
        benchmark_ids = {row["object_id"] for row in rows}
        training_ids = {row["object_id"] for row in training_rows}
        for row in training_rows:
            local_id = row.get("source_object_id", "")
            if local_id:
                training_ids.update({local_id, str(local_id).rsplit("/", 1)[-1]})
            if ":object:" in row["object_id"]:
                training_ids.add(row["object_id"].split(":object:", 1)[1])
        if benchmark_ids & training_ids:
            raise ValueError("Physical object IDs overlap training and benchmark")
        train_hashes = {row.get(key, "") for row in training_rows for key in ("sha256", "source_sha256")}
        if any(sha256_file(safe_photo_path(photos_dir, row["photo_id"])) in train_hashes for row in rows):
            raise ValueError("Byte-identical image appears in training and benchmark")
    model_hash = sha256_file(artifacts_dir / "model.onnx")
    labels_hash = sha256_file(artifacts_dir / "labels.json")
    freeze_hash = None
    if split == "test":
        verify_freeze(artifacts_dir, rules_dir)
        freeze_hash = sha256_file(artifacts_dir / "freeze.json")
        if not check_only and not open_test:
            raise ValueError("Final test requires --open-test after human agreement on the freeze")
    elif (artifacts_dir / "freeze.json").exists():
        raise ValueError("Calibration is frozen; do not regenerate it in this experiment")
    summary = {"split": split, "n_photos": len(selected),
               "n_objects": len({r["object_id"] for r in selected}), "model_sha256": model_hash}
    if check_only:
        return {**summary, "status": "validated_only", "inference_performed": False}
    import onnxruntime as ort
    session = ort.InferenceSession(str(artifacts_dir / "model.onnx"), providers=["CPUExecutionProvider"])
    input_name = session.get_inputs()[0].name
    ev = artifacts_dir / "eval"
    ev.mkdir(parents=True, exist_ok=True)
    output_names = [f"{split}_{suffix}" for suffix in ("logits.npy", "y.npy", "groups.npy", "meta.csv", "provenance.json")]
    if any((ev / name).exists() for name in output_names):
        raise ValueError("Saved logits already exist. Preserve this run rather than overwriting measurements")
    ledger = ev / "test_run.json"
    if split == "test":
        write_json(ledger, {"status": "started", "started_at": utc_now(), "freeze_sha256": freeze_hash,
                           "benchmark_sha256": sha256_file(csv_path)}, exclusive=True)
    try:
        logits = []
        for index, row in enumerate(selected):
            with Image.open(safe_photo_path(photos_dir, row["photo_id"])) as image:
                out = np.asarray(session.run(None, {input_name: preprocess(image)})[0])
            if out.shape != (1, len(labels)) or not np.isfinite(out).all():
                raise ValueError(f"Invalid ONNX logits for {row['photo_id']}: shape={out.shape}")
            logits.append(out[0])
            if (index + 1) % 25 == 0:
                print(f"{split}: {index + 1}/{len(selected)} real photos processed", flush=True)
        label_to_index = {name: index for index, name in enumerate(labels)}
        np.save(ev / f"{split}_logits.npy", np.asarray(logits, dtype=np.float32))
        np.save(ev / f"{split}_y.npy", np.array([label_to_index[r["item"]] for r in selected], dtype=np.int64))
        np.save(ev / f"{split}_groups.npy", np.array([r["object_id"] for r in selected], dtype=str))
        with (ev / f"{split}_meta.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(selected[0]))
            writer.writeheader()
            writer.writerows(selected)
        arrays = {name: sha256_file(ev / name) for name in output_names[:-1]}
        record = {"schema_version": 1, **summary, "created_at": utc_now(), "labels_sha256": labels_hash,
                  "benchmark_sha256": sha256_file(csv_path), "freeze_sha256": freeze_hash,
                  "arrays": arrays, "training_manifest_sha256": sha256_file(training_manifest) if training_manifest else None}
        write_json(ev / f"{split}_provenance.json", record, exclusive=True)
        if split == "test":
            write_json(ledger, {"status": "complete", "finished_at": utc_now(), "freeze_sha256": freeze_hash,
                                "benchmark_sha256": sha256_file(csv_path)})
        return {**summary, "status": "complete"}
    except Exception:
        if split == "test":
            write_json(ledger, {"status": "failed", "failed_at": utc_now(), "freeze_sha256": freeze_hash,
                               "note": "Keep this audit record. Document recovery; never tune on the test."})
        raise


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["calib", "test"])
    parser.add_argument("--artifacts-dir", type=Path, default=ROOT / "ml/artifacts")
    parser.add_argument("--labels-csv", type=Path, default=ROOT / "benchmark/labels.csv")
    parser.add_argument("--photos-dir", type=Path, default=ROOT / "benchmark/photos")
    parser.add_argument("--rules-dir", type=Path, default=ROOT / "rules")
    parser.add_argument("--training-manifest", type=Path, help="Original image manifest: audit train/benchmark isolation")
    parser.add_argument("--open-test", action="store_true", help="Explicitly authorize one final test inference after freeze")
    parser.add_argument("--check-only", action="store_true", help="Validate inputs; do not run inference or open the test")
    args = parser.parse_args(argv)
    try:
        result = generate_logits(args.split, args.artifacts_dir, args.labels_csv, args.photos_dir, args.rules_dir,
                                 open_test=args.open_test, check_only=args.check_only, training_manifest=args.training_manifest)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
