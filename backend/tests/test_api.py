from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_root_serves_manual_prototype():
    response = client.get("/")
    assert response.status_code == 200
    assert "Bin-Truth" in response.text


def test_health_reports_rules_available_but_classifier_absent():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert set(data["rules_loaded"]) == {"rieti", "rome", "cambridge"}
    assert data["classifier_available"] is False


def test_municipalities_endpoint_lists_three_cities():
    response = client.get("/api/municipalities")
    assert response.status_code == 200
    assert {row["slug"] for row in response.json()} == {"rieti", "rome", "cambridge"}


def test_manual_decision_includes_a_clickable_official_source():
    response = client.post("/api/decide", json={"municipality": "cambridge", "item": "glass", "attributes": {}})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["bin"]["id"] == "blue"
    assert data["citation"]["source_url"].startswith("https://")


def test_rule_engine_asks_for_black_plastic_condition():
    response = client.post("/api/decide", json={"municipality": "cambridge", "item": "plastic_bottle", "attributes": {}})
    assert response.status_code == 200
    assert response.json()["status"] == "need_info"


def test_city_comparison_returns_all_three_cities():
    response = client.post("/api/compare", json={"item": "glass", "attributes": {}})
    assert response.status_code == 200
    assert {row["municipality"] for row in response.json()} == {"rieti", "rome", "cambridge"}


def test_predict_fails_closed_while_artifacts_are_missing():
    response = client.post("/api/predict", files={"file": ("unused.png", b"not an image", "image/png")})
    assert response.status_code == 503
    assert "artifacts" in response.json()["detail"].lower()
