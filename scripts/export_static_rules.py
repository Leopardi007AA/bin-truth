#!/usr/bin/env python3
"""Export the reviewed municipal rule registries for the static GitHub Pages UI."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "web" / "rules.json")
    args = parser.parse_args()

    municipalities = []
    for path in sorted((ROOT / "rules" / "municipalities").glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        municipalities.append(data)
    taxonomy = yaml.safe_load((ROOT / "rules" / "taxonomy.yaml").read_text(encoding="utf-8"))
    payload = {"taxonomy": taxonomy, "municipalities": municipalities}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(municipalities)} municipalities to {args.output}")


if __name__ == "__main__":
    main()
