"""Deterministic SOFTWARE fixtures only; never benchmark or model-performance evidence."""
import csv
import json
from pathlib import Path
import numpy as np
from PIL import Image
import pytest
from backend.app.classifier import ModelUnavailable, OnnxClassifier
from ml.src.artifacts import (read_labels, safe_photo_path, sha256_file, taxonomy_labels,
                              validate_benchmark, verify_freeze)
from ml.src.strip_metadata import strip_metadata


def write_benchmark(root, rows):
    photos = root / "photos"
    photos.mkdir(exist_ok=True)
    for index, row in enumerate(rows):
        if not row['photo_id'].startswith('..'):
            Image.new('RGB', (8, 10), (index * 40, 10, 20)).save(photos / row['photo_id'])
    path = root / "labels.csv"
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    return path, photos


def row(name='a.png', object_id='one', split='calib', item='paper'):
    return dict(photo_id=name, object_id=object_id, split=split, item=item, checked_by='reviewer', person='collector')


def test_labels_must_preserve_taxonomy_order(tmp_path):
    labels = taxonomy_labels()
    (tmp_path / 'labels.json').write_text(json.dumps(labels))
    assert read_labels(tmp_path) == labels
    (tmp_path / 'labels.json').write_text(json.dumps(sorted(labels)))
    with pytest.raises(ValueError, match='taxonomy order'):
        read_labels(tmp_path)


def test_human_checked_benchmark_and_object_leakage(tmp_path):
    path, photos = write_benchmark(tmp_path, [row(), row('b.png', 'two', 'test')])
    assert len(validate_benchmark(path, photos)) == 2
    path, photos = write_benchmark(tmp_path, [row(), row('b.png', 'one', 'test')])
    with pytest.raises(ValueError, match='Object leakage'):
        validate_benchmark(path, photos)


def test_benchmark_rejects_self_check_and_duplicate_photos(tmp_path):
    invalid = row(); invalid['checked_by'] = invalid['person']
    path, photos = write_benchmark(tmp_path, [invalid])
    with pytest.raises(ValueError, match='Independent human'):
        validate_benchmark(path, photos)
    path, photos = write_benchmark(tmp_path, [row(), row('b.png', 'two')])
    (photos / 'b.png').write_bytes((photos / 'a.png').read_bytes())
    with pytest.raises(ValueError, match='Byte-identical'):
        validate_benchmark(path, photos)


@pytest.mark.parametrize('name', ['../a.jpg', '/a.jpg', 'a\\b.jpg', 'a.txt'])
def test_paths_do_not_escape_photos(tmp_path, name):
    with pytest.raises(ValueError):
        safe_photo_path(tmp_path, name)


def test_metadata_cleaning_keeps_original(tmp_path):
    source = tmp_path / 'source'; source.mkdir()
    exif = Image.Exif(); exif[270] = 'PRIVATE SOFTWARE FIXTURE'
    Image.new('RGB', (20, 10), 'red').save(source / 'a.jpg', exif=exif)
    before = sha256_file(source / 'a.jpg')
    output = tmp_path / 'clean'
    assert strip_metadata(source, output) == 1
    assert sha256_file(source / 'a.jpg') == before
    with Image.open(output / 'a.jpg') as clean:
        assert not clean.getexif()
    with pytest.raises(ValueError):
        strip_metadata(source, source)
    with pytest.raises(ValueError):
        strip_metadata(source, output)


class FakeSession:
    def __init__(self, output): self.output = output
    def get_inputs(self): return [type('Node', (), {'name':'input'})()]
    def get_outputs(self): return [type('Node', (), {'name':'logits'})()]
    def run(self, *args): return [self.output]


def test_classifier_rejects_nonfinite_logits(tmp_path):
    classifier = OnnxClassifier(tmp_path, ['paper','glass'])
    classifier.session = FakeSession(np.array([[np.nan, 0.0]]))
    classifier.load_error = None; classifier.labels = ['paper','glass']
    with pytest.raises(ModelUnavailable, match='non-finite'):
        classifier.predict(Image.new('RGB',(10,10)))


def test_classifier_top_predictions_and_abstention(tmp_path):
    classifier = OnnxClassifier(tmp_path, ['paper','glass'])
    classifier.session = FakeSession(np.array([[2.0, 0.0]]))
    classifier.load_error = None; classifier.labels = ['paper','glass']
    classifier.tau = 1.01
    result = classifier.predict(Image.new('RGB',(10,10)))
    assert result['item'] is None and result['abstain']
    assert result['predictions'][0]['item'] == 'paper'
    classifier.tau = 0.5
    assert classifier.predict(Image.new('RGB',(10,10)))['status'] == 'ok'
