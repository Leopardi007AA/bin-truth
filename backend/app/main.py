"""FastAPI service for municipal disposal rules; image inference is intentionally unavailable without a model."""
from __future__ import annotations
from pathlib import Path
from typing import Any
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field
import io
import yaml
from .classifier import ModelUnavailable, OnnxClassifier
from .rules_engine import RuleSet, compare, decide, load_rules

ROOT = Path(__file__).resolve().parents[2]
RULES_DIR = ROOT / "rules" / "municipalities"
WEB_DIR = ROOT / "web"
ARTIFACTS_DIR = ROOT / "ml" / "artifacts"
RULESETS = load_rules(RULES_DIR)
TAXONOMY = yaml.safe_load((ROOT / "rules" / "taxonomy.yaml").read_text(encoding="utf-8"))
LABELS = [entry["id"] for entry in TAXONOMY["classes"]]
CLASSIFIER = OnnxClassifier(ARTIFACTS_DIR, LABELS)
MAX_IMAGE_BYTES = 6 * 1024 * 1024

app = FastAPI(title="Bin-Truth API", version="0.1.0", description="Municipal recycling rules with cited decisions and honest abstention.")
app.mount("/assets", StaticFiles(directory=WEB_DIR), name="assets")


class DecisionRequest(BaseModel):
    municipality: str
    item: str
    attributes: dict[str, Any] = Field(default_factory=dict)


class CompareRequest(BaseModel):
    item: str
    attributes: dict[str, Any] = Field(default_factory=dict)


def _get_rules(slug: str) -> RuleSet:
    if slug not in RULESETS:
        raise HTTPException(status_code=404, detail=f"Unknown municipality: {slug}")
    return RULESETS[slug]


@app.get("/", include_in_schema=False)
def root() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/health")
def health() -> dict[str, Any]:
    available = CLASSIFIER.available
    return {
        "status": "ok",
        "rules_loaded": sorted(RULESETS),
        "classifier_available": available,
        "model_version": CLASSIFIER.model_version if available else None,
        "threshold": CLASSIFIER.tau if available else None,
        "classifier_always_abstains": available and CLASSIFIER.tau == 1.01,
        "classifier_note": None if available else f"{CLASSIFIER.load_error}; use manual item selection.",
    }


@app.get("/api/municipalities")
def municipalities() -> list[dict[str, str]]:
    return [{"slug": r.slug, "name": r.name, "country": r.data.get("country", ""), "scope": r.data.get("scope", "")} for _, r in sorted(RULESETS.items())]


@app.post("/api/decide")
def decision(request: DecisionRequest) -> dict[str, Any]:
    rules = _get_rules(request.municipality)
    try:
        return {"municipality": rules.slug, "name": rules.name, **decide(rules, request.item, request.attributes)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/compare")
def compare_cities(request: CompareRequest) -> list[dict[str, Any]]:
    try:
        return compare(RULESETS, request.item, request.attributes)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/classify")
@app.post("/api/predict", include_in_schema=False)
async def classify(file: UploadFile = File(...)) -> dict[str, Any]:
    """Classify a single image only if verified ONNX and calibration artifacts load."""
    if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(status_code=415, detail="Upload a JPEG, PNG or WebP image.")
    payload = await file.read(MAX_IMAGE_BYTES + 1)
    if len(payload) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Maximum image size is 6 MiB.")
    try:
        with Image.open(io.BytesIO(payload)) as image:
            image.verify()
        with Image.open(io.BytesIO(payload)) as image:
            if not CLASSIFIER.available:
                raise HTTPException(status_code=503, detail=f"Image classification unavailable: {CLASSIFIER.load_error}. Choose the item manually.")
            return CLASSIFIER.predict(image)
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(status_code=422, detail="The uploaded file is not a valid image.") from exc
    except ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
