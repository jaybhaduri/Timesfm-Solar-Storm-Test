# TimesFM Solar Storm Test — Results

> **Not pre-registered.** The protocol, thresholds and hashes were frozen locally in `freeze/freeze.json` before any forecast was generated, but were not deposited with an external registry.

**Verdict (TimesFM 3.0): FAIL**

Verdict rule (frozen): PASS if P1, P2 and P3 are all met on E4 and S3 is met; PARTIAL if exactly one of those two holds; FAIL otherwise.

E4 (May 2024) sample status: TimesFM 3.0 — possibly in-sample (event predates release; training cutoff unpublished); TimesFM 2.5 — possibly in-sample (event predates release; training cutoff unpublished).

## Primary criteria on E4 (May 2024 Gannon storm)

| Model | P1 shape share | P2 hours inside 5–95% band | Median abs. error (nT) | S1 half-recovery range (h) | S5 window-min range (nT) |
|---|---|---|---|---|---|
| TimesFM 3.0 | 27.1% | 100.0% | 72.9 | 11–169 | -1472 to -371 |
| TimesFM 2.5 | 3.4% | 99.4% | 223.9 | 12–169 | -1106 to -390 |
| Jump-diffusion | 0.6% | 0.0% | 361.9 | 169–169 | -720 to -410 |
| Analog bootstrap | 30.8% | 9.5% | 118.7 | 21–169 | -441 to -347 |

- P1 (≥ 20%): met
- P2 (≥ 80% of hours): met
- P3 (TimesFM 3.0 beats both baselines on P1 and P2): not met
- S1 (observed half-recovery hour 16 inside TimesFM 3.0 10–90% range): met
- S5 (observed window minimum -364 nT inside TimesFM 3.0 10–90% range of path minima): not met
- Match threshold τ for E4: 324.8 nT

## S3 robustness (E1–E3; TimesFM 3.0)

| Event | Sample status (3.0) | P1 | P2 | P3 | All met |
|---|---|---|---|---|---|
| E1 November 2003 storm (Gannons paper anchor event) | possibly in-sample (event predates release; training cutoff unpublished) | 87.0% | 100.0% | met | met |
| E2 February 2022 moderate storm (Gannons paper anchor event; Starlink losses) | possibly in-sample (event predates release; training cutoff unpublished) | 2.5% | 75.6% | not met | not met |
| E3 October 2024 storm (second-strongest storm of the 2024 mega-constellation era) | possibly in-sample (event predates release; training cutoff unpublished) | 48.4% | 100.0% | not met | not met |

S3 (≥ 2 of 3): not met

## All runs, all models (reported exactly as scored)

| Run | Model | τ (nT) | P1 | P2 | median abs. err (nT) | P1 met | P2 met | beats both baselines |
|---|---|---|---|---|---|---|---|---|
| E1 | TimesFM 3.0 | 310.6 | 87.0% | 100.0% | 19.8 | met | met | met |
| E1 | TimesFM 2.5 | 310.6 | 58.1% | 100.0% | 24.8 | met | met | not met |
| E1 | Jump-diffusion | 310.6 | 80.2% | 76.2% | 65.3 |  |  |  |
| E1 | Analog bootstrap | 310.6 | 85.4% | 82.7% | 50.4 |  |  |  |
| E2 | TimesFM 3.0 | 69.6 | 2.5% | 75.6% | 15.2 | not met | not met | not met |
| E2 | TimesFM 2.5 | 69.6 | 2.0% | 92.3% | 14.2 | not met | met | not met |
| E2 | Jump-diffusion | 69.6 | 5.8% | 71.4% | 16.8 |  |  |  |
| E2 | Analog bootstrap | 69.6 | 2.0% | 92.3% | 12.6 |  |  |  |
| E3 | TimesFM 3.0 | 271.2 | 48.4% | 100.0% | 76.7 | met | met | not met |
| E3 | TimesFM 2.5 | 271.2 | 6.9% | 100.0% | 92.2 | not met | met | not met |
| E3 | Jump-diffusion | 271.2 | 0.0% | 1.8% | 312.0 |  |  |  |
| E3 | Analog bootstrap | 271.2 | 81.9% | 82.7% | 60.8 |  |  |  |
| E4 | TimesFM 3.0 | 324.8 | 27.1% | 100.0% | 72.9 | met | met | not met |
| E4 | TimesFM 2.5 | 324.8 | 3.4% | 99.4% | 223.9 | not met | met | not met |
| E4 | Jump-diffusion | 324.8 | 0.6% | 0.0% | 361.9 |  |  |  |
| E4 | Analog bootstrap | 324.8 | 30.8% | 9.5% | 118.7 |  |  |  |
| E5 | TimesFM 3.0 | 198.0 | 47.0% | 100.0% | 12.4 | met | met | not met |
| E5 | TimesFM 2.5 | 198.0 | 23.7% | 100.0% | 16.7 | met | met | not met |
| E5 | Jump-diffusion | 198.0 | 15.8% | 10.7% | 77.9 |  |  |  |
| E5 | Analog bootstrap | 198.0 | 48.7% | 58.9% | 33.9 |  |  |  |
| E6 | TimesFM 3.0 | 186.4 | 6.1% | 92.3% | 17.8 | not met | met | met |
| E6 | TimesFM 2.5 | 186.4 | 0.4% | 95.8% | 41.7 | not met | met | not met |
| E6 | Jump-diffusion | 186.4 | 1.2% | 81.5% | 36.6 |  |  |  |
| E6 | Analog bootstrap | 186.4 | 4.1% | 83.3% | 21.0 |  |  |  |
| E4_onset_m6h | TimesFM 3.0 | 334.1 | 24.9% | 100.0% | 41.5 | met | met | met |
| E4_onset_m6h | TimesFM 2.5 | 334.1 | 20.6% | 100.0% | 81.0 | met | met | not met |
| E4_onset_m6h | Jump-diffusion | 334.1 | 0.6% | 1.8% | 328.9 |  |  |  |
| E4_onset_m6h | Analog bootstrap | 334.1 | 21.5% | 29.8% | 128.4 |  |  |  |
| E4_onset_p6h | TimesFM 3.0 | 244.7 | 26.8% | 100.0% | 57.7 | met | met | met |
| E4_onset_p6h | TimesFM 2.5 | 244.7 | 0.3% | 36.3% | 215.7 | not met | not met | not met |
| E4_onset_p6h | Jump-diffusion | 244.7 | 1.8% | 1.2% | 267.6 |  |  |  |
| E4_onset_p6h | Analog bootstrap | 244.7 | 7.2% | 2.4% | 108.2 |  |  |  |

E5 and E6 (after TimesFM 2.5's release) and the two E4 onset-shift runs are reported outside the verdict.

## Figures

![E1](figures/E1.png)
![E2](figures/E2.png)
![E3](figures/E3.png)
![E4](figures/E4.png)
![E5](figures/E5.png)
![E6](figures/E6.png)
![E4_onset_m6h](figures/E4_onset_m6h.png)
![E4_onset_p6h](figures/E4_onset_p6h.png)

## Limits

- One primary event decides the verdict; this is a first test, not proof.
- All storms before September 2025 are probably in both models' training data (training cutoffs are unpublished); E5 and E6 are the only post-release events (for 2.5).
- Recent Dst values (2024–2026) are provisional or real-time Kyoto Dst as carried in OMNI2 and can be revised.
- Hourly one-step ancestral sampling is not TimesFM's native multi-step forecast.
- Scoring was done by the authors with the frozen script; anyone can re-run it from the sealed outputs and the snapshot SHA-256.
