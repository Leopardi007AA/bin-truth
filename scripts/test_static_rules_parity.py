#!/usr/bin/env python3
"""Compare the GitHub Pages rules engine against the Python source of truth."""
from __future__ import annotations

import itertools
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.rules_engine import decide, load_rules  # noqa: E402


def main() -> None:
    data = json.loads((ROOT / "web" / "rules.json").read_text(encoding="utf-8"))
    rule_sets = load_rules(ROOT / "rules" / "municipalities")
    allowed = data["taxonomy"]["attributes"]
    choices = [
        (key, (False, True) if spec["type"] == "boolean" else tuple(spec["values"]))
        for key, spec in allowed.items()
    ]
    attribute_sets = [dict(zip((key for key, _ in choices), values)) for values in itertools.product(*(values for _, values in choices))]

    cases = []
    expected = []
    for slug, rules in sorted(rule_sets.items()):
        city = next(row for row in data["municipalities"] if row["municipality"] == slug)
        for taxonomy_class in data["taxonomy"]["classes"]:
            item = taxonomy_class["id"]
            for attributes in attribute_sets:
                cases.append({"city": slug, "item": item, "attributes": attributes})
                expected.append({"municipality": slug, "name": rules.name, **decide(rules, item, attributes)})

    js = r'''const fs=require("fs");
const data=JSON.parse(fs.readFileSync("web/rules.json","utf8"));
const engine=require("./web/rules-engine.js");
const cases=JSON.parse(fs.readFileSync(0,"utf8"));
const cities=new Map(data.municipalities.map(c=>[c.municipality,c]));
process.stdout.write(JSON.stringify(cases.map(x=>engine.decide(data,cities.get(x.city),x.item,x.attributes))));'''
    result = subprocess.run(["node", "-e", js], cwd=ROOT, input=json.dumps(cases), text=True, capture_output=True, check=True)
    actual = json.loads(result.stdout)
    if actual != expected:
        for index, (got, want) in enumerate(zip(actual, expected)):
            if got != want:
                raise SystemExit(f"Parity mismatch at case {index}: {cases[index]}\nJS: {got}\nPython: {want}")
        raise SystemExit(f"Different result count: JS={len(actual)} Python={len(expected)}")

    print(f"OK: {len(cases)} static decisions match the Python engine.")


if __name__ == "__main__":
    main()
