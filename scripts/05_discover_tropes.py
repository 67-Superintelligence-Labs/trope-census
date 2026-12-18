"""Step 5: derive the trope list from the works themselves.

No hand-picked trope list. Instead:
 1. Keep every MangaUpdates category that sits on enough series (MIN_SERIES) and is about the
    story (a short stoplist drops format/publishing tags such as "Full Color" or "Adapted to Anime").
 2. Link two categories when they co-occur far more than chance (normalized PMI >= NPMI_MIN,
    and at least MIN_CO shared series).
 3. Split that network into communities (Louvain, fixed seed). Each community is one trope,
    e.g. {Regression, Regressor Protagonist, Time Rewind, Second Chance ...}.
 4. A series has a trope when it carries at least `need` of the trope's categories
    (1 for small groups, 2 for groups of 5+), so big loose groups don't swallow everything.
Outputs: data/tropes.csv, data/series_tropes.csv, data/category_map.csv
"""
import os, re, math
import numpy as np, pandas as pd, networkx as nx

ROOT = os.path.join(os.path.dirname(__file__), "..")
MIN_SERIES = 40      # floor; the real cutoff is max(MIN_SERIES, MIN_SHARE * number of series)
MIN_SHARE = 0.008
MIN_CO = 15
NPMI_MIN = 0.22
RESOLUTION = 1.6
SEED = 67
MAX_SIZE = 12        # biggest allowed trope, in tags
SINGLE_MIN = 0.04    # a lone tag needs to be on 4% of series to count as a trope

META = re.compile(r"^(Adapted to|Based on|Full Color|Webtoon|Award|Long Strip|Anthology|Collection"
                  r"|Doujinshi|Color|Colou?red|Published|Licensed|Translated|Cover|Artist|Animal Characteristics?$"
                  r"|21st Century|20th Century|Elaborate Art|Beautiful Artwork|Manhwa|Manhua|Web Novel"
                  r"|Light Novel|Korean|Chinese|Japanese|Korea$|South Korea$|China$|Japan$"
                  r"|Axed|Short Story|Oneshot|Completed|Hiatus|Official English|Censored|Remake|Sequel|Spin-?off|Art Style|Rushed Ending|Time Skip In Final)", re.I)


# Not story tropes: physical-appearance descriptors and explicit sex-act tags. Left out of trope
# building (they are still in the dataset); the write-up says so.
NOT_TROPE = re.compile(
    r"(Haired|Eyed|Skinned|Breast|Big Ass|Big Penis|Height Difference|Muscular|Tattoo|Beauty Mark|Glasses-Wearing"
    r"|Pierc|Freckle|Scar/s$|Short Female|Tall |Chubby|Fat |Abs$"
    r"|Intercourse|Sex$|Sex |Fellatio|Blowjob|Cunnilingus|Handjob|Fingering|Paizuri|Titjob|Deepthroat|Masturbat"
    r"|Nipple|Doggy|Threesome|Orgy|Anal |Nudity|Uncensored|Exhibitionism|Voyeur|Breastfeeding|Lust$|Sex Addict"
    r"|Multiple Sexual|Sexually Active|Rough Sex|Caught in the Act|Bondage|BDSM|Sex Toy|Creampie|Lactation"
    r"|Ahegao|Virgin|Erotic|Smut|Porn|Penis|Vagina|Ecchi|Panty|Underwear|Kissing$|Blindfold|Spanking|Aphrodisiac"
    r"|Sex Slave|Netorare|NTR|Fetish|Dildo|Vibrator|Condom|Gang Rape|Tentacle|Group Sex|Pervert|Lewd|Seduc|Sexy|Lingerie|Naked"
    r"|Anilingus|Bukkake|Squirting|Penetration|Position$|Borderline H|Horny|Milf|Sexual Fantasy|Wet Dream|Insatiable|Netori"
    r"|Sadomasochism|Dominant Male Lead|Shameless)", re.I)


def split(G, comms, depth=0):
    """Re-split any community bigger than MAX_SIZE tags, with a higher resolution, so tropes stay tight."""
    out = []
    for c in comms:
        if len(c) <= MAX_SIZE or depth >= 4:
            out.append(set(c)); continue
        sub = G.subgraph(c)
        parts = nx.community.louvain_communities(sub, weight="weight", resolution=RESOLUTION * (1.6 ** (depth + 1)), seed=SEED)
        if len(parts) == 1:
            out.append(set(c)); continue
        out += split(G, parts, depth + 1)
    return out


def main():
    sc = pd.read_csv(os.path.join(ROOT, "data", "series_categories.csv"))
    n = sc.series_id.nunique()
    freq = sc.category.value_counts()
    cut = max(MIN_SERIES, MIN_SHARE * n)
    keep = [c for c, f in freq.items() if f >= cut and not META.search(c) and not NOT_TROPE.search(c)]
    print(f"tag cutoff {cut:.0f} series; left out as non-story tags:", sum(1 for c, f in freq.items() if f >= cut and NOT_TROPE.search(c)))
    sc = sc[sc.category.isin(keep)]
    X = pd.crosstab(sc.series_id, sc.category).clip(upper=1)
    M = X.to_numpy(dtype=np.float32)
    co = M.T @ M
    p = M.mean(0)
    cats = list(X.columns)
    G = nx.Graph()
    G.add_nodes_from(cats)
    for i in range(len(cats)):
        for j in range(i + 1, len(cats)):
            c = co[i, j]
            if c < MIN_CO:
                continue
            pij = c / n
            npmi = math.log(pij / (p[i] * p[j])) / -math.log(pij)
            if npmi >= NPMI_MIN:
                G.add_edge(cats[i], cats[j], weight=npmi)
    comms = split(G, nx.community.louvain_communities(G, weight="weight", resolution=RESOLUTION, seed=SEED))
    # a lone tag is only a trope if it is common on its own
    comms = [c for c in comms if len(c) > 1 or freq[next(iter(c))] >= SINGLE_MIN * n]
    comms = sorted(comms, key=lambda c: -freq[list(c)].sum())
    trows, cmap, st = [], [], []
    for k, c in enumerate(comms):
        members = sorted(c, key=lambda x: -freq[x])
        need = 1 if len(members) < 5 else 2
        has = (X[members].sum(axis=1) >= need)
        tid = f"T{k:02d}"
        trows.append({"trope_id": tid, "auto_label": " / ".join(members[:3]), "n_categories": len(members),
                      "need": need, "n_series": int(has.sum()), "share": has.sum() / n,
                      "members": "; ".join(members)})
        cmap += [{"category": m, "trope_id": tid, "category_series": int(freq[m])} for m in members]
        st += [{"series_id": s, "trope_id": tid} for s in has[has].index]
    t = pd.DataFrame(trows)
    t.to_csv(os.path.join(ROOT, "data", "tropes.csv"), index=False)
    pd.DataFrame(cmap).to_csv(os.path.join(ROOT, "data", "category_map.csv"), index=False)
    pd.DataFrame(st).to_csv(os.path.join(ROOT, "data", "series_tropes.csv"), index=False)
    print(f"{n} series, {len(keep)} categories kept, {G.number_of_edges()} links, {len(comms)} tropes")
    pd.set_option("display.width", 250, "display.max_colwidth", 140)
    print(t[["trope_id", "n_categories", "n_series", "auto_label"]].to_string())


if __name__ == "__main__":
    main()
