from __future__ import annotations
import csv
from pathlib import Path
import yaml
import pytest
from backend.app.rules_engine import RuleSet, decide, load_rules, validate

ROOT = Path(__file__).resolve().parents[2]
RULES = load_rules(ROOT / "rules" / "municipalities")
TAXONOMY = yaml.safe_load((ROOT / "rules" / "taxonomy.yaml").read_text(encoding="utf-8"))


def test_all_city_registries_pass_citation_and_schema_validation():
    for city in RULES.values():
        assert validate(city, TAXONOMY) == []


def test_golden_cases_match_expected_decision():
    with (ROOT / "rules" / "golden_cases.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 70
    assert not any("photo" in row for row in rows)
    for row in rows:
        attrs = {}
        for key in ("soiled", "has_cap_or_lid", "is_black_plastic", "has_metallic_layer"):
            if row.get(key, "") != "":
                attrs[key] = row[key].lower() == "true"
        if row.get("glass_color"):
            attrs["glass_color"] = row["glass_color"]
        result = decide(RULES[row["municipality"]], row["item"], attrs)
        assert result["status"] == row["expected_status"], (row, result)
        assert (result.get("bin") or {}).get("id", "") == row["expected_bin"], (row, result)


def test_rieti_asks_before_unresolved_dirty_paper_or_cardboard():
    for item in ("paper", "cardboard"):
        assert decide(RULES["rieti"], item)["status"] == "need_info"
        result = decide(RULES["rieti"], item, {"soiled": True})
        assert result["status"] == "unknown_rule"
        assert result["bin"] is None


def test_cambridge_asks_about_black_plastic_and_metallic_layer():
    assert decide(RULES["cambridge"], "plastic_bottle")["status"] == "need_info"
    assert decide(RULES["cambridge"], "plastic_film_bag")["status"] == "need_info"
    assert decide(RULES["cambridge"], "plastic_film_bag", {"soiled": False, "has_metallic_layer": True})["status"] == "unknown_rule"


def test_rome_pizza_box_rule_has_distinct_source_citation():
    result = decide(RULES["rome"], "cardboard", {"soiled": True})
    assert result["status"] == "ok"
    assert result["bin"]["id"] == "paper"
    assert result["citation"]["doc"] == "ama-paper-faq"


def test_rome_glass_rule_cites_cap_removal_guidance():
    result = decide(RULES["rome"], "glass")
    assert result["status"] == "ok"
    assert result["bin"]["id"] == "glass"
    assert result["citation"]["doc"] == "ama-glass"
    assert "remove plastic, cork or metal caps" in result["instruction_en"]


def test_invalid_attribute_is_rejected():
    with pytest.raises(ValueError, match="unknown attribute"):
        decide(RULES["rome"], "glass", {"made_up": True})
