"""Step 6: measure the tropes and draw the charts.

Reads data/series.csv, data/tropes.csv, data/series_tropes.csv (+ optional data/trope_labels.csv
with columns trope_id,label,keep to give tropes readable names / drop non-story groups).
Writes charts/*.png and results/*.csv.

Notes on method
- "Segment" = country x format: KR comics (manhwa), CN comics (manhua), KR/CN/JP novels.
- Tagging depth matters: popular series get many more categories, so every trope would look
  "popular" if we compared raw. All popularity/rating comparisons therefore control for the
  number of categories on the series (log), start-year bucket and segment (OLS, robust SEs).
- Trends use only series with >= MIN_TAGS categories, because recent series are under-tagged.
"""
import os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
import statsmodels.formula.api as smf
from naming import name_tropes

ROOT = os.path.join(os.path.dirname(__file__), "..")
D = lambda *p: os.path.join(ROOT, *p)
os.makedirs(D("charts"), exist_ok=True); os.makedirs(D("results"), exist_ok=True)
MIN_TAGS = 10
TOP = 20

# ---- palette (reference palette, light mode) ----
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, RED, GRAY_MID = "#257de0", "#f47230", "#ec4647", "#efefef"
SEQ = LinearSegmentedColormap.from_list("seq", ["#f4f9ff", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
DIV = LinearSegmentedColormap.from_list("div", ["#1757ac", "#84b9f3", GRAY_MID, "#f4a3a3", "#c42f30"])
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.dpi": 200,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
})


def title(fig, t, sub):
    fig.text(0.01, 0.985, t, fontsize=13, fontweight="bold", va="top", color=INK)
    fig.text(0.01, 0.945, sub, fontsize=9.5, va="top", color=INK2)


def save(fig, name, note):
    fig.text(0.01, 0.01, note, fontsize=7.5, color=INK2, va="bottom")
    fig.savefig(D("charts", name), bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def segment(r):
    if r["type"] in ("Manhwa", "Manhua"):
        return "KR comics" if r["type"] == "Manhwa" else ("TW comics" if r["country"] == "TW" else "CN comics")
    return f"{r['country']} novels" if r["country"] in ("KR", "CN", "JP") else "other novels"


def load():
    s = pd.read_csv(D("data", "series.csv"))
    t = name_tropes(pd.read_csv(D("data", "tropes.csv")))
    st = pd.read_csv(D("data", "series_tropes.csv"))
    t = t[t.keep == 1]
    s["segment"] = s.apply(segment, axis=1)
    s = s[s.segment.isin(["KR comics", "CN comics", "KR novels", "CN novels", "JP novels"])].copy()
    wide = pd.crosstab(st.series_id, st.trope_id).clip(upper=1)
    wide = wide.reindex(s.series_id).fillna(0).astype(int)
    wide = wide[[c for c in t.trope_id if c in wide.columns]]
    s = s.set_index("series_id")
    return s, t.set_index("trope_id"), wide


def main():
    s, t, W = load()
    N = len(s)
    lab = t.label.to_dict()
    share = W.mean().sort_values(ascending=False)
    top = list(share.index[:TOP])
    note_src = f"Source: MangaUpdates user-voted categories ({N:,} series with 3+ ratings), AniList. Tropes = groups of co-occurring categories."

    # 1. prevalence
    fig, ax = plt.subplots(figsize=(8, 7.2))
    y = np.arange(len(top))[::-1]
    ax.barh(y, share[top] * 100, color=BLUE, height=0.62)
    for yi, v in zip(y, share[top] * 100):
        ax.text(v + 0.5, yi, f"{v:.0f}%", va="center", fontsize=8.5, color=INK)
    ax.set_yticks(y, [lab[k] for k in top], fontsize=9)
    ax.set_xlabel("Share of series carrying the trope")
    ax.xaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    title(fig, "How common is each trope?", "The 20 most widespread trope groups across manhwa, manhua and novels")
    fig.subplots_adjust(top=0.88, left=0.36)
    save(fig, "01_prevalence.png", note_src)
    share.rename("share").to_frame().assign(label=lambda d: d.index.map(lab)).to_csv(D("results", "prevalence.csv"))

    # 2. by segment
    segs = ["KR comics", "CN comics", "KR novels", "CN novels", "JP novels"]
    seg_n = s.segment.value_counts()
    M = pd.DataFrame({g: W.loc[s.segment == g, top].mean() for g in segs}) * 100
    fig, ax = plt.subplots(figsize=(8, 8))
    im = ax.imshow(M.values, cmap=SEQ, aspect="auto", vmin=0, vmax=max(5, np.nanmax(M.values)))
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M.values[i, j]
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8,
                    color="white" if v > 0.55 * np.nanmax(M.values) else INK)
    ax.set_xticks(range(len(segs)), [f"{g}\n(n={seg_n.get(g, 0):,})" for g in segs], fontsize=8.5)
    ax.set_yticks(range(len(top)), [lab[k] for k in top], fontsize=8.5)
    ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
    ax.xaxis.tick_top()
    title(fig, "Where each trope lives", "Percent of series in each country/format carrying the trope")
    fig.subplots_adjust(top=0.84)
    save(fig, "02_by_segment.png", note_src + " Novel samples are small; KR/CN/JP novels have wide error bars.")
    M.to_csv(D("results", "prevalence_by_segment.csv"))

    # 3. trends (comics only, well-tagged series)
    sub = s[(s.n_categories >= MIN_TAGS) & s.segment.isin(["KR comics", "CN comics"]) & s.year.between(2008, 2025)]
    Wt = W.loc[sub.index]
    by = Wt.groupby([sub.segment, sub.year]).mean() * 100
    cnt = sub.groupby(["segment", "year"]).size()
    # pick the 8 tropes with the largest change between 2010-14 and 2020-24 (KR+CN pooled)
    early = Wt[sub.year.between(2010, 2014)].mean(); late = Wt[sub.year.between(2020, 2024)].mean()
    movers = (late - early).abs().sort_values(ascending=False).index[:8]
    fig, axes = plt.subplots(2, 4, figsize=(12, 6.2), sharex=True)
    for ax, k in zip(axes.flat, movers):
        ymax = 0
        for g, col in (("KR comics", BLUE), ("CN comics", ORANGE)):
            ser = by[k].xs(g, level=0) if g in by.index.get_level_values(0) else pd.Series(dtype=float)
            ok = cnt.xs(g, level=0).reindex(ser.index) >= 30 if len(ser) else []
            ser = ser[ok] if len(ser) else ser
            ax.plot(ser.index, ser.values, color=col, lw=2)
            ymax = max(ymax, ser.max() if len(ser) else 0)
        ax.set_title(lab[k] if len(lab[k]) < 26 else lab[k][:24] + "…", fontsize=9.5)
        ax.set_ylim(0, max(5, ymax * 1.15)); ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
        ax.tick_params(labelsize=8)
    fig.text(0.01, 0.905, "━ Manhwa (KR)", color=BLUE, fontsize=9, va="top", fontweight="bold")
    fig.text(0.12, 0.905, "━ Manhua (CN)", color=ORANGE, fontsize=9, va="top", fontweight="bold")
    fig.supylabel("% of series that started that year", color=INK2, fontsize=9)
    title(fig, "Which tropes rose and fell", f"The 8 biggest movers between 2010–14 and 2020–24, comics with {MIN_TAGS}+ tags, by start year")
    fig.subplots_adjust(top=0.82, hspace=0.4, wspace=0.3, left=0.07)
    save(fig, "03_trends.png", note_src + " Years with <30 well-tagged series are hidden.")
    by.to_csv(D("results", "trends_by_year.csv"))

    # 4. co-occurrence (lift) among top 15
    k15 = top[:15]
    X = W[k15].to_numpy(float)
    co = X.T @ X / N; p = X.mean(0)
    lift = co / np.outer(p, p)
    L = np.log2(np.where(lift > 0, lift, np.nan)); np.fill_diagonal(L, np.nan)
    fig, ax = plt.subplots(figsize=(9, 8))
    lim = np.nanmax(np.abs(L))
    ax.imshow(L, cmap=DIV.reversed(), norm=TwoSlopeNorm(0, -lim, lim))
    for i in range(15):
        for j in range(15):
            if i != j and abs(L[i, j]) >= 1:
                ax.text(j, i, f"{lift[i, j]:.1f}×", ha="center", va="center", fontsize=6.5,
                        color="white" if abs(L[i, j]) > 0.6 * lim else INK)
    names = [lab[k] if len(lab[k]) < 28 else lab[k][:26] + "…" for k in k15]
    ax.set_xticks(range(15), names, rotation=60, ha="right", fontsize=8)
    ax.set_yticks(range(15), names, fontsize=8)
    ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
    title(fig, "Which tropes travel together", "Lift: how much more (red) or less (blue) often two tropes share a series than chance. Labels shown where ≥2× or ≤0.5×")
    fig.subplots_adjust(top=0.88)
    save(fig, "04_cooccurrence.png", note_src)
    pd.DataFrame(lift, index=[lab[k] for k in k15], columns=[lab[k] for k in k15]).to_csv(D("results", "lift_top15.csv"))

    # 5 + 6. popularity and rating, controlled
    d = s.copy()
    d["log_lists"] = np.log1p(d.mu_list_count)
    d["log_tags"] = np.log1p(d.n_categories)
    d["ybin"] = pd.cut(d.year, [0, 2009, 2014, 2017, 2019, 2021, 2023, 2030]).astype(str)
    rows = []
    for k in top:
        d["has"] = W[k]
        for y, kind in (("log_lists", "lists"), ("mu_bayesian_rating", "rating")):
            dd = d.dropna(subset=[y])
            m = smf.ols(f"{y} ~ has + log_tags + C(ybin) + C(segment)", data=dd).fit(cov_type="HC1")
            b, se = m.params["has"], m.bse["has"]
            rows.append({"trope_id": k, "label": lab[k], "measure": kind, "coef": b, "lo": b - 1.96 * se,
                         "hi": b + 1.96 * se, "p": m.pvalues["has"], "n_with": int(W[k].sum())})
    R = pd.DataFrame(rows)
    R.to_csv(D("results", "popularity_effects.csv"), index=False)
    for kind, fname, xl, fmt, head in (
        ("lists", "05_popularity.png", "Readers' lists vs similar series without the trope", lambda v: (np.exp(v) - 1) * 100,
         "Does a trope come with a bigger readership?"),
        ("rating", "06_rating.png", "Rating difference (MangaUpdates, 10-point scale)", lambda v: v,
         "Does a trope come with higher ratings?")):
        r = R[R.measure == kind].copy()
        r[["c", "l", "h"]] = r[["coef", "lo", "hi"]].apply(fmt)
        r = r.sort_values("c")
        fig, ax = plt.subplots(figsize=(8, 7.2))
        yy = np.arange(len(r))
        cols = [RED if l > 0 else (BLUE if h < 0 else "#9c9c9c") for l, h in zip(r.l, r.h)]
        ax.hlines(yy, r.l, r.h, color=cols, lw=2)
        ax.scatter(r.c, yy, color=cols, s=36, zorder=3, edgecolor="white", linewidth=1.5)
        ax.axvline(0, color=AXIS, lw=1)
        ax.set_yticks(yy, r.label, fontsize=8.5); ax.tick_params(axis="y", length=0)
        ax.set_xlabel(xl + (" (%)" if kind == "lists" else ""))
        ax.xaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
        title(fig, head, "Controlling for start year, country/format and how heavily the series is tagged.\nBars: 95% CI. "
                         "Red/blue: clearly above/below 0")
        fig.subplots_adjust(top=0.88, left=0.36)
        save(fig, fname, note_src + " Association, not cause: tagging favors series people already read.")
    print("charts written:", sorted(os.listdir(D("charts"))))


if __name__ == "__main__":
    main()
