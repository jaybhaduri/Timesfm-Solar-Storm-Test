# Forecasting a Gannon: Does a Time-Series Foundation Model Know a Superstorm When It Sees One?

**Jayabrata Bhaduri**
CapaCloud Corp (Defense.Codes)
Correspondence: ceo@capa.cloud

*Manuscript prepared for peer review. Status of the study: **not pre-registered**. Code, frozen protocol, sealed outputs and scores: https://github.com/jaybhaduri/Timesfm-Solar-Storm-Test (private at the time of writing; see Data and code availability).*

## Abstract

Time-series foundation models are now used zero-shot on many kinds of data, but it is unclear whether their forecast scenarios are useful for rare, extreme geophysical events. We test Google's TimesFM 3.0, with TimesFM 2.5 as a secondary arm, on hourly Dst, the ring-current index used to define geomagnetic storms. Given only the first 13 hours after the onset of a severe storm and 512 hours of context, each model generated 1,000 scenario paths for the following 168 hours (the recovery phase), using one-step ancestral sampling from the models' decile forecasts. We compared them with two simple baselines, a mean-reverting jump-diffusion and a historical-analog bootstrap. Scenarios were scored with a 0-dimensional persistence fingerprint (P1), coverage of the observed series by the 5–95% band (P2) and a comparison against both baselines (P3). The primary event was the May 2024 "Gannon" storm; three further storms tested robustness (S3), and two storms from 2025–2026, a sensitivity analysis and the 2.5 arm are reported separately. The protocol, thresholds and code were hashed before any forecast was generated, and 32 sealed outputs were verified against a manifest. The pre-specified verdict for TimesFM 3.0 is **FAIL**. On the primary event P1 (27.1%) and P2 (100%) were met, but P3 was not: the analog bootstrap matched the storm shape slightly more often (30.8%). The robustness criterion S3 was met on one of three events. A post-hoc diagnostic shows why P2 is easy to pass: on the primary event the TimesFM 3.0 band is on average about five times wider than the observed range and reaches about −2,000 nT, far below any recorded value. The median path tracks the storm; the tails are not physically admissible. The study was not pre-registered and most events are probably in the models' training data, so the result is a first, reproducible benchmark and not a general claim.

**Keywords:** geomagnetic storms; Dst index; time-series foundation models; TimesFM; probabilistic forecasting; scenario generation; persistent homology; reproducibility

![**Figure 1.** Study workflow. Each step produces a hashed artefact; the protocol, thresholds and criteria are fixed before any forecast exists.](figures/fig1_workflow.png)

## 1. Introduction

Severe geomagnetic storms degrade satellite operations. Enhanced thermospheric drag changes orbits within hours, sensing and correlation of tracks can fail, and satellite catalogues lose custody of objects (Hapgood, 2009; Burke, 2018; Boteler, 2019). The February 2022 storm, only moderate in Dst terms (minimum about −66 nT), caused the loss of 38 of 49 newly launched Starlink satellites (Fang et al., 2022; Gopalswamy et al., 2023). The May 2024 storm ("Gannon") reached G5 and was the first severe storm of the commercial mega-constellation era (Hayakawa et al., 2025; Parker and Linares, 2024).

The observed record of such storms is short. Planning for them therefore needs scenario ensembles: many physically plausible storm time series, not a single forecast. A recent research programme proposes to generate such ensembles with a physics-gated, topology-aware generative model and to turn them into distributions of catalogue-custody outcomes (the "A Thousand Gannons" working paper and its companion outline; Yusuf, Takahashi and Bhaduri, 2026a). Any such generator should be compared with an off-the-shelf alternative that requires no training: a pretrained time-series foundation model.

TimesFM is a decoder-only foundation model for forecasting (Das et al., 2024). It returns a point forecast and quantiles, not sample paths. We ask a narrow question about it. **Given the first 12 hours after the onset of a severe storm, do scenario sets drawn from TimesFM cover how Dst unfolds over the next seven days, better than two standard baselines?** We do not test the generative model of the programme above, and we do not test any catalogue effect: those need Space-Track element-set histories, which are licensed and not redistributable, so this study covers the storm side only.

We make four contributions. (i) A frozen, hash-sealed protocol and a fully scripted pipeline for scoring scenario sets on storm time series. (ii) A pre-specified test of TimesFM 3.0 and 2.5 on seven storms from 1989 to 2026, with two baselines. (iii) A transparent report of every metric, pass or fail, including a negative verdict. (iv) A post-hoc diagnostic showing that a band-coverage criterion can be passed by bands that are physically implausibly wide, which is relevant to anyone using such criteria to evaluate foundation-model scenarios.

## 2. Background and related work

**The Dst index.** Dst is an hourly measure of the ring current, computed from low-latitude magnetometers (Sugiura, 1964; World Data Center for Geomagnetism, Kyoto). Storms are conventionally graded by their minimum Dst; values below −100 nT define intense storms (Gonzalez et al., 1994). The largest value in the hourly record is about −589 nT (March 1989). Dst has a fast main phase (hours) and a slower recovery (days), and its recovery is not a simple exponential: ring-current decay depends on the injection history (Burton et al., 1975; O'Brien and McPherron, 2000).

**Foundation models for time series.** Pretrained models such as TimesFM (Das et al., 2024), Chronos (Ansari et al., 2024) and Moirai (Woo et al., 2024) forecast new series without task-specific training. Their training corpora are broad and, for the Google models used here, the training cutoff is not published. Evaluations on public geophysical series therefore carry a contamination risk that we address in Section 3.4.

**Topological summaries of shape.** Persistent homology summarises the peaks and troughs of a series in a persistence diagram (Edelsbrunner et al., 2002), and the diagrams are stable under small perturbations of the series (Cohen-Steiner et al., 2007). The programme described in the introduction uses such fingerprints to describe storm "shape". We use a 0-dimensional version as a criterion that is sensitive to the shape of the recovery and not only to the level of the series.

**Pre-registration and scoring.** Pre-registration separates confirmatory from exploratory analyses (Nosek et al., 2018). This study was not pre-registered with an external registry; we compensate in part with local hashing and sealed outputs (Section 3.6) and we say plainly where the design could have been influenced by what the author knew. Proper scoring rules for probabilistic forecasts exist (Gneiting and Raftery, 2007); the frozen criteria here are not proper scoring rules, a limitation we return to in the Discussion.

## 3. Data and methods

### 3.1 Dataset

The source documents describe a two-part study: a catalogue side (custody proxies built from Space-Track element sets) and a storm side (hourly Dst, with Kp and solar-wind drivers as companions). The storm series on which the storm-side fingerprint is built is hourly Dst. We therefore use hourly Dst as carried in the NASA SPDF OMNI2 low-resolution files (`omni2_YYYY.dat`, word 41, "DST Index, nT, from Kyoto"), 1963–2026 (King and Papitashvili, 2005). OMNI2 is public and needs no login. Values for recent years are provisional or real-time Kyoto values and may be revised. OMNI2 gives the May 2024 minimum as −406 nT; the Gannons paper quotes −412 nT, a different Kyoto release.

The data were downloaded once on 2026-12-17 and parsed to a CSV whose SHA-256 is recorded (`477a4730…19a96c`). The file has 388 missing hours (fill value 99999). None lies inside any window used, and no value was imputed or interpolated; the freeze step aborts if any hour a run needs is missing.

### 3.2 Events and windows

For each storm the onset is derived by a fixed rule, not typed in: the first hour of the contiguous run of Dst ≤ −50 nT that contains the hour of minimum Dst. A run has **13 conditioning hours** (onset to onset + 12 h), a **168-hour forecast window** immediately after, and **512 hours of context** before the end of conditioning. A 504-hour pre-onset window supplies a noise estimate and the fit period for one baseline.

**Table 1.** Events. Min Dst is from OMNI2.

| ID | Storm (UTC, minimum hour) | Min Dst (nT) | Role |
|---|---|---|---|
| E0 | 14 Mar 1989 01:00 | −589 | Calibration of the match threshold only; never forecast |
| E1 | 20 Nov 2003 20:00 | −422 | Robustness (S3) |
| E2 | 3 Feb 2022 10:00 | −66 | Robustness (S3) |
| E3 | 11 Oct 2024 01:00 | −333 | Robustness (S3) |
| **E4** | **11 May 2024 02:00** | **−406** | **Primary ("Gannon")** |
| E5 | 12 Nov 2025 04:00 | −217 | Post-release, outside the verdict |
| E6 | 20 Jan 2026 16:00 | −236 | Post-release, outside the verdict |
| E4 ±6 h | E4 onset shifted by −6 h and +6 h | | Sensitivity, outside the verdict |

![**Figure 2.** The six forecast events. Black: hourly Dst from OMNI2, from 48 h before onset to the end of the forecast window. Blue band: the 13 conditioning hours the models see. Grey: the 168 scored forecast hours. Red dot: storm minimum. Panels have different y-axes.](figures/fig2_events.png)

The events were chosen before generation: E1 and E2 are anchor events named in the source paper, E3 is the second-strongest storm of the 2024 mega-constellation era, and E5 and E6 are the two storms with minimum Dst ≤ −200 nT after the release of TimesFM 2.5. The author had looked at the list of Dst ≤ −100 nT storms in the snapshot (not at any forecast) when choosing, so the choice is **not blind**.

### 3.3 Models and scenario generation

We ran TimesFM 3.0 (`google/timesfm-3.0-pytorch`, code tag v3.0.0, tagged 2026-08-28) and TimesFM 2.5 (`google/timesfm-2.5-200m-pytorch`, released 2025-09-15), univariate, with identical inputs. The Dst series is signed, so positivity corrections were switched off (`make_positive=false` for 3.0; `infer_is_positive=false` and `force_flip_invariance=false` for 2.5). Context was 512 hours. The GPU batch size (`per_core_batch_size`) was 64 for both models; 256 ran out of memory on the 8 GB card. Model revisions and weight hashes are recorded in the freeze file.

TimesFM returns deciles, not paths. We draw paths by **one-step ancestral sampling**: forecast the next hour's deciles from the current context, draw u ~ U(0,1), invert the piecewise-linear quantile function (end segments extrapolated linearly), append the draw to that path's context, and repeat for 168 hours. We generate 1,000 paths per run and apply no clipping, because Dst is signed. Seeds derive from a base seed and a hash of the run and model. This sampler is a design choice, not TimesFM's native multi-step forecast, and it matters for the results (Section 6).

### 3.4 Baselines and sample status

1. **Mean-reverting jump-diffusion** on Dst in nT: Ornstein–Uhlenbeck drift, Gaussian diffusion and compound-Poisson Gaussian jumps (jumps are residuals beyond 4 × 1.4826 × MAD), fitted to the last 504 hours and started at the last conditioning value.
2. **Historical-analog block bootstrap**, using 1963–1999 only: take the 200 start hours whose Dst level and 12-hour change are closest to the current ones (scaled by 20 nT), draw 1,000 of them with replacement, and return the following 168 hours of each, shifted by the level offset.

**Sample status.** Neither Google model publishes a training cutoff. Every event except E5 and E6 predates both models and is probably in-sample for both, because the Dst record is public and widely mirrored. E5 and E6 postdate TimesFM 2.5's release and are out-of-sample for it, but predate TimesFM 3.0's tag and are possibly in-sample for it. A PASS on E4 would therefore not have shown generalisation to unseen storms.

### 3.5 Scoring

**Fingerprint.** For each 168-hour window we take a 6-hour trailing mean, keep absolute nT (not normalised, so severity stays in the fingerprint), and compute 0-dimensional persistence diagrams of the sublevel (troughs) and superlevel (peaks) filtrations, dropping features with persistence below 15 nT. The distance between two series is the 1-Wasserstein distance (L∞ ground metric) summed over the two diagrams.

**Match threshold.** From the calibration event only (E0, no model), ρ = 0.5 × d(E0 storm window, E0 pre-event window) / range(E0 storm window) = 0.5 × 841.1 / 436.8 = 0.963. For a run, τ_relative = ρ × range(observed window), and the threshold is τ = max(τ_relative, noise floor), where the noise floor is the 90th percentile of the distance between the observed window and 500 replicates (its trend plus residuals resampled from the run's own 504 pre-event hours). In every run τ_relative exceeded the noise floor, so the threshold is set by the relative scale. A path "matches" if its distance to the observed window is at most τ; the threshold is generous and was not tuned.

**Table 2.** Frozen match thresholds τ (nT).

| Run | E1 | E2 | E3 | E4 | E5 | E6 | E4 −6 h | E4 +6 h |
|---|---|---|---|---|---|---|---|---|
| τ (nT) | 310.6 | 69.6 | 271.2 | 324.8 | 198.0 | 186.4 | 334.1 | 244.7 |

**Criteria (fixed at the freeze).**

- **P1 (primary).** At least 20% of the 1,000 TimesFM 3.0 paths match, on E4.
- **P2 (primary).** At least 80% of the 168 observed hours fall inside TimesFM 3.0's 5th–95th percentile band, on E4.
- **P3 (primary).** TimesFM 3.0 is strictly higher than both baselines on both P1 and P2, on E4.
- **S1 (secondary).** The observed half-recovery hour lies inside the 10–90% range of the TimesFM 3.0 paths.
- **S3 (secondary).** P1–P3 all met on at least 2 of E1, E2, E3.
- **S5 (reported only).** The observed window minimum lies inside the 10–90% range of path minima.

**Verdict (TimesFM 3.0).** PASS if P1, P2 and P3 are met on E4 and S3 is met; PARTIAL if exactly one of those two conditions holds; FAIL otherwise. E5, E6, the sensitivity runs and the whole TimesFM 2.5 arm are reported but do not affect the verdict.

### 3.6 Integrity controls

The order of operations was: snapshot, **freeze** (derive onsets, calibrate thresholds, and hash the data, the method files and the model weights into `freeze/freeze.json`), **generate**, **score**. The code refuses to generate or score if any method file, the snapshot or the model weights differ from the freeze. Every scenario file is hashed into `outputs/MANIFEST.sha256` as it is written, files are never regenerated, and scoring refuses to run if any file changed. The scoring script is frozen, so anyone can re-run it. The freeze is local: it was not deposited with an external registry, so the hashes show that nothing changed after the freeze but cannot show that the design preceded the author's knowledge of the data. In particular the author knew the general shape of the May 2024 storm when choosing the design.

### 3.7 Computing environment

All forecasts were generated on one NVIDIA GeForce RTX 4060 Laptop GPU (8 GB), Python 3.12.3, PyTorch 2.15.0+cu132, timesfm 3.0.0, NumPy 2.5.5, pandas 3.1.2 and SciPy 1.18.1. Generation ran from 07:43:51 to 11:14:24 UTC on 2026-12-17 (3 h 30 min): about 20 minutes per event for TimesFM 3.0 and about 6 minutes for TimesFM 2.5; the baselines took a fraction of a second.

## 4. Results

### 4.1 The pre-specified verdict is FAIL

**Table 3.** Primary event E4 (May 2024), all models, all primary criteria. Median absolute error is between the median path and the observed series.

| Model | P1 shape share | P2 hours in band | Median abs. error (nT) | S1 half-recovery range (h) | S5 path-minimum range (nT) |
|---|---|---|---|---|---|
| **TimesFM 3.0** | **27.1%** | **100.0%** | **72.9** | 11–169 | −1472 to −371 |
| TimesFM 2.5 | 3.4% | 99.4% | 223.9 | 12–169 | −1106 to −390 |
| Jump-diffusion | 0.6% | 0.0% | 361.9 | 169–169 | −720 to −410 |
| Analog bootstrap | 30.8% | 9.5% | 118.7 | 21–169 | −441 to −347 |

On E4 (τ = 324.8 nT), P1 was met (27.1% ≥ 20%) and P2 was met (100% ≥ 80%). **P3 was not met:** the analog bootstrap had a higher P1 (30.8% vs 27.1%), although TimesFM 3.0 was far ahead on P2 (100% vs 9.5%). S1 was met (the observed half-recovery hour, 16, is inside the TimesFM 3.0 range). S5 was not met: the observed window minimum (−364 nT) is slightly shallower than the 90th percentile of the TimesFM 3.0 path minima (−371 nT), so almost all paths dip deeper than what happened.

![**Figure 3.** The verdict logic. Primary event E4 fails P3 by a narrow margin on P1, and S3 is met on only one of three robustness events; both conditions fail, so the pre-specified verdict is FAIL.](figures/fig3_verdict_logic.png)

**Table 4.** Robustness events (S3), TimesFM 3.0.

| Event | P1 | P2 | P3 | All met |
|---|---|---|---|---|
| E1 Nov 2003 | 87.0% | 100.0% | met | **met** |
| E2 Feb 2022 | 2.5% | 75.6% | not met | not met |
| E3 Oct 2024 | 48.4% | 100.0% | not met | not met |

S3 requires at least 2 of 3 and was met on 1. Under the frozen verdict rule neither condition (E4 primary criteria; S3) holds, so the verdict is **FAIL**.

### 4.2 The full picture: every run, every model

![**Figure 4.** E4 (May 2024) scenario fans. Top row: full range of the 5–95% band. Bottom row: zoom on the observed range. Black: observed Dst. Coloured line: median path. Shaded: 5th–95th percentile band. The TimesFM 3.0 median follows the storm, but its band falls to about −2,000 nT.](figures/fig4_E4_fans.png)

![**Figure 5.** P1 (left) and P2 (right) for every run and model. Dashed lines are the primary-criterion thresholds, which apply to TimesFM 3.0 on E4 only; they are shown for orientation on other runs. The full table is in Appendix A.](figures/fig5_P1_P2_by_run.png)

Several patterns hold across runs (Appendix A, Figure 5). TimesFM 3.0 has a higher P1 than TimesFM 2.5 on every run (only narrowly on E2, 2.5% vs 2.0%). On the severe storms E1, E3, E4 and E5 it reaches P1 of 27–87%, against a median absolute error of 12–77 nT. It does worst on E2 (−66 nT, the moderate storm) and E6 (P1 6.1%). The analog bootstrap, which uses the historical record up to 1999, is a strong baseline for shape: it beats TimesFM 3.0 on P1 on E3 (81.9% vs 48.4%), E4 (30.8% vs 27.1%) and, marginally, E5 (48.7% vs 47.0%); TimesFM 3.0 is ahead on E1 (87.0% vs 85.4%). The jump-diffusion baseline fails on every severe storm because it mean-reverts from the last conditioning value and cannot reproduce a recovery that starts from −400 nT.

**Out-of-verdict runs.** On the two post-release storms TimesFM 3.0 has P1 of 47.0% (E5, met) and 6.1% (E6, not met), and beats both baselines on P1 and P2 on E6 but not on E5. TimesFM 2.5, which has not seen E5 or E6 in training, has P1 of 23.7% and 0.4% respectively. Two storms are too few to say anything decisive about generalisation. When the E4 onset is shifted by −6 h and +6 h, TimesFM 3.0 meets P1 and P2 (24.9% and 26.8% shape share, 100% band coverage) **and beats both baselines**, so P3 would have been met on both. **The P3 outcome therefore depends on the onset convention.** The frozen rule was not changed and the verdict stands.

**Uncertainty.** The shape shares are estimated from 1,000 paths, so their Monte Carlo standard error is about 1.4 percentage points at 27% and 1.5 at 31%. The 3.7-point P1 gap on E4 that decided P3 is about 1.8 standard errors of the difference. This captures sampling noise in the paths only. It does not capture event-to-event variability: the primary result rests on a single storm.

## 5. Post-hoc diagnostic: how wide are the bands?

*This section was not part of the frozen protocol. It was written after the results were seen, reads only the sealed outputs and the snapshot, and does not affect the verdict. Code: `analysis/posthoc_band_width.py`.*

P2 (share of observed hours inside the 5–95% band) rewards wide bands: a band that covers everything scores 100%. Figure 4 suggests that TimesFM 3.0's E4 band is very wide, so we computed, for each run and model, the mean 5–95% band width divided by the range of the observed window (Figure 6, Table 5).

![**Figure 6.** Post-hoc: mean 5–95% band width as a multiple of the observed window range (log scale). The dashed line is a band exactly as wide as the real window's range. TimesFM 3.0 is about 5× wide on E4 and about 9.5× wide on the −6 h shifted run.](figures/fig6_band_width.png)

**Table 5.** Mean 5–95% band width divided by observed window range (×).

| Run | TimesFM 3.0 | TimesFM 2.5 | Jump-diffusion | Analog bootstrap |
|---|---|---|---|---|
| E1 | 1.17 | 1.72 | 0.71 | 0.54 |
| E2 | 0.58 | 0.88 | 0.58 | 0.85 |
| E3 | 1.37 | 3.33 | 0.94 | 0.50 |
| **E4** | **4.99** | 1.99 | 0.93 | 0.44 |
| E5 | 1.60 | 1.01 | 0.76 | 0.50 |
| E6 | 0.99 | 1.14 | 0.42 | 0.40 |
| E4 −6 h | 9.51 | 1.46 | 0.80 | 0.48 |
| E4 +6 h | 2.14 | 1.91 | 1.22 | 0.41 |

On E4 the mean TimesFM 3.0 band is 1,710 nT wide against an observed range of 343 nT, and its 5th percentile reaches about −2,000 nT at the end of the window (Figure 4). The most negative hourly Dst in the record is about −589 nT, so these tails are not physically admissible. The TimesFM 3.0 **median**, however, is close to the observation (mean bias −72 nT, median absolute error 73 nT), and less biased than TimesFM 2.5 on E4 (bias −224 nT). The two baselines have narrow bands that are systematically too low: the observed series lies above the jump-diffusion band for 100% of E4 hours and above the analog-bootstrap band for 90%.

In short, P2 = 100% on E4 is not evidence of sharp forecasts. It reflects a band wide enough to contain any plausible outcome, and several implausible ones.

## 6. Discussion

**What the result does and does not say.** Under the frozen rules, zero-shot TimesFM 3.0 does not clear the bar: it matches the storm shape on E4 (P1 27.1%) and covers the observed series (P2 100%), but a simple historical-analog bootstrap matches the shape slightly better, and the model fails on two of the three robustness events. Because the criteria were fixed in advance, this is a negative result in the sense the protocol defines, and we report it as one. We do not claim that TimesFM is "bad" at storms. The median forecasts are usable summaries of recovery on the severe events, and the P3 outcome flips under a ±6 h change in the onset convention.

**Why wide tails?** The following explanations are hypotheses we did not test. (i) The sampler compounds one-step uncertainty: each hour draws from a distribution that is wide for a signed, heavy-tailed series, and the draw feeds back into the context, so variance can accumulate over 168 steps. (ii) The sampler extrapolates linearly beyond the outermost deciles, which can place paths at unphysical values when the lower tail is long. (iii) The model has no notion that Dst has a floor set by solar-wind forcing and ring-current physics. TimesFM 2.5 produced tighter bands than 3.0 on E4 (2.0× vs 5.0×) but a worse median (bias −224 nT), so band width and median quality do not move together. Testing these hypotheses (for example with native multi-step quantile forecasts, a tail truncation at the historical minimum, or temporally correlated sampling) is a natural follow-up.

**Implications for scenario generation.** If a foundation model is used as a source of storm scenarios, raw ancestral samples will include physically impossible tails unless gated. This is consistent with the motivation for physics-gated generators in the programme that prompted this work, but this study does not test such a generator, and it does not show that a gated generator would do better.

**Implications for evaluation.** Band-coverage criteria such as P2 should be paired with a width or sharpness measure; otherwise a model can pass by being uninformative. A proper scoring rule (for instance the continuous ranked probability score or an interval score; Gneiting and Raftery, 2007) would penalise width and reward calibration together. The shape-match criterion P1 is intentionally generous (threshold about 0.96 of the window range) and the 20% pass line is a judgment call; both choices are visible, fixed and documented, but neither is validated against an independent standard.

## 7. Limitations

1. **One primary event.** The verdict rests mainly on E4. The three robustness events and the other runs are consistent with it but are few.
2. **Not pre-registered and not blind.** The freeze is local; the author knew the general shape of the May 2024 storm and looked at the list of storms (not forecasts) before choosing events. The criteria, thresholds and pass lines were set by the author.
3. **Probable training contamination.** Events E1–E4 are probably in both models' training data; training cutoffs are unpublished. A PASS would not have shown generalisation; the FAIL is not explained by unseen data.
4. **Self-scoring.** The author ran and scored the study. The scoring script is frozen and the sealed outputs can be re-scored by anyone.
5. **Provisional data.** Recent Dst values (2024–2026) are provisional or real-time and may be revised. OMNI2 gives −406 nT for May 2024; the source paper quotes −412 nT.
6. **Sampler and baselines.** One-step ancestral sampling is not TimesFM's native multi-step forecast. The baselines are univariate and simple; no solar-wind-driven Dst model (Burton et al., 1975; O'Brien and McPherron, 2000) is included, because that would use exogenous inputs the foundation models do not get.
7. **Storm side only.** No satellite-catalogue quantity is modelled or tested.
8. **Infrastructure incident.** The first GPU server was lost mid-run and its disk was wiped; that partial run was never scored. The study was re-frozen on a new server before any forecast existed, with identical code hash and thresholds (Appendix B).

## 8. Conclusions

Zero-shot TimesFM 3.0 recovers the central shape of the recovery phase after severe geomagnetic storms reasonably well, but under a pre-specified rule it does not beat a simple historical-analog bootstrap on the primary event and is not robust across the three comparison storms, so the verdict is FAIL. Its scenario bands are wide enough to pass a coverage test by construction, with tails that reach values never observed. The practical lessons are to pair coverage with sharpness, to gate or truncate foundation-model scenarios with physical limits, and to report the full set of metrics, including the failures. All code, frozen hashes, sealed outputs and scores are available so that the result can be checked, re-scored and challenged.

## Data and code availability

All code, the frozen protocol (`config/protocol.toml`, `PROTOCOL.md`), the freeze record (`freeze/freeze.json`, `freeze/thresholds.json`), the 32 sealed scenario files with `MANIFEST.sha256`, `scores.json`, `REPORT.md`, the figures and the post-hoc scripts are in the repository https://github.com/jaybhaduri/Timesfm-Solar-Storm-Test (commits: freeze `7d82938`, sealed outputs `06a483f`, deviations note `5130bd4`). Code is Apache-2.0. TimesFM 3.0 weights are not redistributed and remain under Google's `timesfm-non-commercial-license-v1.0`; TimesFM 2.5 is Apache-2.0. The OMNI2 CSV snapshot (13 MB) is not committed; its SHA-256 (`477a4730dd6a301f1728b2a5cfb54a993313911364c517f7458a2e966819a96c`) is. It can be rebuilt with `python -m storm snapshot` from the public NASA SPDF files, although later revisions of recent values may change the hash. [Author to confirm before submission: the repository is private at the time of writing; make it public and archive a tagged release with a DOI (for example on Zenodo) at submission.]

## Declarations

**AI assistance.** The analysis pipeline, scripts and drafts of this manuscript were produced with Claude Code (Anthropic). The author reviewed the design, the results and the text. [Author to confirm wording against the target journal's AI policy.]

**Competing interests.** The author is affiliated with CapaCloud Corp (Defense.Codes), which provided the compute. [Author to confirm: funding, other interests, and that no relationship with the model vendors exists.]

**Acknowledgements.** Hourly Dst is from the World Data Center for Geomagnetism, Kyoto, as distributed in NASA/GSFC SPDF OMNI2. The study design draws on the "A Thousand Gannons" working paper and its outline from the PHINN collaboration. [Author to confirm acknowledgement of collaborators.]

## References

Ansari, A. F. et al. (2024). Chronos: Learning the language of time series. *Transactions on Machine Learning Research*.

Boteler, D. H. (2019). A twenty-first century view of the March 1989 magnetic storm. *Space Weather*, 17, 1427–1441.

Burke, W. J. (2018). Thermospheric dynamics during the March 1989 magnetic storm. *Sun and Geosphere*, 13(2), 163–168.

Burton, R. K., McPherron, R. L. and Russell, C. T. (1975). An empirical relationship between interplanetary conditions and Dst. *Journal of Geophysical Research*, 80(31), 4204–4214.

Cohen-Steiner, D., Edelsbrunner, H. and Harer, J. (2007). Stability of persistence diagrams. *Discrete and Computational Geometry*, 37(1), 103–120.

Das, A., Kong, W., Sen, R. and Zhou, Y. (2024). A decoder-only foundation model for time-series forecasting. *Proceedings of the 41st International Conference on Machine Learning* (PMLR 235).

Edelsbrunner, H., Letscher, D. and Zomorodian, A. (2002). Topological persistence and simplification. *Discrete and Computational Geometry*, 28, 511–533.

Fang, T.-W. et al. (2022). Space weather environment during the SpaceX Starlink satellite loss in February 2022. *Space Weather*, 20, e2022SW003193.

Gneiting, T. and Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *Journal of the American Statistical Association*, 102, 359–378.

Gonzalez, W. D. et al. (1994). What is a geomagnetic storm? *Journal of Geophysical Research*, 99(A4), 5771–5792.

Gopalswamy, N., Xie, H., Yashiro, S. and Akiyama, S. (2023). The solar cause of the 2022 February 3 geomagnetic storm that led to the demise of the Starlink satellites. arXiv:2303.02330.

Hapgood, M. (2009). Scientific understanding and the risk from extreme space weather. arXiv:0908.4349.

Hayakawa, H. et al. (2025). The solar and geomagnetic storms in May 2024: a flash data report. *The Astrophysical Journal*, 979, 49.

King, J. H. and Papitashvili, N. E. (2005). Solar wind spatial scales in and comparisons of hourly Wind and ACE plasma and magnetic field data. *Journal of Geophysical Research*, 110, A02104.

Nosek, B. A., Ebersole, C. R., DeHaven, A. C. and Mellor, D. T. (2018). The preregistration revolution. *Proceedings of the National Academy of Sciences*, 115(11), 2600–2606.

O'Brien, T. P. and McPherron, R. L. (2000). An empirical phase space analysis of ring current dynamics: solar wind control of injection and decay. *Journal of Geophysical Research*, 105(A4), 7707–7719.

Parker, W. E. and Linares, R. (2024). Satellite drag analysis during the May 2024 Gannon geomagnetic storm. *Journal of Spacecraft and Rockets*. arXiv:2406.08617.

Sugiura, M. (1964). Hourly values of equatorial Dst for the IGY. *Annals of the International Geophysical Year*, 35, 9–45.

Woo, G. et al. (2024). Unified training of universal time series forecasting transformers. *Proceedings of the 41st International Conference on Machine Learning* (PMLR 235).

World Data Center for Geomagnetism, Kyoto. Dst index. https://wdc.kugi.kyoto-u.ac.jp/dstdir/

Yusuf, E., Takahashi, R. and Bhaduri, J. (2026a). PHINN: Persistent Homology Inspired Neural Network for rare-event time series generation. arXiv:2606.15452.

*A Thousand Gannons: Physics-Gated Topological Synthesis of Severe Geomagnetic Storms and Their Consequences for Satellite Catalogue Custody* and *Outline: Catalogue and Custody Effects of a Major Space Weather Event* (working documents, PHINN collaboration, 2026; unpublished).

## Appendix A. All runs, all models (reported exactly as scored)

P1 = share of 1,000 paths with fingerprint distance ≤ τ; P2 = share of the 168 observed hours inside the 5–95% band; error = median absolute error of the median path (nT). "Beats both" = strictly higher than both baselines on P1 and P2 (shown for the two TimesFM arms only).

| Run | Model | τ (nT) | P1 | P2 | Error (nT) | P1 met | P2 met | Beats both |
|---|---|---|---|---|---|---|---|---|
| E1 | TimesFM 3.0 | 310.6 | 87.0% | 100.0% | 19.8 | met | met | met |
| E1 | TimesFM 2.5 | 310.6 | 58.1% | 100.0% | 24.8 | met | met | not met |
| E1 | Jump-diffusion | 310.6 | 80.2% | 76.2% | 65.3 | | | |
| E1 | Analog bootstrap | 310.6 | 85.4% | 82.7% | 50.4 | | | |
| E2 | TimesFM 3.0 | 69.6 | 2.5% | 75.6% | 15.2 | not met | not met | not met |
| E2 | TimesFM 2.5 | 69.6 | 2.0% | 92.3% | 14.2 | not met | met | not met |
| E2 | Jump-diffusion | 69.6 | 5.8% | 71.4% | 16.8 | | | |
| E2 | Analog bootstrap | 69.6 | 2.0% | 92.3% | 12.6 | | | |
| E3 | TimesFM 3.0 | 271.2 | 48.4% | 100.0% | 76.7 | met | met | not met |
| E3 | TimesFM 2.5 | 271.2 | 6.9% | 100.0% | 92.2 | not met | met | not met |
| E3 | Jump-diffusion | 271.2 | 0.0% | 1.8% | 312.0 | | | |
| E3 | Analog bootstrap | 271.2 | 81.9% | 82.7% | 60.8 | | | |
| E4 | TimesFM 3.0 | 324.8 | 27.1% | 100.0% | 72.9 | met | met | not met |
| E4 | TimesFM 2.5 | 324.8 | 3.4% | 99.4% | 223.9 | not met | met | not met |
| E4 | Jump-diffusion | 324.8 | 0.6% | 0.0% | 361.9 | | | |
| E4 | Analog bootstrap | 324.8 | 30.8% | 9.5% | 118.7 | | | |
| E5 | TimesFM 3.0 | 198.0 | 47.0% | 100.0% | 12.4 | met | met | not met |
| E5 | TimesFM 2.5 | 198.0 | 23.7% | 100.0% | 16.7 | met | met | not met |
| E5 | Jump-diffusion | 198.0 | 15.8% | 10.7% | 77.9 | | | |
| E5 | Analog bootstrap | 198.0 | 48.7% | 58.9% | 33.9 | | | |
| E6 | TimesFM 3.0 | 186.4 | 6.1% | 92.3% | 17.8 | not met | met | met |
| E6 | TimesFM 2.5 | 186.4 | 0.4% | 95.8% | 41.7 | not met | met | not met |
| E6 | Jump-diffusion | 186.4 | 1.2% | 81.5% | 36.6 | | | |
| E6 | Analog bootstrap | 186.4 | 4.1% | 83.3% | 21.0 | | | |
| E4 −6 h | TimesFM 3.0 | 334.1 | 24.9% | 100.0% | 41.5 | met | met | met |
| E4 −6 h | TimesFM 2.5 | 334.1 | 20.6% | 100.0% | 81.0 | met | met | not met |
| E4 −6 h | Jump-diffusion | 334.1 | 0.6% | 1.8% | 328.9 | | | |
| E4 −6 h | Analog bootstrap | 334.1 | 21.5% | 29.8% | 128.4 | | | |
| E4 +6 h | TimesFM 3.0 | 244.7 | 26.8% | 100.0% | 57.7 | met | met | met |
| E4 +6 h | TimesFM 2.5 | 244.7 | 0.3% | 36.3% | 215.7 | not met | not met | not met |
| E4 +6 h | Jump-diffusion | 244.7 | 1.8% | 1.2% | 267.6 | | | |
| E4 +6 h | Analog bootstrap | 244.7 | 7.2% | 2.4% | 108.2 | | | |

## Appendix B. Reproducibility and deviations

**Re-running the scoring.** From a clone of the repository with the OMNI2 snapshot in `data/snapshot/`: `python -m storm score` verifies `outputs/MANIFEST.sha256` and recomputes `scores.json` and `REPORT.md` from the sealed files. The post-hoc diagnostic is `python analysis/posthoc_band_width.py`; the figures are rebuilt by `python analysis/make_figures.py`.

**Frozen code hash.** `73a98fe02309e984015c63a1a59e9d528f0953a5a879952a4ddc027933bf51eb` (hash of `src`, `config`, `scripts` and `requirements.txt`). It was identical at both freezes and when re-checked on a separate machine after the run.

**Model artefacts.** TimesFM 3.0: revision `297aa8f81ab7e152fa70c00de64e2da596d50572`, weights SHA-256 `a7592b0a…f17da`. TimesFM 2.5: revision `1d952420fba87f3c6dee4f240de0f1a0fbc790e3`, weights SHA-256 `2f776efe…ab6ce8`.

**Deviations.** Thirteen design differences from the earlier shipping-corridor test that this design adapts (for example the replacement of a ratio-based bootstrap, which is meaningless for a signed index, by the level-offset analog bootstrap) are listed, with reasons, in `DEVIATIONS.md`; all were made before the freeze. After the freeze there was no change to method, thresholds, criteria, configuration or code. One operational event is recorded: the first GPU server became unreachable mid-run and its disk was wiped; that incomplete run was never scored. The design was re-frozen on a new server (2026-12-17T07:43:51Z, before any forecast existed) with the same code hash and thresholds, and the whole run was generated once from that freeze. The first freeze commit no longer exists, so the repository holds only the second freeze record, and library versions on the new server may differ from the first.

**Verification.** The manifest was verified (32 of 32 files). The scores were recomputed independently on a second machine from the sealed outputs and matched the server's `scores.json` apart from line endings.
