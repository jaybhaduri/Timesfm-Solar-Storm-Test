"""Figures for the manuscript. Reads sealed outputs, scores.json and the snapshot; writes paper/figures/*.png.
Nothing here feeds back into the protocol, the scores or the verdict."""
import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.lines import Line2D
from storm.common import load_config, build_windows, all_runs
from storm.data import load_dst

root = Path(__file__).resolve().parents[1]
out = root / "paper" / "figures"; out.mkdir(parents=True, exist_ok=True)
cfg = load_config()
s = load_dst(cfg, root / "data" / "snapshot" / "omni2_hourly_dst_kp_1963-2026.csv")
wins = build_windows(cfg, s)
runs = [r["run_id"] for r in all_runs(cfg, wins)]
S = json.load(open(root / "outputs" / "scores.json", encoding="utf-8"))["runs"]

INK, SUB, GRID = "#191919", "#666666", "#e6e6e6"
MODELS = [("timesfm", "TimesFM 3.0", "#257de0", "o", "-"),
          ("timesfm25", "TimesFM 2.5", "#f47230", "s", "--"),
          ("jump_diffusion", "Jump-diffusion", "#00b894", "^", "-."),
          ("analog_bootstrap", "Analog bootstrap", "#f2a600", "D", ":")]
plt.rcParams.update({"font.size": 9, "axes.edgecolor": SUB, "axes.labelcolor": INK, "text.color": INK,
                     "xtick.color": SUB, "ytick.color": SUB, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.facecolor": "white", "axes.facecolor": "white"})
LABEL = {"E1": "E1  Nov 2003", "E2": "E2  Feb 2022", "E3": "E3  Oct 2024", "E4": "E4  May 2024 (primary)",
         "E5": "E5  Nov 2025", "E6": "E6  Jan 2026", "E4_onset_m6h": "E4 onset \u22126 h", "E4_onset_p6h": "E4 onset +6 h"}

def paths(run, m): return np.load(root / "outputs" / "paths" / f"{run}__{m}.npy")

# ---------- Fig 1: workflow ----------
fig, ax = plt.subplots(figsize=(11, 3.3)); ax.set_xlim(0, 100); ax.set_ylim(0, 34); ax.axis("off")
steps = [("1  Snapshot", "NASA OMNI2\nhourly Dst, 1963\u20132026\nSHA-256 of the CSV"),
         ("2  Freeze", "Config, thresholds,\ncode and weights\nhashed. No forecast yet"),
         ("3  Generate", "4 models \u00d7 8 runs\n1,000 paths each\nsealed + manifest"),
         ("4  Score", "Frozen script\nP1 P2 P3 S1 S3 S5\nevery metric reported"),
         ("5  Verdict", "Fixed rule:\nPASS / PARTIAL\n/ FAIL (TimesFM 3.0)")]
w, gap, x0 = 16.4, 4.0, 1.0
for i, (t, b) in enumerate(steps):
    x = x0 + i * (w + gap)
    ax.add_patch(FancyBboxPatch((x, 6), w, 22, boxstyle="round,pad=0.2,rounding_size=1.2", fc="#f4f7fb", ec="#257de0", lw=1.4))
    ax.text(x + w / 2, 24.2, t, ha="center", va="center", fontsize=10.5, fontweight="bold")
    ax.text(x + w / 2, 14.5, b, ha="center", va="center", fontsize=7.8, color=SUB, linespacing=1.5)
    if i < len(steps) - 1:
        ax.add_patch(FancyArrowPatch((x + w + 0.4, 17), (x + w + gap - 0.4, 17), arrowstyle="-|>", mutation_scale=13, color=INK, lw=1.3))
ax.text(50, 2.2, "Locked from step 2: nothing in the protocol, thresholds or criteria was changed after the freeze.   Not pre-registered.",
        ha="center", fontsize=8.6, style="italic", color=INK)
fig.savefig(out / "fig1_workflow.png", dpi=220, bbox_inches="tight"); plt.close(fig)

# ---------- Fig 2: the events ----------
ev = ["E1", "E2", "E3", "E4", "E5", "E6"]
fig, axs = plt.subplots(2, 3, figsize=(10, 5.2))
for ax, r in zip(axs.ravel(), ev):
    w = wins[r]["window"]
    t = pd.date_range(w.onset - pd.Timedelta(hours=48), w.forecast_dates[-1], freq="h")
    y = s.reindex(t).to_numpy(); h = (t - w.onset) / pd.Timedelta(hours=1)
    ax.axvspan(0, 12, color="#cfe0f7", lw=0); ax.axvspan(13, 180, color="#f3f3f3", lw=0)
    ax.plot(h, y, color=INK, lw=1.1)
    ax.axhline(-50, color=SUB, lw=0.7, ls=":")
    i = int(np.nanargmin(y)); ax.plot(h[i], y[i], "o", ms=4, color="#d03b3b")
    ax.annotate(f"{y[i]:.0f} nT", (h[i], y[i]), textcoords="offset points", xytext=(8, -3), fontsize=8, color=INK)
    ax.set_title(LABEL[r], fontsize=9.5, loc="left", fontweight="bold")
    ax.set_xlim(-48, 181); ax.grid(axis="y", color=GRID, lw=0.6)
    if r in ("E4", "E5", "E6"): ax.set_xlabel("hours since onset")
    if r in ("E1", "E4"): ax.set_ylabel("hourly Dst (nT)")
fig.legend(handles=[plt.Rectangle((0, 0), 1, 1, fc="#cfe0f7", label="conditioning hours 0\u201312 (model sees these)"),
                    plt.Rectangle((0, 0), 1, 1, fc="#f3f3f3", ec="#ddd", label="forecast hours 13\u2013180 (scored)"),
                    Line2D([0], [0], color=SUB, ls=":", label="onset threshold \u221250 nT"),
                    Line2D([0], [0], marker="o", color="w", mfc="#d03b3b", label="storm minimum")],
           loc="lower center", ncol=4, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, 0.0))
fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(out / "fig2_events.png", dpi=220); plt.close(fig)

# ---------- Fig 3: verdict logic ----------
fig, ax = plt.subplots(figsize=(10, 4.6)); ax.set_xlim(0, 100); ax.set_ylim(0, 46); ax.axis("off")
def box(x, y, wd, ht, title, body, ok=None):
    ec = {"yes": "#0a7d2a", "no": "#c0392b", None: "#257de0"}[ok]; fc = {"yes": "#eef8f0", "no": "#fdf0ee", None: "#f4f7fb"}[ok]
    ax.add_patch(FancyBboxPatch((x, y), wd, ht, boxstyle="round,pad=0.2,rounding_size=1", fc=fc, ec=ec, lw=1.5))
    ax.text(x + wd / 2, y + ht - 3.2, title, ha="center", va="center", fontsize=9.5, fontweight="bold")
    ax.text(x + wd / 2, y + (ht - 6) / 2, body, ha="center", va="center", fontsize=8.2, color=SUB, linespacing=1.45)
ax.text(1, 43.5, "Primary event E4 (May 2024)", fontsize=10, fontweight="bold")
ax.text(99, 43.5, "Verdict rule: E4 primary and S3 both fail  \u2192  FAIL (TimesFM 3.0)", fontsize=10, fontweight="bold", color="#c0392b", ha="right")
box(1, 25, 21, 15, "P1  shape share", "\u2265 20% of paths match\nTimesFM 3.0: 27.1%  \u2714", "yes")
box(25, 25, 21, 15, "P2  band coverage", "\u2265 80% of hours in band\nTimesFM 3.0: 100%  \u2714", "yes")
box(49, 25, 24, 15, "P3  beats baselines", "on P1 and P2\nAnalog bootstrap P1\n30.8% > 27.1%  \u2718", "no")
box(77, 25, 22, 15, "E4 primary result", "P1 + P2 + P3 all required\nNOT MET", "no")
ax.text(1, 20.5, "Robustness events (S3: P1\u2013P3 on at least 2 of 3)", fontsize=10, fontweight="bold")
box(1, 3, 21, 14, "E1  Nov 2003", "P1 87.0%   P2 100%\nbeats both baselines  \u2714", "yes")
box(25, 3, 21, 14, "E2  Feb 2022", "P1 2.5%   P2 75.6%\nP1, P2 and P3 all fail  \u2718", "no")
box(49, 3, 24, 14, "E3  Oct 2024", "P1 48.4%   P2 100%\nAnalog bootstrap P1 81.9%  \u2718", "no")
box(77, 3, 22, 14, "S3: 1 of 3", "needs 2 of 3\nNOT MET", "no")
ax.add_patch(FancyArrowPatch((88, 24.6), (88, 17.8), arrowstyle="-", color=SUB, lw=0))
fig.savefig(out / "fig3_verdict_logic.png", dpi=220, bbox_inches="tight"); plt.close(fig)

# ---------- Fig 4: E4 fan charts ----------
w4 = wins["E4"]["window"]; real4 = s.loc[w4.forecast_dates].to_numpy(); hrs = np.arange(1, 169)
fig, axs = plt.subplots(2, 4, figsize=(11, 5.4), sharex=True)
for j, (m, lab, col, mk, ls) in enumerate(MODELS):
    p = paths("E4", m); lo, med, hi = np.percentile(p, [5, 50, 95], axis=0)
    sc = S["E4"]["models"][m]
    for i in (0, 1):
        ax = axs[i, j]
        ax.fill_between(hrs, lo, hi, color=col, alpha=0.28, lw=0)
        ax.plot(hrs, med, color=col, lw=1.8, ls=ls)
        ax.plot(hrs, real4, color=INK, lw=1.3)
        ax.grid(axis="y", color=GRID, lw=0.6)
        if i == 0:
            ax.set_ylim(-2350, 120)
            ax.set_title(f"{lab}\nP1 {100*sc['P1_shape_share']:.1f}%   P2 {100*sc['P2_hours_inside_share']:.1f}%", fontsize=9.2)
        else:
            ax.set_ylim(-750, 60); ax.set_xlabel("forecast hour")
        if j == 0: ax.set_ylabel("hourly Dst (nT)" + ("  [full range]" if i == 0 else "  [zoom]"))
        else: ax.tick_params(labelleft=False)
axs[0, 0].text(100, -1000, "5th\u201395th\npercentile\nband", color="#1d5fae", fontsize=8.5, ha="center")
axs[1, 0].annotate("observed", xy=(100, -45), xytext=(108, -300), fontsize=8.5, color=INK, arrowprops=dict(arrowstyle="-", color=INK, lw=0.8))
axs[1, 0].annotate("median", xy=(50, -190), xytext=(35, -520), fontsize=8.5, color="#1d5fae", arrowprops=dict(arrowstyle="-", color="#1d5fae", lw=0.8))
fig.tight_layout(); fig.savefig(out / "fig4_E4_fans.png", dpi=220); plt.close(fig)

# ---------- Fig 5: P1 and P2 by run and model ----------
order = ["E4", "E1", "E2", "E3", "E5", "E6", "E4_onset_m6h", "E4_onset_p6h"]
fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.8), sharey=True)
for ax, key, thr, ttl in [(axs[0], "P1_shape_share", 20, "P1: share of paths matching the storm shape"),
                          (axs[1], "P2_hours_inside_share", 80, "P2: share of real hours inside the 5\u201395% band")]:
    for k, r in enumerate(order):
        if k % 2 == 0: ax.axhspan(k - 0.5, k + 0.5, color="#f7f7f7", lw=0)
        for q, (m, lab, col, mk, ls) in enumerate(MODELS):
            ax.plot(100 * S[r]["models"][m][key], k + (q - 1.5) * 0.15, mk, ms=6.5, color=col, mec="white", mew=0.8, zorder=3)
    ax.axvline(thr, color=INK, lw=1.0, ls="--"); ax.text(thr + 1.5, -1.75, f"{thr}% threshold (primary criterion, E4)", fontsize=8, va="top")
    ax.set_xlim(-3, 104); ax.set_ylim(len(order) - 0.4, -1.9); ax.set_xlabel("%"); ax.set_title(ttl, fontsize=9.5, loc="left")
    ax.grid(axis="x", color=GRID, lw=0.6)
axs[0].set_yticks(range(len(order))); axs[0].set_yticklabels([LABEL[r] for r in order])
for lbl in axs[0].get_yticklabels():
    if lbl.get_text().startswith("E4  May"): lbl.set_fontweight("bold")
fig.legend(handles=[Line2D([0], [0], marker=mk, color="w", mfc=col, mec="white", ms=8, label=lab) for _, lab, col, mk, _ in MODELS],
           loc="lower center", ncol=4, frameon=False, fontsize=9, bbox_to_anchor=(0.5, -0.02))
fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(out / "fig5_P1_P2_by_run.png", dpi=220); plt.close(fig)

# ---------- Fig 6: band width relative to observed range (post hoc) ----------
bw = pd.read_csv(root / "analysis" / "posthoc_band_width.csv")
fig, ax = plt.subplots(figsize=(7.6, 4.8))
for k, r in enumerate(order):
    if k % 2 == 0: ax.axhspan(k - 0.5, k + 0.5, color="#f7f7f7", lw=0)
    for q, (m, lab, col, mk, ls) in enumerate(MODELS):
        v = bw[(bw.run == r) & (bw.model == lab)].width_over_range.iloc[0]
        ax.plot(v, k + (q - 1.5) * 0.15, mk, ms=6.5, color=col, mec="white", mew=0.8, zorder=3)
ax.set_xscale("log"); ax.axvline(1, color=INK, lw=1.0, ls="--")
ax.text(1.06, -1.75, "band as wide as the real window\u2019s whole range", fontsize=8, va="top")
ax.set_xlim(0.3, 14); ax.set_ylim(len(order) - 0.4, -1.9)
ax.set_xticks([0.5, 1, 2, 5, 10]); ax.set_xticklabels(["0.5\u00d7", "1\u00d7", "2\u00d7", "5\u00d7", "10\u00d7"])
ax.set_yticks(range(len(order))); ax.set_yticklabels([LABEL[r] for r in order])
for lbl in ax.get_yticklabels():
    if lbl.get_text().startswith("E4  May"): lbl.set_fontweight("bold")
ax.set_xlabel("mean 5\u201395% band width \u00f7 observed window range (log scale)"); ax.grid(axis="x", color=GRID, lw=0.6)
ax.set_title("Post hoc: how wide are the bands? (not part of the frozen protocol)", fontsize=9.5, loc="left")
fig.legend(handles=[Line2D([0], [0], marker=mk, color="w", mfc=col, mec="white", ms=8, label=lab) for _, lab, col, mk, _ in MODELS],
           loc="lower center", ncol=4, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.02))
fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(out / "fig6_band_width.png", dpi=220); plt.close(fig)
print("figures written:", sorted(p.name for p in out.glob("*.png")))
