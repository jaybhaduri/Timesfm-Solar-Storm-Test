# TimesFM Solar Storm Test

A public-data test of Google's **TimesFM 3.0** (primary) and **TimesFM 2.5** (secondary) on
**hourly Dst** through severe geomagnetic storms, including the May 2024 "Gannon" storm.

> **Not pre-registered.** The protocol, thresholds and hashes were frozen locally
> (`freeze/freeze.json`) before any forecast was generated, but they were **not** deposited with
> an external registry. The freeze shows that nothing changed after the fact. It does not show
> that the design was fixed before the authors knew anything about the data.

* What "the solar storm dataset" is, why, and what is left out: [`PROTOCOL.md`](PROTOCOL.md) section 1
* Frozen parameters: [`config/protocol.toml`](config/protocol.toml)
* Changes from the earlier shipping study: [`DEVIATIONS.md`](DEVIATIONS.md)
* Freeze record, hashes and thresholds: `freeze/`
* Results: `outputs/REPORT.md`, `outputs/scores.json`, `outputs/figures/`

**Background.** Two documents from the PHINN collaboration with Stuart Eves (*A Thousand
Gannons*; *Outline: Catalogue and Custody Effects of a Major Space Weather Event*) study how severe
storms degrade the public satellite catalogue. Both build on hourly Dst. The catalogue-side
proxies need Space-Track logins and are not tested here. This study tests only whether TimesFM's
scenario sets cover how Dst recovers after a severe storm begins.

**Caveat on sample status.** The storms (1989-2024) predate both models and Dst is public, so they
are probably in both models' training data. Only E5 and E6 (Nov 2025, Jan 2026) postdate TimesFM
2.5's release, and even they predate TimesFM 3.0's tag.

## Running it

Same machine as the earlier study (CUDA, Python 3.11+, TimesFM weights cached):

```bash
bash scripts/run_gpu.sh all     # tests, freeze, generate, score
```

Stages are also available separately: `PYTHONPATH=src python -m storm {snapshot,freeze,check,generate,score,smoke}`.
`smoke` runs every stage on synthetic data with a mock forecaster and never touches `freeze/`.

## Data

NASA/GSFC SPDF OMNI2 hourly files (`omni2_YYYY.dat`, 1963-2026; Dst from WDC Kyoto, Kp). The
13 MB snapshot CSV is not committed; its SHA-256 is in `data/snapshot/*.sha256`. Rebuilding it
with `python -m storm snapshot` may give a different hash if SPDF has since revised recent values;
the files pulled on 2026-12-17 are the reference (backed up locally by the authors).

## Licence

Code: Apache-2.0. TimesFM 3.0 weights are not redistributed here and remain under Google's
`timesfm-non-commercial-license-v1.0`.
