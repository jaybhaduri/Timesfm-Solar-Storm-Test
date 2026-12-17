# Frozen protocol: TimesFM 3.0 and 2.5 on hourly Dst through severe geomagnetic storms

**Status: NOT PRE-REGISTERED.** Everything below was fixed in `config/protocol.toml` and hashed
into `freeze/freeze.json` before any forecast from any model was generated. The freeze is local:
it was **not** deposited with an external registry (no OSF, no Zenodo). The hashes only show that
nothing changed after the freeze; they cannot show that the freeze itself came before the
authors knew anything about the data. In particular, the authors knew the general shape of the
May 2024 storm when choosing the design.

**Runner:** Jayabrata Bhaduri, CapaCloud Corp (Defense.Codes). Work done with Claude Code.

## 1. What "the solar storm dataset" is

Source documents (PHINN collaboration with Stuart Eves): *A Thousand Gannons* (literature review
and methodology) and *Outline: Catalogue and Custody Effects of a Major Space Weather Event*.
They set up a two-part study: Part A measures satellite-catalogue "custody proxies" built from
Space-Track element sets around documented storms; Part B generates storm ensembles.

* The storm series that both documents build everything on is **hourly Dst**, from WDC Kyoto
  (with Kp from GFZ and solar-wind drivers from NASA OMNI as companions). The Betti-curve
  "storm side" fingerprint is computed on hourly Dst (Gannons Sect. 3.5). Storms are defined as
  Dst < -100 nT; the named anchor events are May 2024 (-412 nT), November 2003 (-422 nT),
  February 2022 (-66 nT) and March 1989 (-589 nT, descriptive only).
* The catalogue-side proxies (staleness, correction at re-acquisition, UCT gate exceedance)
  need Space-Track element-set histories. Those need a login, are licensed "not redistributed",
  and are not in this study. **This study therefore tests the storm side only.**

**Chosen series:** hourly Dst (nT) as carried in NASA SPDF OMNI2 hourly files
(`omni2_YYYY.dat`, word 41, "DST Index, nT, from Kyoto"), 1963-2026. OMNI2 is one public,
login-free source for the same Kyoto Dst index named in the documents. Values for recent years
are provisional or real-time Dst. OMNI2 gives the May 2024 minimum as -406 nT; the paper quotes
-412 nT (a different Kyoto release). Kp×10 is carried in the snapshot for reference but is not
forecast.

## 2. Question

Given Dst up to 12 hours after the onset of a severe storm, do the scenario sets from TimesFM
3.0 (and, as a secondary arm, TimesFM 2.5) cover how Dst actually unfolded over the next seven
days (the recovery phase, about 168 hours), better than two standard baselines? This is a test of
the *forecast scenario set*, not of the paper's PHINN generator or of any satellite-catalogue
effect.

## 3. Models and sampling

| Item | Value |
|---|---|
| TimesFM 3.0 | `google/timesfm-3.0-pytorch`, code tag `v3.0.0` commit `331c6d33cb1ac2611de3056d0ac7164aab6301eb`, tagged 2026-08-28 |
| TimesFM 2.5 | `google/timesfm-2.5-200m-pytorch`, released 2025-09-15 (Apache-2.0) |
| Mode | Univariate, identical inputs for all models |
| Context | Last 512 hours up to conditioning hour 12 |
| Signed series | `make_positive = false` (3.0), `infer_is_positive = false` and `force_flip_invariance = false` (2.5) |
| GPU batch | `per_core_batch_size = 64` for both (256 ran out of memory on the 8 GB card) |

TimesFM outputs deciles, not sample paths. Paths are drawn by one-step **ancestral sampling**:
forecast the next hour's deciles from the context, draw u ~ U(0,1), invert the piecewise-linear
quantile function (end segments extrapolated linearly), append the draw to that path's context,
repeat for 168 hours; 1,000 paths per run. No clipping (Dst is signed). Seeds derive from
`base_seed` and the run id.

## 4. Data and events

* Snapshot: OMNI2 hourly files 1963-2026 pulled once, parsed to CSV, SHA-256 in
  `data/snapshot/*.sha256`. Missing hours (388 in the file, none inside any used window) are
  never imputed; the freeze aborts if any hour a run needs is missing.
* Onset is derived by rule, not typed in: the first hour of the contiguous run of Dst ≤ -50 nT
  that contains the hour of minimum Dst. Conditioning = onset .. onset + 12 h (13 hours).
  Forecast = the next 168 hours.

| ID | Storm (minimum hour, UTC) | OMNI2 min Dst | Role |
|---|---|---|---|
| E0 | 14 Mar 1989 01:00 | -589 nT | Calibration of the match threshold only. Never forecast |
| E1 | 20 Nov 2003 20:00 | -422 nT | Robustness (S3). Gannons paper anchor event |
| E2 | 3 Feb 2022 10:00 | -66 nT | Robustness (S3). Gannons paper anchor event (Starlink losses) |
| E3 | 11 Oct 2024 01:00 | -333 nT | Robustness (S3). Second-strongest storm of the 2024 mega-constellation era |
| **E4** | **11 May 2024 02:00** | **-406 nT** | **Primary (the "Gannon" storm)** |
| E5 | 12 Nov 2025 04:00 | -217 nT | Post-release event (after TimesFM 2.5). Outside the verdict |
| E6 | 20 Jan 2026 16:00 | -236 nT | Post-release event (after TimesFM 2.5). Outside the verdict |
| sens. | E4 onset shifted -6 h and +6 h | | Sensitivity. Outside the verdict |

The events were chosen before generation. E1 and E2 are the anchors named in the Gannons paper;
E3 is the strongest storm of Oct 2024; E5 and E6 are the two storms with minimum Dst ≤ -200 nT
after TimesFM 2.5's release. The authors looked at the list of Dst ≤ -100 nT storms in the
snapshot (not at any forecast) when choosing, so the choice is not blind.

### Sample status (stated honestly)

Neither Google model has a published training-data cutoff. TimesFM 3.0 was tagged 2026-08-28
and 2.5 released 2025-09-15, so **every event except E5 and E6 predates both models and is
probably in-sample for both** (the Dst record is public and widely mirrored). E5 and E6 are
after 2.5's release, so they are the only events that are out-of-sample for 2.5; they still
predate 3.0's tag, so they are possibly in-sample for 3.0. A PASS on E4 would therefore not show
generalisation to unseen storms.

## 5. Baselines (identical inputs)

1. **Mean-reverting jump-diffusion** on Dst in nT: OU drift + Gaussian diffusion + compound-Poisson
   Gaussian jumps (jump = residual beyond 4 × 1.4826 × MAD), fitted to the last 504 hours,
   starting at the last conditioning value.
2. **Historical-analog block bootstrap** from 1963-1999 only: take the 200 start hours whose Dst
   level and 12-hour change are closest to now (scaled by 20 nT), draw 1,000 of them with
   replacement, return the following 168 hours of each shifted by the level offset. (This replaces
   the shipping study's ratio-to-trailing-mean block bootstrap, which is meaningless for a signed
   index; see DEVIATIONS.md.)

## 6. Topological fingerprint and match threshold

* Window: the 168 forecast hours, 6-hour trailing mean (first 5 values use the last 5 conditioning
  hours), **absolute nT, not normalised**, so storm severity stays inside the fingerprint.
* Fingerprint: 0-dimensional persistence diagrams of the sublevel (troughs) and superlevel (peaks)
  filtrations; features with persistence below 15 nT are dropped as noise.
* Distance: 1-Wasserstein (L∞ ground metric) on troughs plus on peaks.
* Threshold: ρ = 0.5 × d(E0 real window, E0 pre-event window) / range(E0 real window), set from E0
  only, no model. For each run, τ_relative = ρ × range(that run's observed window);
  **τ_run = max(τ_relative, noise floor)**. The noise floor is the 90th percentile of the distance
  between the observed window and 500 replicates (its centred 7-hour trend plus hourly residuals
  resampled from that run's own 504 pre-event hours). All values are in `freeze/thresholds.json`.

A match means "the path is closer to the observed window than half the distance between a
severe storm and a quiet period, scaled to this storm's size". It is a generous threshold; it is
fixed, not tuned.

## 7. Criteria (fixed at the freeze)

| ID | Measure | Pass threshold | Type |
|---|---|---|---|
| P1 | Share of 1,000 TimesFM 3.0 paths with fingerprint distance ≤ τ_run | ≥ 20% on E4 | Primary |
| P2 | Share of the 168 real hours inside TimesFM 3.0's 5th-95th percentile band | ≥ 80% on E4 | Primary |
| P3 | TimesFM 3.0's P1 and P2 vs both baselines | Strictly higher than both, on both, on E4 | Primary |
| S1 | Half-recovery hour (first hour after the window minimum at which Dst ≥ min/2; 169 = never) | Observed value inside TimesFM 3.0's 10th-90th percentile range | Secondary |
| S3 | P1-P3 repeated on E1, E2, E3 | All met on ≥ 2 of 3 | Secondary |
| S5 | Observed window-minimum Dst | Inside the 10th-90th percentile range of TimesFM 3.0's path minima | Reported only |
| TimesFM 2.5 | Same P1, P2, P3-style comparison on every run | Reported only | Secondary arm |

**Verdict (TimesFM 3.0).** PASS: P1, P2 and P3 met on E4 and S3 met. PARTIAL: exactly one of those
two holds. FAIL: anything else. E5, E6, the sensitivity runs and the TimesFM 2.5 arm are
reported but do not affect the verdict.

## 8. Integrity controls

1. **Order.** snapshot → freeze (derive onsets, calibrate thresholds, hash data, method files and
   model weights) → generate → score. The code refuses to generate or score if any method file,
   the snapshot or the model weights differ from `freeze/freeze.json`.
2. **Sealed outputs.** Every scenario file is hashed into `outputs/MANIFEST.sha256` as it is
   written. Scoring refuses if any file changed. Files are never regenerated.
3. **Self-scoring, made checkable.** The scoring script is frozen; anyone can re-run
   `python -m storm score` on the sealed outputs and the snapshot.
4. **Full reporting.** Every metric is reported, pass or fail, for every model.
5. **No external registry.** See the status line at the top.
