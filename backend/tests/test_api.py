from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from backend.app import main as main_module
from backend.app.main import app

client = TestClient(app)


def _valid_jpeg():
    buffer = BytesIO()
    Image.new("RGB", (64, 64), "white").save(buffer, format="JPEG")
    return buffer.getvalue()


def test_root_serves_judge_ui():
    response = client.get("/")
    assert response.status_code == 200
    assert "Bin-Truth" in response.text


def test_health_reports_rules_and_honest_classifier_state():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert set(data["rules_loaded"]) == {"rieti", "rome", "cambridge"}
    assert data["classifier_available"] is True
    assert data["model_version"] == "pilot_v1"
    assert data["threshold"] == 1.01
    assert data["classifier_always_abstains"] is True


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


def test_predict_rejects_invalid_image_after_pilot_artifacts_are_installed():
    response = client.post("/api/predict", files={"file": ("unused.png", b"not an image", "image/png")})
    assert response.status_code == 422


def test_classify_runs_pilot_and_honestly_abstains():
    response = client.post("/api/classify", files={"file": ("item.jpg", _valid_jpeg(), "image/jpeg")})
    assert response.status_code == 200
    body = response.json()
    assert body["model_version"] == "pilot_v1"
    assert body["threshold"] == 1.01
    assert body["status"] == "abstain"
    assert body["abstain"] is True
    assert body["item"] is None


def test_classify_route_returns_clear_503_without_verified_artifacts(monkeypatch):
    monkeypatch.setattr(main_module.CLASSIFIER, "session", None)
    monkeypatch.setattr(main_module.CLASSIFIER, "load_error", "Missing artifacts: model.onnx")
    response = client.post("/api/classify", files={"file": ("item.jpg", _valid_jpeg(), "image/jpeg")})
    assert response.status_code == 503
    assert "Choose the item manually" in response.json()["detail"]


def test_classify_rejects_unsupported_media_type():
    response = client.post("/api/classify", files={"file": ("item.txt", b"plain text", "text/plain")})
    assert response.status_code == 415


def test_classify_enforces_six_mib_limit(monkeypatch):
    monkeypatch.setattr(main_module, "MAX_IMAGE_BYTES", 4)
    response = client.post("/api/classify", files={"file": ("item.jpg", b"12345", "image/jpeg")})
    assert response.status_code == 413
