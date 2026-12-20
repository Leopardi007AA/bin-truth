# Final test evaluation

## Protocol

This report is generated from [results.json](../ml/artifacts/eval/results.json), not from invented or example results. The frozen final test contains 25 observed photos of 9 physical objects. Every object remains in a single split. The test was evaluated once after model, calibration and rules freeze.

Evaluation run: `336cb4f3c97b4a1ab4d49f9271476824`. Temperature and threshold were chosen on the separate held-out calibration split, never fitted on this test.

## Recognition, calibration and abstention

| Metric | Estimate | Object-clustered 95% CI |
| --- | ---: | --- |
| Top-1 accuracy | 0.240000 | [0.058824, 0.366711] |
| Macro F1 (all frozen classes) | 0.133333 | [0.018494, 0.175000] |
| ECE before scaling | 0.369661 | [0.288622, 0.499405] |
| ECE after scaling | 0.183396 | [0.138568, 0.278996] |
| NLL before scaling | 2.634599 | [1.652797, 4.387777] |
| NLL after scaling | 2.099393 | [1.684042, 2.755344] |
| Coverage | 0.000000 | [0.000000, 0.000000] |
| Selective accuracy | Not estimable | Not estimable |
| Confident-wrong rate (all photos) | 0.000000 | [0.000000, 0.000000] |

Temperature: **2.550033**; frozen threshold: **1.010000**. Answered photos: **0 / 25**; confidently wrong photos: **0**.

Intervals resample whole physical objects, retaining all correlated views. Selective accuracy uses a ratio bootstrap over all original objects, with a resampled answer denominator. Undefined values are null in JSON and shown as 'Not estimable'; empty confusion-matrix rows are not assigned a fabricated accuracy.

## Local bin decisions

The engine is used for predictions only. Ground truth is independently human-checked per-city bin/stream metadata. Material labels and the engine's own decisions never serve as bin truth. All attributes are human ground truth; errors in actual users' follow-up answers are not measured.

| City | Human bin labels | Forced right-bin rate | Deployed right-bin rate | Answered right-bin rate | Other-city baseline stream rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| cambridge | 0 | Not estimable | Not estimable | Not estimable | Not estimable |
| rieti | 0 | Not estimable | Not estimable | Not estimable | Not estimable |
| rome | 0 | Not estimable | Not estimable | Not estimable | Not estimable |

Forced right-bin predictions ignore vision abstention; deployed right-bin rate counts confident, resolved correct answers over all independently bin-labelled photos. The baseline uses a unique majority stream from other cities and abstains on ties. It requires separate human stream labels: unlike denominators must not be subtracted. Matched-denominator local-stream deltas and per-city intervals are in results.json.

## Figures and observed failures

- [reliability.png](../ml/artifacts/eval/reliability.png)
- [risk_coverage.png](../ml/artifacts/eval/risk_coverage.png)
- [confusion.png](../ml/artifacts/eval/confusion.png)
- [failures.csv](../ml/artifacts/eval/failures.csv)

The failure CSV contains wrong material predictions and abstentions. Its tags describe observed outcomes, not guessed causes. A human must review the actual private photos before attributing errors to lighting, background, ambiguity or domain shift.

## Limitations

This is a small object-clustered benchmark, not a certification of population accuracy. The declared calibration threshold target (0.950000; default 0.95) is empirical, not a 95% lower confidence bound. Results may shift with new objects, unseen packaging, backgrounds or cities. Municipal bin evaluation is unavailable when independent city-specific human truth is missing. Recognition/bin metrics do not establish a volunteer-study benefit; run the paired-study tool only on genuine observed pilot outcomes.
