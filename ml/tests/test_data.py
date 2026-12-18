"""Software-only fixtures test pipeline behavior, not real data or model metrics."""
from __future__ import annotations

from datetime import date
import hashlib
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace

from PIL import Image
import pytest
import yaml

from ml.src import extract_frames as frames_module
from ml.src.extract_frames import extract_frames, ffmpeg_command, parse_video_name
from ml.src.prepare_data import load_mapping, load_provenance, prepare_data
from ml.src.split_objects import (
    DEFAULT_TAXONOMY, build_plan, clean_image_bytes, extra_samples, load_classes,
    make_sample, parse_name, split, validate_roots,
)


@pytest.fixture
def classes():
    return load_classes(DEFAULT_TAXONOMY)


def image(path: Path, number: int = 1, *, exif: bool = False):
    path.parent.mkdir(parents=True, exist_ok=True)
    fixture = Image.new("RGB", (16, 12), (number % 256, (number // 256) % 256, 71))
    if exif:
        metadata = Image.Exif()
        metadata[274] = 6  # Rotate 90 degrees clockwise.
        metadata[315] = "Software fixture author"
        fixture.save(path, exif=metadata)
    else:
        fixture.save(path)
    return path


def taxonomy(path: Path, labels: list[str]):
    path.write_text(yaml.safe_dump({"classes": [{"id": c} for c in labels]}), encoding="utf-8")
    return path


def provenance(path: Path, sources=("public", "train_extra"), *, confirmed=True):
    row = {"title": "Software-only test fixture", "url": "https://example.org/fixture",
           "version": "fixture-v1", "license": "Test fixture terms",
           "license_url": "https://example.org/fixture/terms", "access_date": date.today().isoformat(),
           "verification": {"human_confirmed": confirmed, "verified_by": "Fixture test",
                            "notes": "Software fixture only; no real dataset is claimed."}}
    path.write_text(json.dumps({"schema_version": 1, "sources": {s: row for s in sources}}), encoding="utf-8")
    return path


def mapping(path: Path, rows: dict, skips=None):
    path.write_text(yaml.safe_dump({"mapping": rows, "skip": skips or {}}), encoding="utf-8")
    return path


def public_two(tmp_path: Path, label="paper"):
    root = tmp_path / "public"
    image(root / label / "one.png", 1)
    image(root / label / "two.png", 2)
    return root


def prepare_small(tmp_path: Path, **kwargs):
    root = public_two(tmp_path)
    config = mapping(tmp_path / "mapping.yaml", {"paper": "paper"})
    manifest = provenance(tmp_path / "sources.json")
    return prepare_data(root, tmp_path / "prepared", config, manifest, **kwargs)


def test_taxonomy_order_is_authoritative(classes):
    assert len(classes) == 12
    assert classes[:4] == ["paper", "cardboard", "carton_composite", "glass"]
    assert classes != sorted(classes)


@pytest.mark.parametrize("name, expected", [
    ("plastic_film_bag_obj_01_001.jpg", ("plastic_film_bag", "obj_01")),
    ("carton_composite_obj03_010.PNG", ("carton_composite", "obj03")),
    ("paper_obj_000.jpg", None),
    ("plastic_obj_001.jpg", None),
    ("paper_obj_x.jpg", None),
    ("paper_.._001.jpg", None),
])
def test_parse_explicit_frame_names(classes, name, expected):
    assert parse_name(Path(name), classes) == expected


def test_cleaning_is_deterministic_lossless_and_removes_exif(tmp_path):
    original = image(tmp_path / "fixture.png", 7, exif=True)
    cleaned = clean_image_bytes(original)
    assert cleaned == clean_image_bytes(original)
    with Image.open(BytesIO(cleaned)) as decoded:
        assert decoded.size == (12, 16)
        assert not decoded.getexif()
        assert not decoded.info
    jpeg = clean_image_bytes(original, jpeg=True)
    assert jpeg == clean_image_bytes(original, jpeg=True)
    with Image.open(BytesIO(jpeg)) as decoded:
        assert not decoded.getexif()
        assert "icc_profile" not in decoded.info


def test_metadata_variants_deduplicate_and_keep_provenance(tmp_path):
    root = tmp_path / "input"
    first = image(root / "paper_p1_001.png", 10)
    second = image(root / "paper_p2_001.png", 10)
    with Image.open(second) as opened:
        metadata = Image.Exif()
        metadata[315] = "different metadata"
        opened.save(second, exif=metadata)
    assert first.read_bytes() != second.read_bytes()
    a = make_sample(first, "paper", "p1", "extra", root)
    b = make_sample(second, "paper", "p2", "extra", root)
    assert a.sha256 == b.sha256
    assert a.source_sha256 != b.source_sha256


def test_split_original_api_all_classes_and_object_views(tmp_path, classes):
    root = tmp_path / "extra"
    for index, label in enumerate(classes):
        for obj in range(2):
            for view in (1, 2):
                image(root / f"{label}_{label}-obj{obj}_{view:03d}.png", index * 4 + obj * 2 + view)
    output = tmp_path / "split"
    plan = split(root, output, DEFAULT_TAXONOMY, 0.15, 42)
    assert plan["complete_for_training"] is True
    assert plan["totals"]["written_images"] == 48
    assert (output / "labels.json").is_file()
    assert json.loads((output / "labels.json").read_text()) == classes
    assignments = {}
    hashes = {"train": set(), "val": set()}
    for record in plan["records"]:
        key = record["source"], record["object_id"]
        assert assignments.setdefault(key, record["split"]) == record["split"]
        hashes[record["split"]].add(record["sha256"])
        assert hashlib.sha256((output / record["path"]).read_bytes()).hexdigest() == record["sha256"]
    assert hashes["train"].isdisjoint(hashes["val"])
    assert not (output / ".incomplete").exists()
    for label in classes:
        assert plan["counts"][label]["train"]["images"] == 2
        assert plan["counts"][label]["val"]["images"] == 2
    # Re-run to a different tree yields the same assignment and relative paths.
    other = split(root, tmp_path / "split-again", DEFAULT_TAXONOMY, 0.15, 42)
    assert other["records"] == plan["records"]


def test_duplicate_content_links_entire_objects_not_just_one_frame(tmp_path):
    root = tmp_path / "extra"
    image(root / "paper_a_001.png", 1)
    image(root / "paper_a_002.png", 2)
    image(root / "paper_b_001.png", 1)  # Links a and b, including their other views.
    image(root / "paper_b_002.png", 3)
    image(root / "paper_c_001.png", 4)
    samples = extra_samples(root, ["paper"])
    plan = build_plan(samples, ["paper"], tmp_path / "output")
    assert plan["totals"]["duplicate_images_removed"] == 1
    assert plan["totals"]["independent_groups"] == 2
    linked = [r for r in plan["records"] if r["source_object_id"] in {"object:a", "object:b"}]
    assert len({r["split"] for r in linked}) == 1
    assert len({r["split_group"] for r in linked}) == 1
    assert plan["duplicates"][0]["split"] == linked[0]["split"]


def test_cross_source_duplicate_links_all_views(tmp_path):
    public = tmp_path / "public"
    extra = tmp_path / "extra"
    a = image(public / "paper" / "same.png", 1)
    b = image(extra / "paper_obj_001.png", 1)
    c = image(extra / "paper_obj_002.png", 2)
    d = image(public / "paper" / "independent.png", 3)
    samples = [make_sample(a, "paper", "file:paper/same.png", "public", public),
               make_sample(b, "paper", "object:obj", "train_extra", extra),
               make_sample(c, "paper", "object:obj", "train_extra", extra),
               make_sample(d, "paper", "file:paper/independent.png", "public", public)]
    plan = build_plan(samples, ["paper"], tmp_path / "output")
    linked = [r for r in plan["records"] if r["relative_path"] != "paper/independent.png"]
    assert len({r["split"] for r in linked}) == 1
    assert plan["totals"]["duplicate_images_removed"] == 1


def test_contradictory_duplicate_labels_fail_before_output(tmp_path):
    root = tmp_path / "public"
    a = image(root / "paper" / "one.png", 1)
    b = image(root / "glass" / "same.png", 1)
    samples = [make_sample(a, "paper", "file:paper/one.png", "public", root),
               make_sample(b, "glass", "file:glass/same.png", "public", root)]
    with pytest.raises(ValueError, match="Contradictory duplicate labels"):
        build_plan(samples, ["paper", "glass"], tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_contradictory_extra_object_labels_fail(tmp_path):
    root = tmp_path / "extra"
    image(root / "paper_same_001.png", 1)
    image(root / "glass_same_001.png", 2)
    with pytest.raises(ValueError, match="Contradictory labels for physical object"):
        build_plan(extra_samples(root, ["paper", "glass"]), ["paper", "glass"], tmp_path / "output")


def test_two_files_of_same_content_are_not_two_independent_objects(tmp_path):
    root = tmp_path / "extra"
    image(root / "paper_a_001.png", 1)
    image(root / "paper_b_001.png", 1)
    with pytest.raises(ValueError, match="after deduplication; got 1"):
        build_plan(extra_samples(root, ["paper"]), ["paper"], tmp_path / "output")


@pytest.mark.parametrize("fraction", [0, 0.5, 1, float("nan"), float("inf")])
def test_invalid_split_fraction_is_rejected(tmp_path, fraction):
    with pytest.raises(ValueError, match="val_fraction"):
        build_plan([], ["paper"], tmp_path / "output", fraction)


def test_missing_classes_require_preparation_flag_and_marker(tmp_path, classes):
    with pytest.raises(ValueError, match="All taxonomy classes are required"):
        prepare_small(tmp_path)
    assert not (tmp_path / "prepared").exists()
    plan = prepare_small(tmp_path, allow_missing=True)
    assert plan["complete_for_training"] is False
    assert plan["missing_classes"] == [c for c in classes if c != "paper"]
    assert plan["policy"]["allow_missing"] is True
    assert plan["policy"]["seed"] == 42
    assert plan["policy"]["val_fraction"] == 0.15
    assert "public" in plan["sources"]
    assert "Public images without physical-object IDs" in plan["limitations"][0]
    assert plan["class_order"] == classes


def test_allow_missing_does_not_allow_single_object(tmp_path):
    root = tmp_path / "public"
    image(root / "paper" / "single.png", 1)
    config = mapping(tmp_path / "map.yaml", {"paper": "paper"})
    manifest = provenance(tmp_path / "source.json")
    with pytest.raises(ValueError, match="at least two distinct objects"):
        prepare_data(root, tmp_path / "output", config, manifest, allow_missing=True)
    assert not (tmp_path / "output").exists()


def test_preparation_dry_run_writes_nothing(tmp_path):
    plan = prepare_small(tmp_path, allow_missing=True, dry_run=True)
    assert plan["totals"]["written_images"] == 2
    assert not (tmp_path / "prepared").exists()


def test_example_mapping_merges_glass_and_textiles_and_skips_plastic(tmp_path, classes):
    root = tmp_path / "public"
    folders = ["brown-glass", "green-glass", "white-glass", "clothes", "shoes", "plastic"]
    for index, folder in enumerate(folders):
        image(root / folder / "fixture.png", index + 1)
    config = Path(__file__).resolve().parents[1] / "config" / "class_mapping.example.yaml"
    manifest = provenance(tmp_path / "source.json")
    plan = prepare_data(root, tmp_path / "output", config, manifest, allow_missing=True)
    assert {r["class"] for r in plan["records"]} == {"glass", "textile_shoes"}
    assert plan["skipped"][0]["folder"] == "plastic"
    assert plan["skipped"][0]["images"] == 1
    assert all(r["relative_path"].split("/")[0] != "plastic" for r in plan["records"])
    assert len({r["path"] for r in plan["records"]}) == 5
    assert all(r["object_id"].startswith("public:file:") for r in plan["records"])


def test_generic_plastic_must_never_be_mapped(tmp_path, classes):
    config = mapping(tmp_path / "mapping.yaml", {"plastic": "plastic_bottle"})
    with pytest.raises(ValueError, match="Generic public 'plastic'"):
        load_mapping(config, classes)


def test_generic_plastic_requires_explicit_skip(tmp_path):
    root = public_two(tmp_path)
    image(root / "plastic" / "one.png", 3)
    config = mapping(tmp_path / "map.yaml", {"paper": "paper"})
    manifest = provenance(tmp_path / "sources.json")
    with pytest.raises(ValueError, match="explicit skip entry"):
        prepare_data(root, tmp_path / "output", config, manifest, allow_missing=True)


def test_unknown_folder_and_unknown_target_fail(tmp_path, classes):
    config = mapping(tmp_path / "mapping.yaml", {"paper": "unknown"})
    with pytest.raises(ValueError, match="Unknown taxonomy target"):
        load_mapping(config, classes)
    root = public_two(tmp_path)
    image(root / "mystery" / "one.png", 3)
    config = mapping(config, {"paper": "paper"})
    manifest = provenance(tmp_path / "sources.json")
    with pytest.raises(ValueError, match="Unmapped public folder"):
        prepare_data(root, tmp_path / "output", config, manifest, allow_missing=True)


@pytest.mark.parametrize("folder", ["../paper", "a/b", "a\\b", ".", ".."])
def test_mapping_path_traversal_is_rejected(tmp_path, classes, folder):
    config = mapping(tmp_path / "mapping.yaml", {folder: "paper"})
    with pytest.raises(ValueError, match="Unsafe public class-folder"):
        load_mapping(config, classes)


def test_verification_is_required_even_in_dry_run(tmp_path):
    root = public_two(tmp_path)
    config = mapping(tmp_path / "mapping.yaml", {"paper": "paper"})
    manifest = provenance(tmp_path / "sources.json", confirmed=False)
    with pytest.raises(ValueError, match="human_confirmed=true"):
        prepare_data(root, tmp_path / "output", config, manifest, allow_missing=True, dry_run=True)
    assert not (tmp_path / "output").exists()


def test_example_provenance_is_deliberately_not_usable():
    manifest = Path(__file__).resolve().parents[1] / "config" / "source_manifest.example.json"
    with pytest.raises(ValueError, match="placeholder"):
        load_provenance(manifest, ["public"])


@pytest.mark.parametrize("field", ["title", "url", "version", "license", "license_url", "access_date"])
def test_all_provenance_metadata_fields_are_required(tmp_path, field):
    manifest = provenance(tmp_path / "sources.json")
    data = json.loads(manifest.read_text())
    del data["sources"]["public"][field]
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match=field):
        load_provenance(manifest, ["public"])


def test_extra_source_also_needs_provenance(tmp_path):
    root = public_two(tmp_path)
    extra = tmp_path / "extra"
    image(extra / "glass_g1_001.png", 3)
    image(extra / "glass_g2_001.png", 4)
    config = mapping(tmp_path / "mapping.yaml", {"paper": "paper"})
    manifest = provenance(tmp_path / "sources.json", sources=("public",))
    with pytest.raises(ValueError, match="Missing provenance for source 'train_extra'"):
        prepare_data(root, tmp_path / "output", config, manifest, extra_dir=extra, allow_missing=True)


def test_nested_public_and_extra_names_are_unique(tmp_path):
    public = tmp_path / "public"
    image(public / "paper" / "alice" / "same.png", 1)
    image(public / "paper" / "bob" / "same.png", 2)
    extra = tmp_path / "extra"
    image(extra / "alice" / "glass_obj_001.png", 3)
    image(extra / "bob" / "glass_obj_001.png", 4)
    config = mapping(tmp_path / "mapping.yaml", {"paper": "paper"})
    manifest = provenance(tmp_path / "sources.json")
    plan = prepare_data(public, tmp_path / "output", config, manifest, extra_dir=extra, allow_missing=True)
    assert len({r["path"] for r in plan["records"]}) == 4
    assert {r["source"] for r in plan["records"]} == {"public", "train_extra"}
    assert len({r["object_id"] for r in plan["records"]}) == 4


def test_output_tree_is_never_overwritten_or_deleted(tmp_path):
    root = public_two(tmp_path)
    output = tmp_path / "output"
    output.mkdir()
    sentinel = output / "precious.txt"
    sentinel.write_text("Do not delete")
    with pytest.raises(ValueError, match="Output already exists"):
        validate_roots([root], output)
    assert sentinel.read_text() == "Do not delete"
    assert (root / "paper" / "one.png").exists()


def test_input_output_overlap_is_rejected_in_both_directions(tmp_path):
    root = public_two(tmp_path)
    with pytest.raises(ValueError, match="disjoint"):
        validate_roots([root], root / "output")
    # A nonexistent output cannot ordinarily be an existing input's ancestor;
    # the existing-output rule rejects that case before any writes as well.
    with pytest.raises(ValueError, match="Output already exists"):
        validate_roots([root], root.parent)


def test_symlink_input_and_parent_traversal_are_rejected(tmp_path):
    root = public_two(tmp_path)
    link = tmp_path / "link"
    link.symlink_to(root, target_is_directory=True)
    with pytest.raises(ValueError, match="Symlink"):
        validate_roots([link], tmp_path / "output")
    with pytest.raises(ValueError, match="Parent traversal"):
        validate_roots([root], tmp_path / "unused" / ".." / "output")
    (root / "paper" / "link.png").symlink_to(root / "paper" / "one.png")
    with pytest.raises(ValueError, match="Symlink input"):
        extra_samples(root, ["paper"])


def test_unsafe_source_namespace_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="Source ID"):
        prepare_small(tmp_path, public_source_id="../outside", allow_missing=True)


def test_empty_and_malformed_extra_fail(tmp_path):
    root = tmp_path / "extra"
    root.mkdir()
    with pytest.raises(ValueError, match="No image files"):
        extra_samples(root, ["paper"])
    image(root / "unlabelled.png")
    with pytest.raises(ValueError, match="Cannot parse"):
        extra_samples(root, ["paper"])


def test_corrupt_image_fails_before_output(tmp_path):
    root = tmp_path / "extra"
    root.mkdir()
    (root / "paper_obj_001.png").write_bytes(b"not an image")
    with pytest.raises(ValueError, match="Cannot safely decode"):
        extra_samples(root, ["paper"])


def test_video_name_uses_known_human_label_only(classes):
    assert parse_video_name(Path("plastic_film_bag_obj03.mp4"), classes) == ("plastic_film_bag", "obj03")
    assert parse_video_name(Path("plastic_obj03.mp4"), classes) is None
    assert parse_video_name(Path("paper_..mp4"), classes) is None


def test_extraction_dry_run_needs_no_ffmpeg_and_writes_nothing(tmp_path):
    root = tmp_path / "videos"
    root.mkdir()
    (root / "carton_composite_obj03.mp4").write_bytes(b"software dry-run fixture only")
    plan = extract_frames(root, tmp_path / "frames", ffmpeg="missing-executable", dry_run=True)
    assert plan["fps"] == 0.4
    assert plan["videos"][0]["output_pattern"] == "carton_composite_obj03_%03d.jpg"
    assert not (tmp_path / "frames").exists()


@pytest.mark.parametrize("fps", [0, -1, float("nan"), float("inf")])
def test_invalid_fps_rejected(tmp_path, fps):
    with pytest.raises(ValueError, match="fps"):
        extract_frames(tmp_path, tmp_path / "frames", fps=fps, dry_run=True)


def test_extraction_duplicate_video_stems_rejected(tmp_path):
    root = tmp_path / "videos"
    root.mkdir()
    (root / "paper_obj.mp4").write_bytes(b"fixture")
    (root / "paper_obj.mov").write_bytes(b"fixture")
    with pytest.raises(ValueError, match="colliding frame names"):
        extract_frames(root, tmp_path / "frames", dry_run=True)


def test_extraction_mock_ffmpeg_names_metadata_and_namespace(tmp_path, monkeypatch):
    root = tmp_path / "videos"
    (root / "alice").mkdir(parents=True)
    (root / "alice" / "carton_composite_obj03.mp4").write_bytes(b"software fixture")
    commands = []

    def fake_run(command, **kwargs):
        commands.append(command)
        pattern = command[-1]
        image(Path(pattern.replace("%03d", "001")), 10, exif=True)
        image(Path(pattern.replace("%03d", "002")), 40, exif=True)
        return SimpleNamespace(returncode=0, stderr="")

    monkeypatch.setattr(frames_module.shutil, "which", lambda executable: "/fixture/ffmpeg")
    monkeypatch.setattr(frames_module.subprocess, "run", fake_run)
    output = tmp_path / "frames"
    plan = extract_frames(root, output, fps=0.8)
    assert "fps=0.8" in commands[0]
    assert "-nostdin" in commands[0] and "-n" in commands[0]
    assert plan["videos"][0]["frames"] == 2
    assert [r["path"] for r in plan["records"]] == [
        "alice/carton_composite_obj03_001.jpg", "alice/carton_composite_obj03_002.jpg"]
    for record in plan["records"]:
        with Image.open(output / record["path"]) as decoded:
            assert decoded.size == (12, 16)
            assert not decoded.getexif()
    assert (output / "extraction_manifest.json").is_file()
    assert not (output / ".incomplete").exists()


def test_ffmpeg_failure_leaves_new_output_marked_and_input_untouched(tmp_path, monkeypatch):
    root = tmp_path / "videos"
    root.mkdir()
    video = root / "paper_obj.mp4"
    video.write_bytes(b"fixture video")
    monkeypatch.setattr(frames_module.shutil, "which", lambda executable: "/fixture/ffmpeg")
    monkeypatch.setattr(frames_module.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(returncode=1, stderr="fixture failure"))
    with pytest.raises(ValueError, match="ffmpeg failed"):
        extract_frames(root, tmp_path / "frames")
    assert video.read_bytes() == b"fixture video"
    assert (tmp_path / "frames" / ".incomplete").is_file()


def test_ffmpeg_argument_list_does_not_use_shell(tmp_path):
    command = ffmpeg_command("ffmpeg", tmp_path / "paper_obj.mp4", tmp_path / "frame_%03d.jpg", 0.4)
    assert isinstance(command, list)
    assert "fps=0.4" in command
    assert command[-1].endswith("frame_%03d.jpg")


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is an optional system dependency")
def test_real_ffmpeg_software_video_smoke(tmp_path):
    root = tmp_path / "videos"
    root.mkdir()
    video = root / "paper_softwarefixture.mp4"
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-n",
                    "-f", "lavfi", "-i", "testsrc2=size=32x24:rate=5", "-t", "5",
                    "-c:v", "mpeg4", "-threads", "1", str(video)], check=True, capture_output=True)
    first = extract_frames(root, tmp_path / "frames-a")
    second = extract_frames(root, tmp_path / "frames-b")
    assert first["videos"][0]["frames"] == 2
    assert [r["path"] for r in first["records"]] == ["paper_softwarefixture_001.jpg", "paper_softwarefixture_002.jpg"]
    assert first["records"] == second["records"]


@pytest.mark.parametrize("module", ["ml.src.split_objects", "ml.src.prepare_data", "ml.src.extract_frames"])
def test_cli_help_is_available(module):
    result = subprocess.run(["python", "-m", module, "--help"], text=True, capture_output=True)
    assert result.returncode == 0
    assert "--dry-run" in result.stdout
