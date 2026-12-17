"""POST-HOC, EXPLORATORY diagnostic. Not part of the frozen protocol and not in the verdict.

Reads the sealed outputs and the snapshot; writes analysis/posthoc_band_width.csv.
For every run and model: mean width of the 5-95% band, the observed window range, and the
share of hours the observed value is above / below the band. It exists to say whether the
P2 criterion (share of hours inside the 5-95% band) is passed by sharpness or by width.
"""
from pathlib import Path
import numpy as np, pandas as pd
from storm.common import load_config, build_windows, all_runs
from storm.data import load_dst

root = Path(__file__).resolve().parents[1]
cfg = load_config()
s = load_dst(cfg, root / "data" / "snapshot" / "omni2_hourly_dst_kp_1963-2026.csv")
wins = build_windows(cfg, s)
rows = []
for run in all_runs(cfg, wins):
    w = run["window"]
    real = s.loc[w.forecast_dates].to_numpy()
    for m, label in [("timesfm", "TimesFM 3.0"), ("timesfm25", "TimesFM 2.5"),
                     ("jump_diffusion", "Jump-diffusion"), ("analog_bootstrap", "Analog bootstrap")]:
        p = np.load(root / "outputs" / "paths" / f"{run['run_id']}__{m}.npy")
        lo, hi = np.percentile(p, [5, 95], axis=0)
        med = np.median(p, axis=0)
        rows.append(dict(run=run["run_id"], model=label,
                         mean_band_width_nT=float((hi - lo).mean()),
                         observed_range_nT=float(real.max() - real.min()),
                         width_over_range=float((hi - lo).mean() / (real.max() - real.min())),
                         share_above_band=float((real > hi).mean()),
                         share_below_band=float((real < lo).mean()),
                         median_path_bias_nT=float((med - real).mean())))
out = pd.DataFrame(rows)
out.to_csv(root / "analysis" / "posthoc_band_width.csv", index=False, float_format="%.3f")
print(out.round(2).to_string(index=False))
