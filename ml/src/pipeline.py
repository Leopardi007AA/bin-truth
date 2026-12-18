"""Role B operational commands; missing scientific evidence remains explicitly missing."""
from __future__ import annotations
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import sys
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from ml.src.artifacts import (freeze_manifest, read_labels, sha256_file,
                              validate_benchmark, verify_freeze, write_json)


def install_model(run_dir: Path, artifacts_dir: Path, taxonomy: Path) -> dict:
    """Install only actual exported weights and ordered labels, never fake calibration."""
    labels = read_labels(run_dir, taxonomy)
    model_path = run_dir / "model.onnx"
    if not model_path.is_file():
        raise ValueError("Train and export a real model before installation")
    import onnx
    model = onnx.load(str(model_path))
    onnx.checker.check_model(model)
    import onnxruntime as ort
    session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
    if len(session.get_inputs()) != 1 or session.get_inputs()[0].type != "tensor(float)":
        raise ValueError("Model needs one float32 image input")
    input_shape = session.get_inputs()[0].shape
    output_shape = session.get_outputs()[0].shape
    if len(input_shape) != 4 or input_shape[1:] != [3, 224, 224] or len(output_shape) != 2 or output_shape[-1] != len(labels):
        raise ValueError(f"Unexpected ONNX contract: {input_shape} -> {output_shape}")
    if (artifacts_dir / "freeze.json").exists() or (artifacts_dir / "eval/test_run.json").exists():
        raise ValueError("Do not replace an experiment once frozen/tested; use a new experiment directory")
    names = ["model.onnx", "labels.json"] + [n for n in ("run.json", "history.csv") if (run_dir / n).is_file()]
    if any((artifacts_dir / name).exists() for name in names) or (artifacts_dir / "calibration.json").exists():
        raise ValueError("Artifact directory already holds model/calibration files; preserve them")
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        shutil.copy2(run_dir / name, artifacts_dir / name)
    return {"status": "model_installed_not_calibrated", "model_sha256": sha256_file(artifacts_dir / "model.onnx"),
            "files": names, "next": "Run make_logits calib, then calibrate. API remains unavailable until calibrated."}


def status(artifacts_dir: Path, benchmark_csv: Path) -> dict:
    names = ["model.onnx", "labels.json", "calibration.json", "freeze.json", "eval/test_run.json", "eval/results.json"]
    return {"artifacts": {name: (artifacts_dir / name).is_file() for name in names},
            "benchmark_labels_available": benchmark_csv.is_file(),
            "model_metrics": "Read real eval/results.json if present; otherwise not measured",
            "note": "Software unit tests do not measure classifier or environmental performance"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["status", "validate-benchmark", "install-model", "freeze", "verify-freeze"])
    parser.add_argument("--artifacts-dir", type=Path, default=ROOT / "ml/artifacts")
    parser.add_argument("--rules-dir", type=Path, default=ROOT / "rules")
    parser.add_argument("--labels-csv", type=Path, default=ROOT / "benchmark/labels.csv")
    parser.add_argument("--photos-dir", type=Path, default=ROOT / "benchmark/photos")
    parser.add_argument("--run-dir", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "status":
            result = status(args.artifacts_dir, args.labels_csv)
        elif args.command == "install-model":
            if args.run_dir is None:
                parser.error("install-model requires --run-dir")
            result = install_model(args.run_dir, args.artifacts_dir, args.rules_dir / "taxonomy.yaml")
        elif args.command == "validate-benchmark":
            rows = validate_benchmark(args.labels_csv, args.photos_dir, args.rules_dir / "taxonomy.yaml")
            result = {"status": "validated", "n_photos": len(rows), "n_objects": len({r['object_id'] for r in rows}),
                      "photos_per_split": dict(Counter(r["split"] for r in rows)),
                      "planned_not_guaranteed": {"calib_photos": 108, "test_photos": 252},
                      "note": "Validation checks inputs only; it never opens model predictions on test"}
        elif args.command == "freeze":
            result = freeze_manifest(args.artifacts_dir, args.rules_dir)
        else:
            result = verify_freeze(args.artifacts_dir, args.rules_dir)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
