"""End-to-end SOFTWARE fixtures in tmp_path, NOT a waste dataset or accuracy result."""
import csv
import json
from pathlib import Path
import shutil
import numpy as np
from PIL import Image
import pytest
from ml.src.artifacts import ROOT, freeze_manifest, sha256_file, verify_freeze, verify_logits_provenance
from ml.src.make_logits import generate_logits
from ml.src.pipeline import status
from ml.src.calibrate import run_calibration
from ml.src.evaluate import run_evaluation


def make_temporary_onnx_fixture(art):
    onnx = pytest.importorskip('onnx')
    from onnx import TensorProto, helper, numpy_helper
    from ml.src.artifacts import taxonomy_labels
    labels = taxonomy_labels()
    (art / 'labels.json').write_text(json.dumps(labels))
    logits = np.zeros((1,len(labels)),dtype=np.float32); logits[0,0] = 3.0
    node = helper.make_node('Constant', [], ['logits'], value=numpy_helper.from_array(logits))
    graph = helper.make_graph([node], 'temporary_software_fixture',
        [helper.make_tensor_value_info('input',TensorProto.FLOAT,['batch',3,224,224])],
        [helper.make_tensor_value_info('logits',TensorProto.FLOAT,[1,len(labels)])])
    model = helper.make_model(graph,opset_imports=[helper.make_opsetid('',17)],ir_version=9)
    onnx.save(model, str(art / 'model.onnx'))


def test_real_onnx_execution_provenance_freeze_and_one_shot_gate(tmp_path):
    # These hand-made colored squares and constant logits test code, not recognition.
    art = tmp_path / 'artifacts'; art.mkdir()
    make_temporary_onnx_fixture(art)
    rules = tmp_path / 'rules'; (rules / 'municipalities').mkdir(parents=True)
    shutil.copy2(ROOT / 'rules/taxonomy.yaml', rules / 'taxonomy.yaml')
    shutil.copy2(ROOT / 'rules/municipalities/rome.yaml', rules / 'municipalities/rome.yaml')
    photos = tmp_path / 'photos'; photos.mkdir()
    rows = []
    for index in range(6):
        name = f'fixture_{index}.png'
        Image.new('RGB',(16,12),(index*30,20,10)).save(photos / name)
        rows.append(dict(photo_id=name,object_id=f'fixture-object-{index}',split='calib' if index<4 else 'test',
                         item='paper',person='software-fixture',checked_by='software-review-fixture'))
    csv_path = tmp_path / 'labels.csv'
    with csv_path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    training_manifest=tmp_path/'training_manifest.json'
    training_manifest.write_text(json.dumps({'records':[{'object_id':'train_extra:object:other-training-object',
        'source_object_id':'other-training-object','sha256':'not-a-benchmark-photo','source_sha256':'other'}]}))
    result=generate_logits('calib',art,csv_path,photos,rules,training_manifest=training_manifest)
    assert result['n_photos']==4 and verify_logits_provenance(art,'calib')['split']=='calib'
    assert verify_logits_provenance(art,'calib')['training_manifest_sha256']==sha256_file(training_manifest)
    calibration=run_calibration(art,rules/'taxonomy.yaml',photos,'software-fixture-only')
    assert calibration['calibrated'] and calibration['tau']==1.01
    freeze_manifest(art,rules)
    with pytest.raises(ValueError,match='--open-test'):
        generate_logits('test',art,csv_path,photos,rules)
    assert not (art / 'eval/test_run.json').exists()
    result=generate_logits('test',art,csv_path,photos,rules,open_test=True)
    assert result['n_photos']==2 and verify_logits_provenance(art,'test')['split']=='test'
    with pytest.raises(ValueError):
        generate_logits('test',art,csv_path,photos,rules,open_test=True)
    assert json.loads((art/'eval/test_run.json').read_text())['status']=='complete'
    result=run_evaluation(art,rules,rules/'taxonomy.yaml',photos,n_boot=50,report_path=tmp_path/'EVAL.md')
    assert result['n_photos']==2 and result['selective_accuracy'] is None
    assert (tmp_path/'EVAL.md').is_file()
    for name in ('results.json','risk_coverage.png','reliability.png','confusion.png','failures.csv'):
        assert (art/'eval'/name).is_file()
    with pytest.raises((ValueError,RuntimeError,FileExistsError)):
        run_evaluation(art,rules,rules/'taxonomy.yaml',photos,n_boot=50)
    with pytest.raises(ValueError,match='already frozen'):
        freeze_manifest(art,rules)
    (art/'calibration.json').write_text('{}')
    with pytest.raises(ValueError,match='changed after freeze'):
        verify_freeze(art,rules)


def test_status_never_claims_metrics_for_empty_artifacts(tmp_path):
    report=status(tmp_path,tmp_path/'labels.csv')
    assert not any(report['artifacts'].values())
    assert not report['benchmark_labels_available']
