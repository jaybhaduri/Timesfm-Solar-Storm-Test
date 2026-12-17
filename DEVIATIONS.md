# Deviations log

## Before the freeze: changes from the earlier shipping-corridor study (Timesfm-Corridor-Test)

| # | Corridor study | This study | Reason |
|---|---|---|---|
| 1 | Daily PortWatch transit counts, 60-day horizon | Hourly Dst (OMNI2/Kyoto), 168-hour horizon, 12-hour conditioning | Different dataset; storm recovery unfolds over days |
| 2 | Zenodo pre-registration | None. Local freeze only; every document says "Not pre-registered" | Requested: no pre-registration |
| 3 | Counts are positive: `make_positive = true`, `infer_is_positive = true`, clip at 0 | All three off | Dst is signed (storms are negative) |
| 4 | `force_flip_invariance = true` for TimesFM 2.5 | `false` | Dst is asymmetric; flip symmetrisation would distort a deep-negative series |
| 5 | Context 2,048 days | Context 512 hours (about 21 days) | GPU time: the corridor run took about 27 s per step for 3.0 at 2,048; 512 gives about 7.8 s (3.0) and 2.2 s (2.5), measured on synthetic data before the freeze |
| 6 | Ratio block bootstrap from pre-2023 history | Historical-analog block bootstrap from 1963-1999 | A ratio to a trailing mean is meaningless for a signed index; the analog method matches the paper's baseline B1 (historical analogues) |
| 7 | Jump-diffusion on log1p(count), start at mean of conditioning days | Jump-diffusion on Dst in nT, start at the last conditioning value | Signed series, hourly smooth data |
| 8 | Fingerprint normalised by pre-event 90-day mean; 7-day smoothing; persistence eps 0.10 | Absolute nT, 6-hour smoothing, eps 15 nT | Gannons paper Sect. 3.5: absolute filtration scale so severity stays in the fingerprint; 15 nT is its beta-0 scale |
| 9 | tau = 0.5 x d(E0 real, E0 pre) (traffic units); tau = max(tau_E0, noise floor) | rho = 0.5 x d / range from E0, tau_run = max(rho x range of that run's window, noise floor) | An absolute nT threshold calibrated on a -589 nT storm would be far too loose for a -66 nT storm; the threshold is scaled by each storm's size. The noise floor uses additive residuals instead of multiplicative ratios |
| 10 | Events from a protocol memo | E1/E2 from the Gannons paper; E3 the strongest Oct 2024 storm; E5/E6 the post-2.5 storms with min Dst <= -200 nT; E4 the May 2024 storm | Documented in PROTOCOL.md |
| 11 | S1 = day the 7-day mean regains 80% of baseline | S1 = half-recovery hour; added S5 (window-minimum coverage), median absolute error and E5/E6 post-release runs | Storm-appropriate recovery measure; none changes the verdict rule |
| 12 | Verdict rule on E4 + S3 | Same rule, with S3 over E1, E2, E3 | Same logic |
| 13 | `per_core_batch_size` 64 after OOM at 256 | 64 (logged) | Same 8 GB RTX 4060 Laptop GPU; at context 512 the synthetic memory check peaked at 1.3 GB, so 64 is conservative, but it was kept as instructed |

## After the freeze

_None. Any entry here must give the date, what changed, why, and which results it affects._
