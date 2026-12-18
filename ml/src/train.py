"""Train only on real, provenance-checked train/val images; never create demo weights.

Run from the repository root (or invoke this file directly):
  python -m ml.src.train --data-dir data/prepared --manifest data/prepared/manifest.csv --check-data
  python -m ml.src.train --data-dir data/prepared --manifest data/prepared/manifest.csv --v0

The folder loader does not depend on a manifest. Final training does: every image
must have path,class,object_id,source,split,sha256 provenance. --check-data without
a manifest is a layout-only diagnostic, not authorization to train. Imports of
PyTorch, timm, torchvision and ONNX are deliberately lazy. No data is bundled.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import nullcontext
import csv
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import random
import shutil
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
MANIFEST_FIELDS = {"path", "class", "object_id", "source", "split", "sha256"}
ARCHITECTURES = ("efficientnet_b0", "mobilenetv3_large_100")


@dataclass(frozen=True)
class Sample:
    path: Path
    label: str
    target: int
    split: str
    sha256: str = ""
    object_id: str = ""
    source: str = ""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_labels(taxonomy: Path) -> list[str]:
    import yaml
    document = yaml.safe_load(taxonomy.read_text(encoding="utf-8"))
    labels = [row["id"] for row in document["classes"]]
    if len(labels) != 12 or len(set(labels)) != 12 or not all(isinstance(x, str) and x for x in labels):
        raise ValueError("The backend taxonomy must contain exactly 12 unique ordered class IDs")
    return labels


def scan_layout(data_dir: Path, labels: list[str], require_all_classes: bool = True) -> dict[str, list[Sample]]:
    """Map class folders explicitly, never ImageFolder's alphabetical indices."""
    data_dir = data_dir.resolve()
    result = {}
    seen_paths = set()
    if (data_dir / ".incomplete").exists():
        raise ValueError("Prepared dataset has an .incomplete marker; inspect failed preparation first")
    for split in ("train", "val"):
        folder = data_dir / split
        if not folder.is_dir():
            raise ValueError(f"Missing {split} directory: {folder}; collect and prepare real data first")
        unknown = sorted(p.name for p in folder.iterdir() if p.is_dir() and p.name not in labels)
        if unknown:
            raise ValueError(f"Unknown class directories in {split}: {unknown}")
        samples = []
        for target, label in enumerate(labels):
            paths = sorted(p for p in (folder / label).rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS)
            if require_all_classes and not paths:
                raise ValueError(f"Missing {split} class {label}; final training requires all 12 classes in both splits")
            for path in paths:
                resolved = path.resolve()
                if not resolved.is_relative_to(data_dir):
                    raise ValueError(f"Image symlink escapes data directory: {path}")
                if resolved in seen_paths:
                    raise ValueError(f"Duplicate image path / symlink alias disallowed: {path}")
                seen_paths.add(resolved)
                samples.append(Sample(resolved, label, target, split))
        if not samples:
            raise ValueError(f"No real images in {folder}; no training artifacts will be created")
        loose = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS]
        if loose:
            raise ValueError(f"Images must be inside taxonomy class folders: {loose[0]}")
        result[split] = samples
    return result


def _read_manifest(path: Path) -> list[dict]:
    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, (list, dict)):
            raise ValueError(f"Manifest {path} must contain a list or records/samples object")
        rows = payload if isinstance(payload, list) else payload.get("samples", payload.get("records", []))
    elif path.suffix.lower() in (".jsonl", ".ndjson"):
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    else:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            if not MANIFEST_FIELDS.issubset(reader.fieldnames or []):
                raise ValueError(f"Manifest {path} needs columns {sorted(MANIFEST_FIELDS)}")
            rows = list(reader)
    if not rows:
        raise ValueError(f"Empty manifest: {path}")
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not MANIFEST_FIELDS.issubset(row):
            raise ValueError(f"Manifest {path} row {index} needs {sorted(MANIFEST_FIELDS)}")
        if any(not isinstance(row[key], str) or not row[key].strip() for key in MANIFEST_FIELDS):
            raise ValueError(f"Manifest {path} row {index} has empty or non-string provenance")
    return rows


def _manifest_image_path(raw: str, data_dir: Path, manifest: Path) -> Path:
    path = Path(raw)
    candidates = [path] if path.is_absolute() else [data_dir / path, manifest.parent / path, ROOT / path]
    existing = {p.resolve() for p in candidates if p.is_file()}
    if len(existing) != 1:
        raise ValueError(f"Manifest path is missing or ambiguous: {raw!r} in {manifest}")
    return existing.pop()


def validate_dataset(data_dir: Path, taxonomy: Path, manifests: list[Path] | None = None,
                     require_manifest: bool = False, require_all_classes: bool = True):
    """Validate bytes, decodeability, complete provenance and physical-object separation.

    Extra manifest splits (test/benchmark/calibration) are not loaded for training,
    but their hashes and object IDs are checked for leakage as well. Object IDs
    are globally scoped, not silently namespaced by class or source.
    """
    from PIL import Image
    labels = load_labels(taxonomy)
    samples = scan_layout(data_dir, labels, require_all_classes)
    manifests = [Path(p).resolve() for p in (manifests or [])]
    if require_manifest and not manifests:
        raise ValueError("Final training requires --manifest with real-image source/object/SHA256 provenance")
    seen_hashes: dict[str, Path] = {}
    decoded: dict[Path, str] = {}

    def inspect(path: Path) -> str:
        if path in decoded:
            return decoded[path]
        digest = sha256_file(path)
        if digest in seen_hashes:
            raise ValueError(f"SHA256 duplicate images disallowed: {seen_hashes[digest]} and {path}")
        with Image.open(path) as image:
            image.load()
            if image.width < 1 or image.height < 1:
                raise ValueError(f"Invalid image dimensions: {path}")
        decoded[path] = digest
        seen_hashes[digest] = path
        return digest

    for split in samples:
        samples[split] = [replace(s, sha256=inspect(s.path)) for s in samples[split]]
    provenance: dict[Path, dict] = {}
    object_splits: dict[str, set[str]] = {}
    allowed_splits = {"train", "val", "test", "benchmark", "calibration"}
    manifest_metadata = []
    for manifest in manifests:
        if manifest.suffix.lower() == ".json":
            document = json.loads(manifest.read_text(encoding="utf-8"))
            if isinstance(document, dict):
                if document.get("class_order", labels) != labels:
                    raise ValueError(f"Prepared manifest class_order disagrees with backend taxonomy: {manifest}")
                if document.get("complete_for_training") is False and require_all_classes:
                    raise ValueError(f"Manifest marks dataset as incomplete for training: {manifest}")
                manifest_metadata.append({"path": str(manifest), **{key: document[key] for key in
                    ("sources", "limitations", "policy", "inputs", "class_mapping", "explicit_skips", "totals")
                    if key in document}})
        for row in _read_manifest(manifest):
            row = {key: value.strip() if isinstance(value, str) else value for key, value in row.items()}
            path = _manifest_image_path(row["path"], data_dir.resolve(), manifest)
            if path in provenance:
                raise ValueError(f"Duplicate manifest entry for {path}")
            if row["class"] not in labels or row["split"] not in allowed_splits:
                raise ValueError(f"Unknown class or split in manifest for {path}")
            digest = inspect(path)
            if row["sha256"].lower() != digest:
                raise ValueError(f"Manifest SHA256 mismatch: {path}")
            provenance[path] = row
            object_splits.setdefault(row["object_id"], set()).add(row["split"])
    overlap = sorted(oid for oid, splits in object_splits.items() if len(splits) > 1)
    if overlap:
        raise ValueError(f"Physical object overlap between dataset splits: {overlap[:10]}")
    indexed = {s.path for group in samples.values() for s in group}
    if manifests:
        missing = indexed - provenance.keys()
        extra = {p for p, row in provenance.items() if row["split"] in ("train", "val")} - indexed
        if missing or extra:
            raise ValueError(f"Manifest must exactly cover train/val layout: {len(missing)} missing, {len(extra)} extra")
        for split in samples:
            linked = []
            for sample in samples[split]:
                row = provenance[sample.path]
                if row["split"] != split or row["class"] != sample.label:
                    raise ValueError(f"Manifest class/split disagrees with folder: {sample.path}")
                linked.append(replace(sample, object_id=row["object_id"], source=row["source"]))
            samples[split] = linked
    serial = [{**asdict(s), "path": str(s.path)} for group in samples.values() for s in group]
    report = {
        "status": "provenance_validated" if manifests and require_all_classes else "diagnostic_only",
        "final_training_ready": bool(manifests and require_all_classes),
        "data_dir": str(data_dir.resolve()), "labels": labels,
        "counts": {split: {label: sum(s.label == label for s in group) for label in labels} for split, group in samples.items()},
        "objects": {split: len({s.object_id for s in group if s.object_id}) for split, group in samples.items()},
        "sources": dict(Counter(s.source for group in samples.values() for s in group if s.source)),
        "manifests": [{"path": str(p), "sha256": sha256_file(p)} for p in manifests],
        "manifest_metadata": manifest_metadata,
        "object_id_scope": "Globally consistent manifest object_id; byte/object-ID checks cannot prove independence of assumed public objects",
        "sha256_duplicates": 0, "object_overlap": 0 if manifests else None,
        "fingerprint": hashlib.sha256(json.dumps(serial, sort_keys=True).encode()).hexdigest(),
        "notes": [] if manifests else ["Layout and byte duplicates checked only; physical objects and sources unverified. Final training is prohibited."],
    }
    return labels, samples, report


class TaxonomyDataset:
    """A map-style torch-compatible loader independent of manifest file format."""
    def __init__(self, samples: list[Sample], augmentation=None):
        self.samples = samples
        self.targets = [sample.target for sample in samples]
        self.augmentation = augmentation

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        import torch
        from PIL import Image, ImageOps
        from backend.app.preprocess import preprocess
        with Image.open(self.samples[index].path) as image:
            image = ImageOps.exif_transpose(image).convert("RGB")
            if self.augmentation is not None:
                image = self.augmentation(image)
            # Validation uses the very same function as API inference, not timm defaults.
            array = preprocess(image)[0]
        return torch.from_numpy(array), self.samples[index].target


def make_augmentation():
    from torchvision import transforms
    from backend.app.preprocess import SIZE
    return transforms.Compose([
        transforms.RandomResizedCrop(SIZE, scale=(0.70, 1.0), ratio=(0.75, 4 / 3),
                                     interpolation=transforms.InterpolationMode.BILINEAR),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.15, hue=0.02),
    ])


def seed_everything(seed: int):
    import numpy as np
    import torch
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.use_deterministic_algorithms(True, warn_only=True)


def seed_worker(worker_id):
    import numpy as np
    import torch
    seed = torch.initial_seed() % (2 ** 32)
    random.seed(seed)
    np.random.seed(seed)


def set_training_phase(model, epoch: int, freeze_epochs: int = 2):
    """Frozen backbone stays in eval mode: its BatchNorm statistics cannot change."""
    head = model.get_classifier()
    if not hasattr(head, "parameters"):
        raise ValueError("The selected timm model must expose a classifier module")
    head_parameters = {id(parameter) for parameter in head.parameters()}
    frozen = epoch < freeze_epochs
    for parameter in model.parameters():
        parameter.requires_grad_(not frozen or id(parameter) in head_parameters)
    if frozen:
        model.eval()
        head.train()
    else:
        model.train()
    return frozen


def classification_metrics(targets, predictions, num_classes: int = 12):
    """All taxonomy classes contribute to macro F1, including zero-support classes."""
    import numpy as np
    targets = np.asarray(targets, dtype=np.int64)
    predictions = np.asarray(predictions, dtype=np.int64)
    if targets.ndim != 1 or predictions.shape != targets.shape or not len(targets):
        raise ValueError("Nonempty, equally sized 1-D targets and predictions required")
    if np.any(targets < 0) or np.any(targets >= num_classes) or np.any(predictions < 0) or np.any(predictions >= num_classes):
        raise ValueError("Class index outside taxonomy")
    confusion = np.zeros((num_classes, num_classes), dtype=np.int64)
    np.add.at(confusion, (targets, predictions), 1)
    tp = np.diag(confusion).astype(float)
    precision = np.divide(tp, confusion.sum(axis=0), out=np.zeros(num_classes), where=confusion.sum(axis=0) != 0)
    recall = np.divide(tp, confusion.sum(axis=1), out=np.zeros(num_classes), where=confusion.sum(axis=1) != 0)
    f1 = np.divide(2 * precision * recall, precision + recall, out=np.zeros(num_classes), where=(precision + recall) != 0)
    return {"accuracy": float(tp.sum() / len(targets)), "macro_f1": float(f1.mean()),
            "macro_precision": float(precision.mean()), "macro_recall": float(recall.mean()),
            "support": confusion.sum(axis=1).tolist(), "per_class_f1": f1.tolist()}, confusion


def train_one_epoch(model, loader, optimizer, criterion, device, scaler=None, amp: bool = False):
    import torch
    total_loss, total = 0.0, 0
    for images, targets in loader:
        images, targets = images.to(device), targets.to(device)
        optimizer.zero_grad(set_to_none=True)
        context = torch.autocast(device_type="cuda", dtype=torch.float16) if amp and device.type == "cuda" else nullcontext()
        with context:
            loss = criterion(model(images), targets)
        if not torch.isfinite(loss):
            raise RuntimeError("Nonfinite training loss; run stopped without inventing metrics")
        if scaler is not None and scaler.is_enabled():
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
        else:
            loss.backward()
            optimizer.step()
        total_loss += float(loss.detach()) * len(targets)
        total += len(targets)
    return total_loss / total


def evaluate(model, loader, criterion, device):
    import numpy as np
    import torch
    model.eval()
    logits, targets, losses = [], [], 0.0
    with torch.inference_mode():
        for images, target in loader:
            output = model(images.to(device))
            loss = criterion(output, target.to(device))
            if not torch.isfinite(output).all() or not torch.isfinite(loss):
                raise RuntimeError("Nonfinite validation logits or loss")
            logits.append(output.cpu().numpy())
            targets.append(target.numpy())
            losses += float(loss) * len(target)
    logits, targets = np.concatenate(logits), np.concatenate(targets)
    metrics, confusion = classification_metrics(targets, logits.argmax(axis=1), logits.shape[1])
    metrics["loss"] = losses / len(targets)
    return metrics, confusion, logits, targets


def new_run_directory(output_dir: Path, run_name: str | None = None) -> Path:
    name = run_name or (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8])
    if name in (".", "..") or Path(name).name != name or "/" in name or "\\" in name:
        raise ValueError("--run-name must be one safe directory name")
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / name
    destination.mkdir(exist_ok=False)  # never overwrite a prior run
    return destination


def write_json(path: Path, payload):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def write_history(path: Path, history: list[dict]):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(history[0]))
        writer.writeheader()
        writer.writerows(history)


def _save_checkpoint(path: Path, payload):
    import torch
    temporary = path.with_name(path.name + ".tmp")
    torch.save(payload, temporary)
    temporary.replace(path)


def rng_state(generators: dict):
    import numpy as np
    import torch
    return {"python": random.getstate(), "numpy": np.random.get_state(), "torch": torch.get_rng_state(),
            "cuda": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [],
            "generators": {key: generator.get_state() for key, generator in generators.items()}}


def restore_rng(state: dict, generators: dict):
    import numpy as np
    import torch
    random.setstate(state["python"])
    np.random.set_state(state["numpy"])
    torch.set_rng_state(state["torch"])
    if torch.cuda.is_available() and state["cuda"]:
        torch.cuda.set_rng_state_all(state["cuda"])
    for key, generator in generators.items():
        generator.set_state(state["generators"][key])


def export_best_onnx(model, validation_sample: Sample, output_dir: Path, warmup: int = 10, repeats: int = 100,
                     threads: int = 1):
    """Export trained CPU weights and check parity/latency on a real validation image."""
    import inspect
    import numpy as np
    import onnx
    import onnxruntime as ort
    import torch
    from PIL import Image
    from backend.app.preprocess import preprocess
    model = model.cpu().float().eval()
    with Image.open(validation_sample.path) as image:
        array = preprocess(image)
    tensor = torch.from_numpy(array)
    with torch.inference_mode():
        reference = model(tensor).numpy()
    candidate = output_dir / "model.candidate.onnx"
    options = {"opset_version": 17, "input_names": ["images"], "output_names": ["logits"],
               "dynamic_axes": {"images": {0: "batch"}, "logits": {0: "batch"}}, "do_constant_folding": True}
    if "dynamo" in inspect.signature(torch.onnx.export).parameters:
        options["dynamo"] = False
    torch.onnx.export(model, tensor, str(candidate), **options)
    onnx.checker.check_model(onnx.load(str(candidate)))
    session_options = ort.SessionOptions()
    session_options.intra_op_num_threads = threads
    session_options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(candidate), sess_options=session_options, providers=["CPUExecutionProvider"])
    result = session.run(["logits"], {"images": array})[0]
    max_error = float(np.max(np.abs(reference - result)))
    if not np.isfinite(result).all() or result.shape != reference.shape or max_error >= 1e-3:
        raise RuntimeError(f"Real validation image ONNX parity failed: max absolute error={max_error}; must be <1e-3")
    # Exercise dynamic batch with repeated actual image pixels, not random input.
    batch = np.repeat(array, 2, axis=0)
    with torch.inference_mode():
        batch_reference = model(torch.from_numpy(batch)).numpy()
    batch_result = session.run(["logits"], {"images": batch})[0]
    batch_error = float(np.max(np.abs(batch_reference - batch_result)))
    if batch_result.shape != (2, len(reference[0])) or not np.isfinite(batch_result).all() or batch_error >= 1e-3:
        raise RuntimeError("Dynamic-batch ONNX parity failed")
    for _ in range(warmup):
        session.run(["logits"], {"images": array})
    elapsed = []
    for _ in range(repeats):
        start = time.perf_counter()
        session.run(["logits"], {"images": array})
        elapsed.append((time.perf_counter() - start) * 1000)
    candidate.replace(output_dir / "model.onnx")
    metadata = {"opset": 17, "input_name": "images", "output_name": "logits", "dynamic_batch": True,
                "parity_max_abs_error": max_error, "dynamic_batch_max_abs_error": batch_error,
                "parity_tolerance_strict": 1e-3, "validation_image": str(validation_sample.path),
                "validation_image_sha256": validation_sample.sha256, "weights": "trained best validation-macro-F1 checkpoint",
                "measurement_environment": {"platform": platform.platform(), "machine": platform.machine(),
                                            "processor": platform.processor(), "onnxruntime": ort.__version__},
                "latency": {"provider": "CPUExecutionProvider", "batch_size": 1, "warmup_count": warmup,
                            "repeat_count": repeats, "intra_op_threads": threads, "inter_op_threads": 1,
                            "includes_preprocessing": False, "units": "ms", "mean": float(np.mean(elapsed)),
                            "p50": float(np.percentile(elapsed, 50)), "p95": float(np.percentile(elapsed, 95))},
                "sha256": sha256_file(output_dir / "model.onnx")}
    write_json(output_dir / "export.json", metadata)
    return metadata


def _software_versions():
    packages = ("torch", "torchvision", "timm", "numpy", "Pillow", "PyYAML", "onnx", "onnxruntime")
    versions = {"python": sys.version}
    for package in packages:
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = "not installed"
    return versions


def _git_revision():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def train(args):
    # Data checks precede heavyweight imports, downloads, and output creation.
    labels, samples, data_report = validate_dataset(args.data_dir, args.taxonomy, args.manifest, require_manifest=True)
    import numpy as np
    import torch
    import timm
    from backend.app import preprocess as shared
    if args.device == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA requested but unavailable; use --device cpu or --device auto")
    device = torch.device("cuda" if args.device == "auto" and torch.cuda.is_available() else "cpu" if args.device == "auto" else args.device)
    if args.amp and device.type != "cuda":
        raise ValueError("--amp is CUDA-only; omit it for CPU training")
    seed_everything(args.seed)
    generators = {name: torch.Generator().manual_seed(args.seed + offset) for offset, name in enumerate(("sampler", "train_loader", "val_loader"))}
    train_data = TaxonomyDataset(samples["train"], make_augmentation())
    val_data = TaxonomyDataset(samples["val"])
    counts = Counter(train_data.targets)
    weights = torch.tensor([1.0 / counts[target] for target in train_data.targets], dtype=torch.double)
    sampler = torch.utils.data.WeightedRandomSampler(weights, num_samples=len(weights), replacement=True, generator=generators["sampler"])
    loader_options = {"batch_size": args.batch_size, "num_workers": args.workers, "pin_memory": device.type == "cuda", "worker_init_fn": seed_worker}
    train_loader = torch.utils.data.DataLoader(train_data, sampler=sampler, generator=generators["train_loader"], **loader_options)
    val_loader = torch.utils.data.DataLoader(val_data, shuffle=False, generator=generators["val_loader"], **loader_options)
    model = timm.create_model(args.arch, pretrained=not args.no_pretrained and not args.resume, num_classes=len(labels)).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
    criterion = torch.nn.CrossEntropyLoss(label_smoothing=0.0)
    scaler = torch.amp.GradScaler("cuda", enabled=args.amp)
    contract = {"architecture": args.arch, "epochs": args.epochs, "seed": args.seed, "lr": args.lr,
                "weight_decay": args.weight_decay, "batch_size": args.batch_size, "workers": args.workers,
                "amp": args.amp, "device": str(device), "freeze_epochs": 2, "labels": labels,
                "data_fingerprint": data_report["fingerprint"], "manifests": data_report["manifests"],
                "preprocess_sha256": sha256_file(Path(shared.__file__))}
    start_epoch, best_f1, best_epoch, history = 0, -math.inf, None, []
    checkpoint = None
    if args.resume:
        # Only load trusted local checkpoints: torch.load includes Python state.
        checkpoint = torch.load(args.resume, map_location="cpu", weights_only=False)
        if checkpoint.get("contract") != contract:
            raise ValueError("Resume contract mismatch: keep dataset/provenance, architecture, total epochs, seed, device and optimization settings unchanged")
        start_epoch = checkpoint["epoch"] + 1
        if start_epoch >= args.epochs:
            raise ValueError("Checkpoint already completed this epoch budget; start a fresh run instead")
        model.load_state_dict(checkpoint["model_state"])
        optimizer.load_state_dict(checkpoint["optimizer_state"])
        scheduler.load_state_dict(checkpoint["scheduler_state"])
        scaler.load_state_dict(checkpoint["scaler_state"])
        best_f1, best_epoch, history = checkpoint["best_f1"], checkpoint["best_epoch"], checkpoint["history"]
        previous_best = args.resume.parent / "best.pt"
        if not previous_best.is_file():
            raise ValueError("Resume requires the sibling best.pt to preserve the best previously trained weights")
        best_payload = torch.load(previous_best, map_location="cpu", weights_only=False)
        if best_payload.get("contract") != contract or best_payload["epoch"] != best_epoch:
            raise ValueError("Sibling best.pt does not match the resumed run")
    destination = new_run_directory(args.output_dir, args.run_name)
    run = {"schema_version": 1, "run_id": destination.name, "status": "training",
           "started_at": datetime.now(timezone.utc).isoformat(), "config": contract,
           "pretrained_initialization": not args.no_pretrained if not checkpoint else checkpoint["pretrained_initialization"],
           "pretrained_checkpoint": {key: value for key, value in model.pretrained_cfg.items() if key in
                                     ("architecture", "tag", "url", "hf_hub_id", "file", "num_classes")},
           "data": data_report, "software": _software_versions(), "git_revision": _git_revision(),
           "training_source_sha256": sha256_file(Path(__file__)),
           "preprocessing": {"source": "backend.app.preprocess.preprocess", "size": shared.SIZE,
                             "mean": shared.MEAN.tolist(), "std": shared.STD.tolist(),
                             "resize": "bilinear square resize", "exif_transpose": True},
           "augmentation": {"random_resized_crop_scale": [0.7, 1.0], "horizontal_flip_p": 0.5,
                            "color_jitter": [0.15, 0.15, 0.15, 0.02], "normalization": "shared backend preprocess"},
           "sampling": "inverse-frequency WeightedRandomSampler, replacement=True",
           "loss": "CrossEntropyLoss(label_smoothing=0.0)",
           "selection": "validation macro F1 across all 12 classes; first epoch saved even if F1=0",
           "metrics_scope": "validation only; no benchmark/test images used for selection or performance reporting",
           "resume_from": str(args.resume.resolve()) if args.resume else None,
           "resume_semantics": "full optimizer/scheduler/scaler/RNG/generator restoration at epoch boundaries; determinism is best-effort across hardware/software",
           "deployment_ready": False, "calibration_status": "not fitted; calibration.json intentionally not fabricated"}
    write_json(destination / "run.json", run)
    write_json(destination / "labels.json", labels)
    if checkpoint:
        shutil.copy2(previous_best, destination / "best.pt")
        restore_rng(checkpoint["rng_state"], generators)
        write_history(destination / "history.csv", history)
    print(f"Run directory: {destination}", flush=True)
    try:
        for epoch in range(start_epoch, args.epochs):
            frozen = set_training_phase(model, epoch)
            learning_rate = optimizer.param_groups[0]["lr"]
            training_loss = train_one_epoch(model, train_loader, optimizer, criterion, device, scaler, args.amp)
            metrics, _, _, _ = evaluate(model, val_loader, criterion, device)
            scheduler.step()
            row = {"epoch": epoch + 1, "backbone_frozen": frozen, "lr": learning_rate, "train_loss": training_loss,
                   "val_loss": metrics["loss"], "val_accuracy": metrics["accuracy"], "val_macro_f1": metrics["macro_f1"],
                   "val_macro_precision": metrics["macro_precision"], "val_macro_recall": metrics["macro_recall"]}
            history.append(row)
            improved = metrics["macro_f1"] > best_f1
            if improved:
                best_f1, best_epoch = metrics["macro_f1"], epoch
            payload = {"schema_version": 1, "epoch": epoch, "contract": contract,
                       "model_state": model.state_dict(), "optimizer_state": optimizer.state_dict(),
                       "scheduler_state": scheduler.state_dict(), "scaler_state": scaler.state_dict(),
                       "rng_state": rng_state(generators), "best_f1": best_f1, "best_epoch": best_epoch,
                       "history": history, "validation_metrics": metrics,
                       "pretrained_initialization": run["pretrained_initialization"]}
            if improved:
                _save_checkpoint(destination / "best.pt", payload)
            _save_checkpoint(destination / "last.pt", payload)
            write_history(destination / "history.csv", history)
            run.update(last_completed_epoch=epoch + 1, best_epoch=best_epoch + 1, best_validation_macro_f1=best_f1)
            write_json(destination / "run.json", run)
            print(json.dumps(row), flush=True)
        best = torch.load(destination / "best.pt", map_location="cpu", weights_only=False)
        model.load_state_dict(best["model_state"])
        metrics, confusion, logits, targets = evaluate(model, val_loader, criterion, device)
        np.savez_compressed(destination / "validation_logits.npz", logits=logits, labels=targets,
                            object_ids=np.asarray([s.object_id for s in samples["val"]]),
                            paths=np.asarray([str(s.path) for s in samples["val"]]), class_names=np.asarray(labels))
        with (destination / "validation_confusion.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["true_class / predicted_class", *labels])
            writer.writerows([label, *confusion[index].tolist()] for index, label in enumerate(labels))
        with (destination / "validation_predictions.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["path", "class", "object_id", "source", "sha256", "true_index", "predicted_index"])
            for sample, predicted in zip(samples["val"], logits.argmax(axis=1)):
                writer.writerow([str(sample.path), sample.label, sample.object_id, sample.source, sample.sha256, sample.target, int(predicted)])
        run["validation_metrics"] = metrics
        run["export"] = None if args.skip_export else export_best_onnx(model, samples["val"][0], destination, args.latency_warmup, args.latency_repeats, args.onnx_threads)
        run["status"] = "trained_not_exported" if args.skip_export else "trained_and_export_verified"
        run["completed_at"] = datetime.now(timezone.utc).isoformat()
        run["artifact_hashes"] = {p.name: sha256_file(p) for p in sorted(destination.iterdir()) if p.is_file() and p.name != "run.json"}
        write_json(destination / "run.json", run)
        print(f"Completed: {destination}. Calibration and a separate real benchmark are still required before deployment.", flush=True)
        return destination
    except BaseException as exc:
        run.update(status="interrupted" if isinstance(exc, KeyboardInterrupt) else "failed", error=f"{type(exc).__name__}: {exc}")
        write_json(destination / "run.json", run)
        raise


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, required=True, help="Root containing train/<class> and val/<class>")
    parser.add_argument("--manifest", type=Path, action="append", default=[], help="CSV/JSON/JSONL provenance manifest; repeat for multiple sources")
    parser.add_argument("--taxonomy", type=Path, default=ROOT / "rules" / "taxonomy.yaml")
    parser.add_argument("--check-data", action="store_true", help="Validate without torch, timm, downloads, or output creation")
    parser.add_argument("--allow-missing-classes", action="store_true", help="Diagnostic --check-data only; never allowed for final training")
    parser.add_argument("--arch", choices=ARCHITECTURES, default="efficientnet_b0")
    parser.add_argument("--epochs", type=int, default=None, help="Default 12; --v0 chooses exactly 5")
    parser.add_argument("--v0", action="store_true", help="Explicit five-epoch first real-data experiment")
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--amp", action="store_true", help="CUDA autocast + GradScaler; CPU defaults to float32")
    parser.add_argument("--no-pretrained", action="store_true", help="Explicit ablation only; fresh runs otherwise use pretrained timm weights")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "ml" / "runs", help="Parent of a new exclusive run directory; e.g. --run-name v1")
    parser.add_argument("--run-name", help="Optional new directory name; existing names are rejected")
    parser.add_argument("--resume", type=Path, help="Trusted last.pt/best.pt; full epoch-boundary state restored into a NEW run directory")
    parser.add_argument("--skip-export", action="store_true", help="Explicitly omit export, e.g. interrupted research; no placeholder ONNX produced")
    parser.add_argument("--latency-warmup", type=int, default=10)
    parser.add_argument("--latency-repeats", type=int, default=100)
    parser.add_argument("--onnx-threads", type=int, default=1)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.v0 and args.epochs not in (None, 5):
        parser.error("--v0 is exactly 5 epochs; do not combine with a different --epochs")
    args.epochs = 5 if args.v0 else args.epochs if args.epochs is not None else 12
    if args.epochs < 1 or args.batch_size < 1 or args.workers < 0 or args.seed < 0 or args.seed >= 2 ** 32:
        parser.error("epochs/batch-size must be positive; workers nonnegative; seed in [0, 2**32)")
    if not math.isfinite(args.lr) or args.lr <= 0 or not math.isfinite(args.weight_decay) or args.weight_decay < 0:
        parser.error("lr must be finite and positive; weight-decay finite and nonnegative")
    if args.latency_warmup < 0 or args.latency_repeats < 1 or args.onnx_threads < 1:
        parser.error("latency-warmup must be nonnegative; latency-repeats/onnx-threads positive")
    if args.allow_missing_classes and not args.check_data:
        parser.error("--allow-missing-classes is only a layout diagnostic, not a training option")
    try:
        if args.check_data:
            _, _, report = validate_dataset(args.data_dir, args.taxonomy, args.manifest,
                                            require_all_classes=not args.allow_missing_classes)
            print(json.dumps(report, indent=2))
        else:
            train(args)
    except (OSError, ValueError, RuntimeError, ImportError, KeyError) as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
