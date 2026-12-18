# Role B handoff — 2026-12-18

## Delivery boundary

The ML software pipeline is implemented and tested. The team confirmed zero collected photos/videos during this task. No real training, calibration, final evaluation or volunteer study has been completed. This is a code delivery, not a completed scientific benchmark.

| Role B requirement | Delivered implementation | Evidence still required |
|---|---|---|
| Shared preprocessing | Existing backend preprocessing reused by validation, ONNX inference and API | Parity on actual collected photos and deployed API |
| Training data preparation | Video extraction, metadata removal, explicit mapping, hashed object-level train/validation split | Real objects, human labels and source/content permissions |
| Classifier training | EfficientNet-B0 / MobileNetV3, weighted sampling, checkpointing and validation | A real complete 12-class training run |
| ONNX model and ordered labels | Export checker and installation command; temporary software-only export tests | Actual trained `model.onnx` and taxonomy-ordered `labels.json` |
| Calibration and abstention | Temperature scaling, tied-threshold handling, empirical target and provenance checks | Held-out human calibration photos and actual `calibration.json` |
| Freeze and final test | Model/rules/preprocess hashes, explicit test opening and one-shot audits | Human agreement on freeze and one real final test |
| Evaluation and plots | Aggregate metrics/clustered intervals, bin evaluation against independent truth, figures and report generator | Real predictions; human-reviewed error causes |
| Model/dataset documents | Current state, method, source constraints and limitations documented | Actual source versions/counts, weights and measured results |
| Pilot study support | Volunteer-clustered paired bootstrap CLI | Genuine observed trials in both conditions |

## Commands and interfaces

Follow [the ML README](../ml/README.md) for the exact sequence. The preparation output is `manifest.json`, not a CSV. The classifier output order is taxonomy order, not alphabetical ImageFolder order. Existing image upload API is `/api/predict`; additions preserve its original `status,item,confidence,threshold,model_version` fields and expose top-three predictions, abstain and tau.

The model installation command deliberately does not create provisional calibration. Restart the API after installing verified artifacts. Before calibration is present, image classification remains unavailable and manual city-rule lookup remains usable.

## Team dependencies

D supplies independent human labels and the calibration/test split; every benchmark row needs `checked_by`. Optional independent municipality truth is recorded as `gt_bin_<city>,gt_stream_<city>,gt_checked_by_<city>`. Ground truth is never filled by the same rule engine that is being evaluated. If these city labels are absent, city accuracy/impact stays unmeasured.

C reviews serving behavior, endpoint naming, restart/deployment, image privacy and parity on actual calibration photos. A/D review source interpretations and dataset permissions. A uses only generated aggregate results for project claims and decides any reduction of the original collection plan.

## Safety and release checks

All raw photos, benchmark labels, logits, individual metadata, local runs and generated artifacts remain ignored by Git. Selectively publish reviewed trained artifacts and aggregate figures after an actual run. The Kaggle dataset cited in the plan has original-author content rights; its database license is not a blanket image reuse license. TACO's toolkit license is separate from photograph permissions.

Software tests use temporary synthetic fixtures to test behavior, including ONNX execution/export, invalid inputs, exact preprocessing, leakage checks, confidence ties, abstention, undefined values and freeze/one-shot enforcement. These checks are not classifier accuracy figures. Keep both ledgers and all experiment directories; do not delete them to retry or tune against the final test.
