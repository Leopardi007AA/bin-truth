"""Municipal recycling rules engine. No model inference is performed here."""
from __future__ import annotations

from pathlib import Path
from typing import Any
import yaml

STREAMS = {"paper", "plastic", "metal", "glass", "organic", "residual", "mixed", "hazardous", "textile"}
QUESTIONS = {
    "soiled": {"question_en": "Is it visibly dirty, greasy, or not empty?"},
    "has_cap_or_lid": {"question_en": "Does it still have its cap or lid?"},
    "glass_color": {"question_en": "What colour is the glass?"},
    "is_black_plastic": {"question_en": "Is the plastic black?"},
    "has_metallic_layer": {"question_en": "Does the plastic film or wrapper have a metallic layer?"},
}


class RuleSet:
    def __init__(self, data: dict[str, Any]):
        self.data = data
        self.slug = data["municipality"]
        self.name = data.get("name", self.slug)
        self.bins = data.get("bins", {})
        self.sources = {s["id"]: s for s in data.get("sources", [])}
        self.by_item: dict[str, list[dict[str, Any]]] = {}
        self.unknown_by_item: dict[str, list[dict[str, Any]]] = {}
        for rule in data.get("rules", []):
            self.by_item.setdefault(rule["item"], []).append(rule)
        for rule in data.get("unknown_rules", []):
            self.unknown_by_item.setdefault(rule["item"], []).append(rule)


def load_rules(directory: str | Path) -> dict[str, RuleSet]:
    """Load all city YAML files in a directory, failing on duplicate slugs."""
    out: dict[str, RuleSet] = {}
    for path in sorted(Path(directory).glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        rules = RuleSet(data)
        if rules.slug in out:
            raise ValueError(f"duplicate municipality slug: {rules.slug}")
        out[rules.slug] = rules
    return out


def _bin_info(rules: RuleSet, bin_id: str) -> dict[str, Any]:
    return {"id": bin_id, **rules.bins[bin_id]}


def _outcome(rule: dict[str, Any], is_unknown: bool) -> str:
    return "unknown_rule" if is_unknown else str(rule["bin"])


def _matches(rule: dict[str, Any], attrs: dict[str, Any]) -> bool:
    return not any(key in attrs and attrs[key] != value for key, value in rule.get("when", {}).items())


def _decision_for_unknown(rule: dict[str, Any] | None, reason: str) -> dict[str, Any]:
    return {
        "status": "unknown_rule",
        "bin": None,
        "instruction_en": "Check the local waste-service guidance for this item.",
        "citation": None,
        "reason": (rule or {}).get("reason", reason),
        "ask": [],
    }


def decide(rules: RuleSet, item: str, attributes: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return an evidenced bin, a follow-up question, or an explicit unknown.

    Missing attributes are not treated as false. Rules and explicit unknown cases
    are evaluated together so an uncovered branch cannot silently fall through to
    a bin. When every possible branch gives the same bin, no question is needed.
    """
    attrs = {k: v for k, v in (attributes or {}).items() if v is not None and v != ""}
    invalid = set(attrs) - set(QUESTIONS)
    if invalid:
        raise ValueError(f"unknown attribute(s): {', '.join(sorted(invalid))}")

    candidates: list[tuple[dict[str, Any], bool]] = []
    candidates.extend((r, False) for r in rules.by_item.get(item, []) if _matches(r, attrs))
    candidates.extend((r, True) for r in rules.unknown_by_item.get(item, []) if _matches(r, attrs))
    if not candidates:
        return _decision_for_unknown(None, f"No documented rule for {item} in {rules.name}.")

    outcomes = {_outcome(rule, is_unknown) for rule, is_unknown in candidates}
    if len(outcomes) > 1:
        missing = sorted({key for rule, _ in candidates for key in rule.get("when", {}) if key not in attrs})
        if not missing:
            return _decision_for_unknown(None, f"Conflicting rules for {item} in {rules.name}; review the registry.")
        return {
            "status": "need_info",
            "bin": None,
            "instruction_en": "",
            "citation": None,
            "reason": "The destination depends on an attribute that is not known yet.",
            "ask": [{"attribute": key, **QUESTIONS[key]} for key in missing],
        }

    # Same destination across all possible branches: choose the most specific citation.
    rule, is_unknown = max(candidates, key=lambda pair: len(pair[0].get("when", {})))
    if is_unknown:
        return _decision_for_unknown(rule, "The reviewed sources do not establish a destination for this case.")
    citation = dict(rule.get("citation") or {})
    source = rules.sources.get(citation.get("doc"), {})
    citation["source_url"] = source.get("url")
    citation["source_title"] = source.get("title")
    return {
        "status": "ok",
        "bin": _bin_info(rules, rule["bin"]),
        "instruction_en": rule.get("instruction_en", ""),
        "citation": citation,
        "reason": None,
        "ask": [],
    }


def compare(all_rules: dict[str, RuleSet], item: str, attributes: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    return [
        {"municipality": slug, "name": rules.name, **decide(rules, item, attributes)}
        for slug, rules in sorted(all_rules.items())
    ]


def validate(rules: RuleSet, taxonomy: dict[str, Any], max_quote_words: int = 25) -> list[str]:
    """Return human-readable registry errors; an empty list means structurally valid."""
    errors: list[str] = []
    classes = {entry["id"] for entry in taxonomy.get("classes", [])}
    attributes = taxonomy.get("attributes", {})
    allowed_attributes = set(attributes)
    coverage = rules.data.get("coverage", {})
    if set(coverage) != classes:
        errors.append(f"{rules.slug}: coverage must declare every taxonomy class exactly once")
    for item, status in coverage.items():
        if status not in {"supported", "unknown"}:
            errors.append(f"{rules.slug}: coverage for {item} must be supported or unknown")

    for bin_id, info in rules.bins.items():
        if info.get("stream") not in STREAMS:
            errors.append(f"{rules.slug} bin '{bin_id}': invalid stream")
        for key in ("label_local", "label_en", "color"):
            if not str(info.get(key, "")).strip():
                errors.append(f"{rules.slug} bin '{bin_id}': missing {key}")

    def check_when(when: dict[str, Any], tag: str) -> None:
        for key, value in when.items():
            if key not in allowed_attributes:
                errors.append(f"{tag}: unknown attribute '{key}'")
                continue
            spec = attributes[key]
            if spec.get("type") == "boolean" and not isinstance(value, bool):
                errors.append(f"{tag}: {key} must be boolean")
            if spec.get("type") == "enum" and value not in spec.get("values", []):
                errors.append(f"{tag}: invalid value {value!r} for {key}")

    for i, rule in enumerate(rules.data.get("rules", [])):
        tag = f"{rules.slug} rule #{i} ({rule.get('item')})"
        if rule.get("item") not in classes:
            errors.append(f"{tag}: unknown taxonomy item")
        if rule.get("bin") not in rules.bins:
            errors.append(f"{tag}: unknown bin '{rule.get('bin')}'")
        check_when(rule.get("when", {}), tag)
        citation = rule.get("citation") or {}
        if citation.get("doc") not in rules.sources:
            errors.append(f"{tag}: citation.doc missing or not in sources")
        if not str(citation.get("page", "")).strip():
            errors.append(f"{tag}: citation.page/section is required")
        quote = str(citation.get("quote", "")).strip()
        if not quote or len(quote.split()) > max_quote_words:
            errors.append(f"{tag}: citation.quote missing or longer than {max_quote_words} words")
        if rules.data.get("language", "en") != "en" and not str(citation.get("quote_en", "")).strip():
            errors.append(f"{tag}: citation.quote_en (English translation) is required")
        if not str(rule.get("instruction_en", "")).strip():
            errors.append(f"{tag}: instruction_en is required")

    for i, rule in enumerate(rules.data.get("unknown_rules", [])):
        tag = f"{rules.slug} unknown rule #{i} ({rule.get('item')})"
        if rule.get("item") not in classes:
            errors.append(f"{tag}: unknown taxonomy item")
        if not str(rule.get("reason", "")).strip():
            errors.append(f"{tag}: reason is required")
        check_when(rule.get("when", {}), tag)

    # Identical condition branches with different destinations are ambiguous configuration.
    seen: dict[tuple[str, tuple[tuple[str, str], ...]], str] = {}
    for rule, is_unknown in [*((r, False) for r in rules.data.get("rules", [])), *((r, True) for r in rules.data.get("unknown_rules", []))]:
        key = (rule.get("item", ""), tuple(sorted((k, repr(v)) for k, v in rule.get("when", {}).items())))
        outcome = "unknown_rule" if is_unknown else str(rule.get("bin"))
        if key in seen and seen[key] != outcome:
            errors.append(f"{rules.slug} {key[0]}: duplicate conditions have conflicting outcomes")
        seen[key] = outcome

    for item, status in coverage.items():
        has_rule = bool(rules.by_item.get(item))
        if status == "supported" and not has_rule:
            errors.append(f"{rules.slug}: class {item} is marked supported but has no rule")
        if status == "unknown" and has_rule:
            errors.append(f"{rules.slug}: class {item} is marked unknown but has a destination rule")
    return errors
