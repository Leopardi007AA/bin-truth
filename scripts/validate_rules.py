#!/usr/bin/env python3
"""Validate every municipality registry against the shared taxonomy."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import yaml
from backend.app.rules_engine import load_rules, validate

def main() -> int:
    taxonomy = yaml.safe_load((ROOT / "rules" / "taxonomy.yaml").read_text(encoding="utf-8"))
    rulesets = load_rules(ROOT / "rules" / "municipalities")
    if not rulesets:
        print("No municipality YAML files found", file=sys.stderr)
        return 1
    errors = []
    for slug, rules in rulesets.items():
        problems = validate(rules, taxonomy)
        if problems:
            errors.extend(problems)
        else:
            print(f"OK {slug}: {len(rules.data.get('rules', []))} cited rules, {len(rules.data.get('unknown_rules', []))} explicit unknown branches")
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors), file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
