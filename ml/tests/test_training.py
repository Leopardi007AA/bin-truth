"""Software fixtures ONLY: generated pixels are not project data or model metrics.

Every fixture/checkpoint/ONNX file stays in pytest's temporary directory. The
optional torch/timm/ONNX smoke tests never download pretrained weights, retain
artifacts, or constitute a real BinTruth experiment.
"""
from __future__ import annotations
import csv
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image
import pytest

from ml.src import train

ROOT = Path(__file__).resolve().parents[2]
TAXONOMY = ROOT / "rules/taxonomy.yaml"


@pytest.fixture
def synthetic_layout(tmp_path):
    """24 distinct encoded images solely for input-validation unit tests."""
    labels = train.load_labels(TAXONOMY)
    root = tmp_path / "software_fixture"
    rows = []
    for split_number, split in enumerate(("train", "val")):
        for index, label in enumerate(labels):
            path = root / split / label / "fixture.png"
            path.parent.mkdir(parents=True)
            Image.new("RGB", (19 + index, 17), (index * 13, 20 + split_number * 60, 90)).save(path)
            rows.append({"path": path.relative_to(root).as_posix(), "class": label,
                         "object_id": f"software-{split}-{index}", "source": "software_test_only",
                         "split": split, "sha256": train.sha256_file(path)})
    manifest = root / "manifest.csv"
    _write_manifest(manifest, rows)
    return root, manifest, rows, labels


def _write_manifest(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=sorted(train.MANIFEST_FIELDS))
        writer.writeheader()
        writer.writerows(rows)


def test_help_and_module_import_do_not_require_torch():
    code = "from ml.src.train import main; import sys; assert 'torch' not in sys.modules; main(['--help'])"
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "--check-data" in result.stdout and "--v0" in result.stdout


def test_cli_check_data_has_no_torch_import_or_output(synthetic_layout, tmp_path):
    root, manifest, _, _ = synthetic_layout
    output = tmp_path / "must_not_exist"
    code = ("import sys; from ml.src.train import main; "
            "status=main(sys.argv[1:]); assert 'torch' not in sys.modules; raise SystemExit(status)")
    result = subprocess.run([sys.executable, "-c", code, "--data-dir", str(root), "--manifest", str(manifest),
                             "--check-data", "--output-dir", str(output)], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["final_training_ready"] is True
    assert not output.exists()


def test_folder_loader_order_is_taxonomy_not_alphabetical(synthetic_layout):
    root, manifest, _, labels = synthetic_layout
    ordered, samples, report = train.validate_dataset(root, TAXONOMY, [manifest], require_manifest=True)
    assert labels != sorted(labels)
    assert ordered == labels
    assert [s.label for s in samples["train"]] == labels
    assert [s.target for s in samples["train"]] == list(range(12))
    assert report["counts"]["val"]["battery"] == 1
    assert report["object_overlap"] == report["sha256_duplicates"] == 0


def test_manifest_independent_layout_is_not_final_training(synthetic_layout):
    root, _, _, labels = synthetic_layout
    samples = train.scan_layout(root, labels)
    assert len(train.TaxonomyDataset(samples["train"])) == 12
    _, _, report = train.validate_dataset(root, TAXONOMY)
    assert report["final_training_ready"] is False
    assert report["object_overlap"] is None
    with pytest.raises(ValueError, match="requires --manifest"):
        train.validate_dataset(root, TAXONOMY, require_manifest=True)


def test_missing_class_rejected_final(synthetic_layout):
    root, _, _, labels = synthetic_layout
    shutil.rmtree(root / "val" / labels[3])
    with pytest.raises(ValueError, match="Missing val class"):
        train.validate_dataset(root, TAXONOMY)
    _, _, diagnostic = train.validate_dataset(root, TAXONOMY, require_all_classes=False)
    assert not diagnostic["final_training_ready"]


def test_duplicate_sha_rejected_even_in_same_split(synthetic_layout):
    root, _, _, labels = synthetic_layout
    shutil.copyfile(root / "train" / labels[0] / "fixture.png", root / "train" / labels[0] / "copy.png")
    with pytest.raises(ValueError, match="SHA256 duplicate"):
        train.validate_dataset(root, TAXONOMY)


def test_object_overlap_rejected(synthetic_layout):
    root, manifest, rows, _ = synthetic_layout
    rows[-1]["object_id"] = rows[0]["object_id"]
    _write_manifest(manifest, rows)
    with pytest.raises(ValueError, match="object overlap"):
        train.validate_dataset(root, TAXONOMY, [manifest])


def test_manifest_sha_and_coverage_rejected(synthetic_layout):
    root, manifest, rows, _ = synthetic_layout
    rows[0]["sha256"] = "0" * 64
    _write_manifest(manifest, rows)
    with pytest.raises(ValueError, match="SHA256 mismatch"):
        train.validate_dataset(root, TAXONOMY, [manifest])
    _write_manifest(manifest, rows[1:])
    with pytest.raises(ValueError, match="exactly cover"):
        train.validate_dataset(root, TAXONOMY, [manifest])


def test_preparation_json_manifest_records_supported(synthetic_layout):
    root, _, rows, _ = synthetic_layout
    path = root / "manifest.json"
    path.write_text(json.dumps({"class_order": train.load_labels(TAXONOMY), "records": rows,
                                "limitations": ["Software test only"]}))
    _, _, report = train.validate_dataset(root, TAXONOMY, [path], require_manifest=True)
    assert report["final_training_ready"]


def test_macro_f1_includes_all_twelve_and_zero_support():
    metrics, confusion = train.classification_metrics([0, 0], [0, 0])
    assert metrics["macro_f1"] == pytest.approx(1 / 12)
    assert metrics["accuracy"] == 1.0
    assert confusion.shape == (12, 12)
    metrics, _ = train.classification_metrics([0, 1], [1, 0])
    assert metrics["macro_f1"] == 0.0


def test_output_directory_is_exclusive_and_non_destructive(tmp_path):
    path = train.new_run_directory(tmp_path / "runs", "v1")
    protected = path / "existing.txt"
    protected.write_text("preserve")
    with pytest.raises(FileExistsError):
        train.new_run_directory(tmp_path / "runs", "v1")
    assert protected.read_text() == "preserve"
    with pytest.raises(ValueError):
        train.new_run_directory(tmp_path / "runs", "../unsafe")


def test_cli_v0_cannot_silently_be_twelve_epochs():
    with pytest.raises(SystemExit) as exc:
        train.main(["--data-dir", "/missing", "--v0", "--epochs", "12"])
    assert exc.value.code == 2
    assert train.build_parser().parse_args(["--data-dir", "unused"]).arch == "efficientnet_b0"


def test_validation_loader_matches_backend_preprocess_exactly(synthetic_layout):
    pytest.importorskip("torch")
    from backend.app.preprocess import preprocess
    root, _, _, labels = synthetic_layout
    sample = train.scan_layout(root, labels)["val"][0]
    image, target = train.TaxonomyDataset([sample])[0]
    with Image.open(sample.path) as original:
        expected = preprocess(original)[0]
    np.testing.assert_array_equal(image.numpy(), expected)
    assert target == 0


def test_frozen_backbone_batchnorm_and_one_step_software_only():
    torch = pytest.importorskip("torch")
    torch.set_num_threads(1)

    class TinyClassifier(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.backbone = torch.nn.Sequential(torch.nn.Conv2d(3, 4, 1), torch.nn.BatchNorm2d(4),
                                                torch.nn.AdaptiveAvgPool2d(1), torch.nn.Flatten())
            self.classifier = torch.nn.Linear(4, 12)

        def get_classifier(self):
            return self.classifier

        def forward(self, images):
            return self.classifier(self.backbone(images))

    train.seed_everything(42)
    model = TinyClassifier()
    original_mean = model.backbone[1].running_mean.clone()
    original_weights = model.backbone[0].weight.detach().clone()
    original_head = model.classifier.weight.detach().clone()
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4)
    loader = [(torch.randn(2, 3, 16, 16), torch.tensor([0, 1]))]
    assert train.set_training_phase(model, 0)
    loss = train.train_one_epoch(model, loader, optimizer, torch.nn.CrossEntropyLoss(label_smoothing=0.0), torch.device("cpu"))
    assert np.isfinite(loss)
    assert torch.equal(original_mean, model.backbone[1].running_mean)
    assert torch.equal(original_weights, model.backbone[0].weight)
    assert not torch.equal(original_head, model.classifier.weight)
    assert train.set_training_phase(model, 1)
    assert not model.backbone[1].training
    assert not train.set_training_phase(model, 2)
    assert model.backbone[1].training and model.backbone[0].weight.requires_grad


def test_actual_timm_default_architecture_forward_backward_software_only():
    torch = pytest.importorskip("torch")
    timm = pytest.importorskip("timm")
    torch.set_num_threads(1)
    train.seed_everything(42)
    # No network/pretraining: this is an ephemeral software assertion, NOT training data.
    model = timm.create_model("efficientnet_b0", pretrained=False, num_classes=12)
    train.set_training_phase(model, 2)
    output = model(torch.randn(2, 3, 224, 224))
    loss = torch.nn.CrossEntropyLoss(label_smoothing=0.0)(output, torch.tensor([0, 11]))
    loss.backward()
    assert output.shape == (2, 12)
    assert model.get_classifier().weight.grad is not None
    assert any(p.grad is not None for name, p in model.named_parameters() if "classifier" not in name)


def test_export_and_rng_checkpoint_software_only(tmp_path, synthetic_layout):
    torch = pytest.importorskip("torch")
    pytest.importorskip("onnx")
    pytest.importorskip("onnxruntime")
    torch.set_num_threads(1)
    train.seed_everything(42)
    root, _, _, labels = synthetic_layout
    sample = train.scan_layout(root, labels)["val"][0]
    sample = train.replace(sample, sha256=train.sha256_file(sample.path))
    model = torch.nn.Sequential(torch.nn.AdaptiveAvgPool2d(1), torch.nn.Flatten(), torch.nn.Linear(3, 12))
    # One software-fixture update prevents testing export only on an untouched model.
    x = train.TaxonomyDataset([sample])[0][0].unsqueeze(0)
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4)
    loss = torch.nn.CrossEntropyLoss()(model(x), torch.tensor([0]))
    loss.backward()
    optimizer.step()
    export_dir = tmp_path / "temporary_software_export"
    export_dir.mkdir()
    metadata = train.export_best_onnx(model, sample, export_dir, warmup=1, repeats=2)
    assert metadata["parity_max_abs_error"] < 1e-3
    assert metadata["latency"]["warmup_count"] == 1
    assert metadata["latency"]["repeat_count"] == 2
    assert (export_dir / "model.onnx").exists()
    assert not (export_dir / "calibration.json").exists()
    generators = {"test": torch.Generator().manual_seed(42)}
    state = train.rng_state(generators)
    expected = torch.rand(2)
    train.restore_rng(state, generators)
    assert torch.equal(expected, torch.rand(2))
    checkpoint = tmp_path / "temporary_checkpoint.pt"
    train._save_checkpoint(checkpoint, {"model_state": model.state_dict(), "optimizer_state": optimizer.state_dict(),
                                        "rng_state": state, "best_f1": 0.0})
    assert torch.load(checkpoint, weights_only=False)["best_f1"] == 0.0
