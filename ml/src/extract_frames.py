"""Extract human-labelled training-extra videos at 0.4 fps by default.

Input video names MUST be <taxonomy-class>_<object-id>.mp4 (or another supported
video suffix). The label is supplied by a human, never inferred by this script.
Output names are <taxonomy-class>_<object-id>_001.jpg, _002.jpg, etc.; relative
parent directories are preserved as contributor/source namespaces. Keep every
view of a physical object in the same namespace and use a consistent object ID.
No input is deleted and an existing output directory is never overwritten.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import yaml

try:
    from .split_objects import (
        DEFAULT_TAXONOMY, SAFE_ID, clean_image_bytes, discover_files,
        load_classes, validate_roots,
    )
except ImportError:
    from split_objects import (
        DEFAULT_TAXONOMY, SAFE_ID, clean_image_bytes, discover_files,
        load_classes, validate_roots,
    )

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}


def parse_video_name(path: Path, classes: list[str]):
    for label in sorted(classes, key=len, reverse=True):
        prefix = label + "_"
        if path.stem.startswith(prefix):
            object_id = path.stem[len(prefix):]
            if SAFE_ID.fullmatch(object_id):
                return label, object_id
    return None


def ffmpeg_command(executable: str, video: Path, pattern: Path, fps: float) -> list[str]:
    # No shell interpolation. Ignore audio/subtitles/metadata; only first video stream.
    return [executable, "-nostdin", "-hide_banner", "-loglevel", "error", "-n",
            "-threads", "1", "-i", str(video), "-map", "0:v:0", "-vf", f"fps={fps:.12g}",
            "-q:v", "2", "-map_metadata", "-1", "-an", "-sn", "-threads", "1", str(pattern)]


def extract_frames(input_dir: Path, output_dir: Path, *, taxonomy_path: Path = DEFAULT_TAXONOMY,
                   fps: float = 0.4, ffmpeg: str = "ffmpeg", dry_run: bool = False) -> dict:
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("fps must be finite and greater than zero.")
    roots, output = validate_roots([input_dir], output_dir)
    root = roots[0]
    classes = load_classes(taxonomy_path)
    videos = discover_files(root, VIDEO_EXTS)
    if not videos:
        raise ValueError(f"No supported videos found under {root}; collect human-labelled videos first.")
    items = []
    used_prefixes = set()
    physical_labels = {}
    for video in videos:
        parsed = parse_video_name(video, classes)
        if not parsed:
            raise ValueError(f"Video needs an explicit known class and safe object ID: {video.name}")
        label, object_id = parsed
        relative = video.relative_to(root)
        prefix = (relative.parent.as_posix(), video.stem)
        if prefix in used_prefixes:
            raise ValueError(f"Videos would produce colliding frame names: {relative}")
        used_prefixes.add(prefix)
        object_key = (relative.parent.as_posix(), object_id)
        previous = physical_labels.setdefault(object_key, label)
        if previous != label:
            raise ValueError(f"Contradictory video labels for object {object_key}: {previous}, {label}")
        items.append({"input_path": str(video), "relative_video": relative.as_posix(),
                      "class": label, "object_id": object_id,
                      "namespace": relative.parent.as_posix(),
                      "output_pattern": (relative.parent / f"{video.stem}_%03d.jpg").as_posix(),
                      "frames": 0})
    report = {"schema_version": 1, "input_dir": str(root), "output_dir": str(output),
              "fps": fps, "class_order": classes, "videos": items, "records": [],
              "label_policy": "Human filename labels only; no model or automatic class inference.",
              "metadata_policy": "EXIF orientation baked; EXIF/GPS/ICC/comments removed by Pillow. "
                                 "Deterministic JPEG quality=95, subsampling=0, optimize=False.",
              "object_policy": "All views of one physical object must share its object ID and "
                               "relative parent namespace; splitting is a separate preparation step.",
              "dry_run": dry_run}
    if dry_run:
        print(f"DRY RUN: {len(items)} labelled videos; fps={fps:g}; output={output}")
        for item in items:
            print(f"  {item['relative_video']} -> {item['output_pattern']}")
        print("No ffmpeg process started; no directories or frames created.")
        return report
    executable = shutil.which(ffmpeg)
    if executable is None:
        raise ValueError(f"ffmpeg executable not found: {ffmpeg}. Install ffmpeg or use --ffmpeg PATH.")
    output.mkdir(parents=True, exist_ok=False)
    marker = output / ".incomplete"
    marker.write_text("Extraction incomplete. Inspect this new tree; no input was deleted.\n", encoding="utf-8")
    for item in items:
        video = Path(item["input_path"])
        # Only this script-owned temporary directory is cleaned up. Never rmtree input/output.
        with tempfile.TemporaryDirectory(prefix="bin-truth-frames-") as temporary:
            temporary = Path(temporary)
            command = ffmpeg_command(executable, video, temporary / "frame_%03d.jpg", fps)
            result = subprocess.run(command, capture_output=True, text=True, check=False)
            if result.returncode:
                raise ValueError(f"ffmpeg failed for {video.name}: {result.stderr[-3000:].strip()}")
            raw_frames = sorted(temporary.glob("frame_*.jpg"), key=lambda p: int(p.stem.rsplit("_", 1)[1]))
            if not raw_frames:
                raise ValueError(f"No frames extracted from {video.name}; check duration, stream and fps.")
            destination_dir = output / item["namespace"]
            destination_dir.mkdir(parents=True, exist_ok=True)
            video_sha256 = hashlib.sha256(video.read_bytes()).hexdigest()
            item["sha256"] = video_sha256
            for index, frame in enumerate(raw_frames, 1):
                name = f"{video.stem}_{index:03d}.jpg"
                data = clean_image_bytes(frame, jpeg=True)
                destination = destination_dir / name
                with destination.open("xb") as handle:
                    handle.write(data)
                report["records"].append({
                    "path": destination.relative_to(output).as_posix(),
                    "input_video": item["relative_video"], "class": item["class"],
                    "object_id": item["object_id"], "namespace": item["namespace"],
                    "view": index, "sha256": hashlib.sha256(data).hexdigest(),
                })
            item["frames"] = len(raw_frames)
        print(f"  {item['relative_video']}: {item['frames']} metadata-free frames", flush=True)
    with (output / "extraction_manifest.json").open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    marker.unlink()
    print(f"Wrote {len(report['records'])} frames from {len(items)} videos at {fps:g} fps to {output}")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True, help="Local human-labelled videos; nested directories are preserved.")
    parser.add_argument("--output-dir", type=Path, required=True, help="NEW, disjoint frame directory; never overwritten.")
    parser.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    parser.add_argument("--fps", type=float, default=0.4, help="Frames per second, default 0.4 (one per 2.5 seconds).")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="Executable name or path; never run through a shell.")
    parser.add_argument("--dry-run", action="store_true", help="Validate names and print the plan without invoking ffmpeg or writing files.")
    args = parser.parse_args()
    try:
        extract_frames(args.input_dir, args.output_dir, taxonomy_path=args.taxonomy,
                       fps=args.fps, ffmpeg=args.ffmpeg, dry_run=args.dry_run)
    except (ValueError, OSError, yaml.YAMLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
