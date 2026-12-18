"""Step 8: build the interactive showcase page -> site/index.html (one self-contained file).

Everything (data, JS, CSS) is inlined: open the file in any browser, offline, nothing to install.
Reads the outputs of steps 4-7 (+ optional data/trope_labels.csv).
"""
import os, json, math, datetime
import numpy as np, pandas as pd, networkx as nx
import statsmodels.formula.api as smf
from naming import name_tropes, name_families

ROOT = os.path.join(os.path.dirname(__file__), "..")
D = lambda *p: os.path.join(ROOT, *p)
SEGS = ["KR comics", "CN comics", "KR novels", "CN novels", "JP novels"]
MIN_TAGS = 10


def segment(r):
    if r["type"] == "Manhwa":
        return "KR comics"
    if r["type"] == "Manhua":
        return "CN comics"
    return f"{r['country']} novels" if r["country"] in ("KR", "CN", "JP") else "other"


def r3(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 4)


def main():
    s = pd.read_csv(D("data", "series.csv"))
    s["segment"] = s.apply(segment, axis=1)
    s = s[s.segment.isin(SEGS)].set_index("series_id")
    t = name_tropes(pd.read_csv(D("data", "tropes.csv")))
    t = t[t.keep == 1]
    st = pd.read_csv(D("data", "series_tropes.csv"))
    W = pd.crosstab(st.series_id, st.trope_id).clip(upper=1).reindex(s.index).fillna(0).astype(int)
    t = t[t.trope_id.isin(W.columns)]
    W = W[list(t.trope_id)]
    N = len(s)
    share = W.mean()
    t = t.assign(share=t.trope_id.map(share)).sort_values("share", ascending=False).reset_index(drop=True)
    ids = list(t.trope_id)

    # --- network layout: tropes linked by lift ---
    X = W[ids].to_numpy(float)
    co = X.T @ X
    p = X.mean(0)
    lift = (co / N) / np.outer(p, p)
    G = nx.Graph()
    G.add_nodes_from(range(len(ids)))
    # keep each trope's strongest links only (top TOPK by lift), so the map shows structure, not a hairball
    TOPK, LIFT_MIN = 4, 1.8
    ok = (co >= 20) & (lift >= LIFT_MIN)
    np.fill_diagonal(ok, False)
    pairs = set()
    for i in range(len(ids)):
        cand = [j for j in np.argsort(-lift[i]) if ok[i, j]][:TOPK]
        pairs |= {(min(i, j), max(i, j)) for j in cand}
    edges = []
    for i, j in sorted((int(a), int(b)) for a, b in pairs):
        G.add_edge(i, j, weight=math.log(lift[i, j]))
        edges.append({"a": i, "b": j, "lift": round(float(lift[i, j]), 2), "n": int(co[i, j])})
    # trope families = communities of the trope network (also data-driven)
    fam = nx.community.louvain_communities(G, weight="weight", resolution=1.0, seed=67)
    fam = sorted(fam, key=lambda c: -sum(share[ids[i]] for i in c))
    family = {int(i): k for k, c in enumerate(fam) for i in c}
    fam_names = name_families(fam, list(t.label))
    families = [{"name": fam_names[k], "size": len(c),
                 "top": [t.label[i] for i in sorted(c, key=lambda i: -share[ids[i]])[:4]]} for k, c in enumerate(fam)]
    pos = nx.spring_layout(G, weight="weight", seed=67, k=2.8 / math.sqrt(max(1, len(ids))), iterations=600)
    xy = np.array([pos[i] for i in range(len(ids))])
    # spread the map: blend min-max scaling with rank scaling so a few far-off nodes don't squash the rest
    mm = (xy - xy.min(0)) / np.maximum(1e-9, xy.max(0) - xy.min(0))
    rk = (pd.DataFrame(xy).rank().to_numpy() - 1) / max(1, len(xy) - 1)
    xy = 0.35 * mm + 0.65 * rk

    # --- per-trope numbers ---
    sub = s[(s.n_categories >= MIN_TAGS) & s.year.between(2005, 2025)]
    d = s.copy()
    d["log_lists"] = np.log1p(d.mu_list_count)
    d["log_tags"] = np.log1p(d.n_categories)
    d["ybin"] = pd.cut(d.year, [0, 2009, 2014, 2017, 2019, 2021, 2023, 2030]).astype(str)
    cmap = pd.read_csv(D("data", "category_map.csv"))
    tropes = []
    for i, row in t.iterrows():
        k = row.trope_id
        has = W[k] == 1
        trend = {}
        for g in ("KR comics", "CN comics"):
            ss = sub[sub.segment == g]
            grp = W.loc[ss.index, k].groupby(ss.year)
            m, c = grp.mean(), grp.size()
            trend[g] = {int(y): r3(v) for y, v in m.items() if c[y] >= 30}
        segshare = {g: r3(W.loc[s.segment == g, k].mean()) for g in SEGS}
        d["has"] = W[k]
        eff = {}
        for y, kind in (("log_lists", "lists"), ("mu_bayesian_rating", "rating")):
            dd = d.dropna(subset=[y])
            try:
                fit = smf.ols(f"{y} ~ has + log_tags + C(ybin) + C(segment)", data=dd).fit(cov_type="HC1")
                b, se = fit.params["has"], fit.bse["has"]
                if kind == "lists":
                    eff[kind] = [r3(math.expm1(b)), r3(math.expm1(b - 1.96 * se)), r3(math.expm1(b + 1.96 * se))]
                else:
                    eff[kind] = [r3(b), r3(b - 1.96 * se), r3(b + 1.96 * se)]
            except Exception:
                eff[kind] = None
        ex = s[has].sort_values("mu_list_count", ascending=False).head(6)
        members = cmap[cmap.trope_id == k].sort_values("category_series", ascending=False)
        tropes.append({
            "id": k, "label": row.label, "blurb": row.blurb, "share": r3(row.share), "n": int(has.sum()),
            "members": list(members.category.head(14)), "nMembers": int(len(members)),
            "seg": segshare, "trend": trend, "eff": eff,
            "examples": [{"t": r.title, "y": None if pd.isna(r.year) else int(r.year), "ty": r.type} for r in ex.itertuples()],
            "x": r3(xy[i, 0]), "y": r3(xy[i, 1]), "fam": family.get(i, -1),
        })

    # --- named tropes (tags OR synopsis) + synopsis check + rising phrases ---
    named, named_trend, check, phrases = [], {}, [], []
    if os.path.exists(D("data", "named_tropes.csv")):
        F = pd.read_csv(D("data", "named_tropes.csv")).set_index("series_id")
        F = F.reindex(s.index).fillna(0)
        subF = F.loc[sub.index]
        for c in F.columns:
            named.append({"name": c, "share": r3(F[c].mean()),
                          "seg": {g: r3(F.loc[s.segment == g, c].mean()) for g in SEGS}})
            tr = {}
            for g in ("KR comics", "CN comics"):
                ss = sub[sub.segment == g]
                grp = subF.loc[ss.index, c].groupby(ss.year)
                m, cnt = grp.mean(), grp.size()
                tr[g] = {int(y): r3(v) for y, v in m.items() if cnt[y] >= 30}
            named_trend[c] = tr
        named.sort(key=lambda x: -x["share"])
    if os.path.exists(D("results", "synopsis_vs_tags.csv")):
        check = pd.read_csv(D("results", "synopsis_vs_tags.csv")).to_dict("records")
    if os.path.exists(D("results", "rising_phrases.csv")):
        P = pd.read_csv(D("results", "rising_phrases.csv"))
        P = P[P.n_late >= 15].head(40)
        # drop phrases contained in a longer phrase already listed
        keep = []
        for ph in P.itertuples():
            if not any(ph.phrase in k.phrase or k.phrase in ph.phrase for k in keep):
                keep.append(ph)
        phrases = [{"p": k.phrase, "a": r3(k.share_2010_17), "b": r3(k.share_2020_25)} for k in keep[:18]]

    # --- series lookup (title, type, year, trope indexes) ---
    idx = {k: i for i, k in enumerate(ids)}
    look = []
    stg = st[st.trope_id.isin(idx)].groupby("series_id").trope_id.agg(list)
    for sid, r in s.sort_values("mu_list_count", ascending=False).iterrows():
        tl = stg.get(sid)
        if not tl:
            continue
        look.append([r.title, r.type[:2], None if pd.isna(r.year) else int(r.year),
                     sorted(idx[x] for x in tl), int(r.mu_list_count or 0)])

    seg_n = s.segment.value_counts().to_dict()
    payload = {
        "meta": {"n": N, "nTropes": len(ids), "nCats": int(len(cmap)), "segN": {g: int(seg_n.get(g, 0)) for g in SEGS},
                 "built": datetime.date.today().isoformat(), "minTags": MIN_TAGS,
                 "yearMin": int(s.year.min()), "yearMax": int(s.year.max())},
        "tropes": tropes, "edges": edges, "families": families, "named": named, "namedTrend": named_trend, "check": check,
        "phrases": phrases, "series": look,
    }
    html = open(os.path.join(os.path.dirname(__file__), "page_template.html")).read()
    html = html.replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":"), ensure_ascii=False))
    os.makedirs(D("site"), exist_ok=True)
    with open(D("site", "index.html"), "w") as f:
        f.write(html)
    print("site/index.html", round(len(html) / 1e6, 2), "MB;", len(ids), "tropes;", len(edges), "links;", len(look), "series")


if __name__ == "__main__":
    main()
