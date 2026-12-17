"""Plain-language report and fan charts from scores.json."""
from __future__ import annotations

from pathlib import Path

import numpy as np

LABEL = {"timesfm": "TimesFM 3.0", "timesfm25": "TimesFM 2.5",
         "jump_diffusion": "Jump-diffusion", "analog_bootstrap": "Analog bootstrap"}
ORDER = ["timesfm", "timesfm25", "jump_diffusion", "analog_bootstrap"]


def _yn(b):
    return "met" if b else "not met"


def _fan(run_id, r, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    models = [m for m in ORDER if m in r["models"]]
    fig, axes = plt.subplots(1, len(models), figsize=(4.0 * len(models), 3.2), sharey=True)
    x = np.arange(1, len(r["real"]) + 1)
    axes = np.atleast_1d(axes)
    for ax, m in zip(axes, models):
        mm = r["models"][m]
        ax.fill_between(x, mm["band_lo"], mm["band_hi"], color="#9db4d6", alpha=0.6,
                        label="5th–95th pct")
        ax.plot(x, mm["median_path"], color="#2a4d7a", lw=1.2, label="median")
        ax.plot(x, r["real"], color="#c0392b", lw=1.2, label="observed")
        ax.set_title(f"{LABEL[m]}\nP1 {mm['P1_shape_share']:.0%} · "
                     f"P2 {mm['P2_hours_inside_share']:.0%}", fontsize=9)
        ax.set_xlabel("forecast hour")
    axes[0].set_ylabel("hourly Dst (nT)")
    axes[0].legend(fontsize=7, frameon=False)
    fig.suptitle(f"{run_id}: {r['run']['name']}", fontsize=10)
    fig.tight_layout()
    path = out / "figures" / f"{run_id}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path.relative_to(out).as_posix()


def write_report(cfg, reg, summary, results, out: Path) -> Path:
    c = cfg["criteria"]
    e4 = results["E4"]
    L = []
    title = "SMOKE TEST — SYNTHETIC DATA, NOT A RESULT" if summary["smoke"] else "Results"
    L += [f"# TimesFM Solar Storm Test — {title}", ""]
    if not summary["smoke"]:
        L += ["> **Not pre-registered.** The protocol, thresholds and hashes were frozen locally in "
              "`freeze/freeze.json` before any forecast was generated, but were not deposited with "
              "an external registry.", ""]
    L += [f"**Verdict (TimesFM 3.0): {summary['verdict']}**", ""]
    L += ["Verdict rule (frozen): PASS if P1, P2 and P3 are all met on E4 and S3 is met; "
          "PARTIAL if exactly one of those two holds; FAIL otherwise.", ""]
    st = summary["sample_status"]["E4"]
    L += [f"E4 (May 2024) sample status: TimesFM 3.0 — {st['timesfm3']}; "
          f"TimesFM 2.5 — {st['timesfm25']}.", ""]
    L += ["## Primary criteria on E4 (May 2024 Gannon storm)", "",
          "| Model | P1 shape share | P2 hours inside 5–95% band | Median abs. error (nT) | "
          "S1 half-recovery range (h) | S5 window-min range (nT) |",
          "|---|---|---|---|---|---|"]
    for m in ORDER:
        if m in e4["models"]:
            mm = e4["models"][m]
            L.append(f"| {LABEL[m]} | {mm['P1_shape_share']:.1%} | {mm['P2_hours_inside_share']:.1%} "
                     f"| {mm['median_abs_error_nT']:.1f} "
                     f"| {mm['S1_range_hours'][0]:.0f}–{mm['S1_range_hours'][1]:.0f} "
                     f"| {mm['S5_min_range_nT'][0]:.0f} to {mm['S5_min_range_nT'][1]:.0f} |")
    L += ["", f"- P1 (≥ {c['P1_min_share']:.0%}): {_yn(e4['P1_met'])}",
          f"- P2 (≥ {c['P2_min_share_hours']:.0%} of hours): {_yn(e4['P2_met'])}",
          f"- P3 (TimesFM 3.0 beats both baselines on P1 and P2): {_yn(e4['P3_met'])}",
          f"- S1 (observed half-recovery hour {e4['real_half_recovery_hour']} inside TimesFM 3.0 "
          f"10–90% range): {_yn(summary['S1_E4_met'])}",
          f"- S5 (observed window minimum {e4['real_window_min_nT']:.0f} nT inside TimesFM 3.0 "
          f"10–90% range of path minima): {_yn(summary['S5_E4_met'])}",
          f"- Match threshold τ for E4: {e4['tau']:.1f} nT", ""]
    L += ["## S3 robustness (E1–E3; TimesFM 3.0)", "",
          "| Event | Sample status (3.0) | P1 | P2 | P3 | All met |", "|---|---|---|---|---|---|"]
    for e in summary["S3"]["events"]:
        r = results[e]
        t = r["models"]["timesfm"]
        L.append(f"| {e} {r['run']['name']} | {st_of(summary, e, 'timesfm3')} | "
                 f"{t['P1_shape_share']:.1%} | {t['P2_hours_inside_share']:.1%} | "
                 f"{_yn(r['P3_met'])} | {_yn(r['P123_met'])} |")
    L += ["", f"S3 (≥ {c['S3_min_events']} of {len(summary['S3']['events'])}): "
          f"{_yn(summary['S3']['met'])}", ""]
    L += ["## All runs, all models (reported exactly as scored)", "",
          "| Run | Model | τ (nT) | P1 | P2 | median abs. err (nT) | P1 met | P2 met | "
          "beats both baselines |", "|---|---|---|---|---|---|---|---|---|"]
    for k, r in results.items():
        for m in ORDER:
            if m not in r["models"]:
                continue
            mm = r["models"][m]
            flags = ["", "", ""]
            if m == "timesfm":
                flags = [_yn(r["P1_met"]), _yn(r["P2_met"]), _yn(r["P3_met"])]
            elif m == "timesfm25":
                v = r["secondary_timesfm25"]
                flags = [_yn(v["P1_met"]), _yn(v["P2_met"]), _yn(v["P3_met"])]
            L.append(f"| {k} | {LABEL[m]} | {r['tau']:.1f} | {mm['P1_shape_share']:.1%} | "
                     f"{mm['P2_hours_inside_share']:.1%} | {mm['median_abs_error_nT']:.1f} | "
                     f"{flags[0]} | {flags[1]} | {flags[2]} |")
    L += ["", "E5 and E6 (after TimesFM 2.5's release) and the two E4 onset-shift runs are reported "
          "outside the verdict.", ""]
    L += ["## Figures", ""]
    for run_id, r in results.items():
        L.append(f"![{run_id}]({_fan(run_id, r, out)})")
    L += ["", "## Limits", "",
          "- One primary event decides the verdict; this is a first test, not proof.",
          "- All storms before September 2025 are probably in both models' training data "
          "(training cutoffs are unpublished); E5 and E6 are the only post-release events (for 2.5).",
          "- Recent Dst values (2024–2026) are provisional or real-time Kyoto Dst as carried in "
          "OMNI2 and can be revised.",
          "- Hourly one-step ancestral sampling is not TimesFM's native multi-step forecast.",
          "- Scoring was done by the authors with the frozen script; anyone can re-run it from "
          "the sealed outputs and the snapshot SHA-256.", ""]
    path = out / "REPORT.md"
    path.write_text("\n".join(L), encoding="utf-8")
    return path


def st_of(summary, e, key):
    return summary["sample_status"][e][key]
