"""Single source of truth for image preprocessing used by training and the API."""
from __future__ import annotations
import numpy as np
from PIL import Image, ImageOps

SIZE = 224
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def preprocess(img: Image.Image, size: int = SIZE) -> np.ndarray:
    """PIL image -> float32 array shaped (1, 3, size, size), ImageNet-normalised."""
    img = ImageOps.exif_transpose(img).convert("RGB").resize((size, size), Image.Resampling.BILINEAR)
    x = (np.asarray(img, dtype=np.float32) / 255.0 - MEAN) / STD
    return x.transpose(2, 0, 1)[None].astype(np.float32)
