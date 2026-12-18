"""Compare deployed local/API predictions on real CALIBRATION images, never the test."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from backend.app.classifier import OnnxClassifier
from backend.app.preprocess import preprocess
from ml.src.artifacts import read_labels, safe_photo_path, validate_benchmark
from ml.src.calibration import softmax


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts-dir', type=Path, default=ROOT / 'ml/artifacts')
    parser.add_argument('--labels-csv', type=Path, default=ROOT / 'benchmark/labels.csv')
    parser.add_argument('--photos-dir', type=Path, default=ROOT / 'benchmark/photos')
    parser.add_argument('--taxonomy', type=Path, default=ROOT / 'rules/taxonomy.yaml')
    parser.add_argument('--api-url', help='Optional running API base, e.g. http://127.0.0.1:8000')
    parser.add_argument('--limit', type=int, default=20)
    parser.add_argument('--atol', type=float, default=1e-6)
    args = parser.parse_args()
    if args.limit < 1 or not np.isfinite(args.atol) or args.atol <= 0:
        parser.error('limit and atol must be positive')
    try:
        labels = read_labels(args.artifacts_dir, args.taxonomy)
        classifier = OnnxClassifier(args.artifacts_dir, labels)
        if not classifier.available:
            raise ValueError(classifier.load_error)
        rows = [r for r in validate_benchmark(args.labels_csv, args.photos_dir, args.taxonomy) if r['split'] == 'calib'][:args.limit]
        if not rows:
            raise ValueError('No real human-labelled calibration photos')
        client = None
        if args.api_url:
            import httpx
            client = httpx.Client(base_url=args.api_url.rstrip('/'), timeout=60)
        try:
            for row in rows:
                path = safe_photo_path(args.photos_dir, row['photo_id'])
                with Image.open(path) as image:
                    local = classifier.predict(image)
                    logits = classifier.session.run(None, {classifier.session.get_inputs()[0].name: preprocess(image)})[0]
                probs = softmax(logits, classifier.temperature)[0]
                if not np.isclose(local['confidence'], probs.max(), atol=args.atol, rtol=0):
                    raise ValueError(f'Local adapter/preprocessing mismatch on {row["photo_id"]}')
                if client:
                    content_type = {'.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.webp':'image/webp'}[path.suffix.lower()]
                    with path.open('rb') as stream:
                        response = client.post('/api/predict', files={'file': (path.name, stream, content_type)})
                    response.raise_for_status()
                    remote = response.json()
                    if remote.get('item') != local['item'] or remote.get('status') != local['status'] or remote.get('model_version') != local['model_version'] or not np.isclose(remote['confidence'],local['confidence'],atol=args.atol,rtol=0):
                        raise ValueError(f'API/local prediction mismatch on {row["photo_id"]}')
        finally:
            if client:
                client.close()
        print(json.dumps({'status':'matched','n_real_calibration_photos':len(rows),'api_checked':bool(args.api_url),
                          'model_version':classifier.model_version,'note':'Parity check only, not final test accuracy'},indent=2))
        return 0
    except Exception as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
