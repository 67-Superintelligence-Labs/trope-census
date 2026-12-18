"""Step 7: tropes in the synopses (the official blurbs), as a second signal next to reader tags.

Two parts:
 A. Detectors for the familiar trope names (regression, system window, villainess, murim ...),
    written as text patterns. Used to check reader tags: how often does a blurb clearly say
    "returned to the past" while nobody tagged Regression? (= what the tags miss)
 B. Rising phrases, with no list given in advance: 2-3 word phrases whose share of comic
    synopses grew most between 2010-17 and 2020-25.
Synopses stay in data/raw (not committed); only counts and phrases are written to results/.
"""
import os, re, collections
import numpy as np, pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
D = lambda *p: os.path.join(ROOT, *p)

DETECT = {
    "Regression": r"\b(regress\w*|return(s|ed|ing)? to the past|(goes|went|sent|travel(l?ed|s)?) back in time|"
                  r"(\d+|several|ten|twenty) years (into the past|earlier)|second chance at life|rewind\w*|"
                  r"woke up (in|as) (his|her) (younger|\d+-year-old)|back to (when|the day|the time))",
    "Reincarnation": r"\b(reincarnat\w*|reborn|rebirth|next life|past life)",
    "Transmigration / possession": r"\b(transmigrat\w*|possess(ed|es|ing)? (the|a) body|woke up in the body|"
                                   r"inside (a|the|my|her|his) (novel|book|game|web ?novel)|"
                                   r"(became|become|becomes) (the|a|an) (extra|villain\w*|side character))",
    "System / status window": r"\b(status window|system (message|window|notification)|the system|"
                              r"\[system|quest(s)? (window|reward)|level(s|ed|ing)? up|stat points?|skill points?)",
    "Villainess": r"\b(villainess|villain(ous)? (lady|daughter|saintess)|antagonist (lady|daughter))",
    "Hunters & gates": r"\b((s|a|b|c|d|e|f)-rank hunters?|hunters? (association|guild|license)|\bawakeners?\b|"
                       r"gates? (appeared|opened|to another)|dungeon breaks?|(became|become|becomes|is) an? hunter)",
    "Dungeons": r"\bdungeons?\b",
    "Towers": r"\b(tower (of|climb\w*)|climb(s|ed|ing)? the tower|floor \d+|\d+(st|nd|rd|th) floor)",
    "Murim": r"\b(murim|martial (world|alliance|arts? world)|jianghu|wulin|sect leader|heavenly demon|"
             r"demonic cult|righteous faction)",
    "Cultivation": r"\b(cultivat\w*|immortal(s|ity)?|dao\b|qi\b|spiritual root|foundation establishment|golden core)",
    "Academy": r"\b(academy|magic school)",
    "Constellations": r"\b(constellations?|sponsor(s|ed)?)\b",
    "Revenge": r"\b(reveng\w*|veng\w*)",
    "Isekai / other world": r"\b(another world|other world|isekai|summoned to|transported to)",
    "Contract marriage": r"\b(contract(ual)? (marriage|relationship|husband|wife)|marriage contract)",
    "Apocalypse": r"\b(apocalyp\w*|end of the world|zombies?)",
}
# reader-tag categories that mean the same thing (for the agreement check)
TAGS = {
    "Regression": ["Regression", "Regressor Protagonist", "Regressed Female Lead", "Regressed Male Lead", "Time Rewind"],
    "Reincarnation": ["Reincarnation", "Reincarnated in Another World", "Reincarnated in a Book World"],
    "Transmigration / possession": ["Transmigration", "Transmigrated into a Book World", "Transmigrated as the Villain/ess",
                                    "Transmigrated as a Side/Extra/Mob Character", "Body Possession"],
    "System / status window": ["System", "Level System", "Game Elements", "Status Window"],
    "Villainess": ["Villainess/es", "Reincarnated as the Villain/ess", "Transmigrated as the Villain/ess"],
    "Hunters & gates": ["Hunter/s", "Gate/s", "Awakening"],
    "Dungeons": ["Dungeon/s", "Dungeon/s Exploring"],
    "Towers": ["Tower/s", "Tower Climbing"],
    "Murim": ["Murim", "Martial Arts"],
    "Cultivation": ["Cultivation"],
    "Academy": ["Academy", "Battle Academy", "Military Academy"],
    "Constellations": ["Constellations"],
    "Revenge": ["Revenge"],
    "Isekai / other world": ["Isekai", "Transported to Another World", "Reincarnated in Another World"],
    "Contract marriage": ["Contract Marriage", "Contractual Relationship"],
    "Apocalypse": ["Apocalypse", "Post-Apocalyptic", "Zombie/s"],
}


def clean(t):
    """Keep only the story blurb: drop the link/publisher/translation sections MangaUpdates appends."""
    t = str(t)
    # cut at the first section of links, e.g. "**Original Webtoon:**", "[Original Manhua](...)", "Links:"
    t = re.split(r"\n\s*(\*\*|\[|•|-\s*\[|Original|Official|Links?:|Raw|Source|Note:|Also)", t, maxsplit=1)[0]
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)      # markdown links -> text
    t = re.sub(r"https?://\S+|www\.\S+", " ", t)
    t = re.sub(r"<[^>]+>|[*_#>]", " ", t)
    t = re.sub(r"\(Source:.*?\)|From [A-Z][\w .&-]*:\s", " ", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip().lower()


def main():
    s = pd.read_csv(D("data", "series.csv")).set_index("series_id")
    syn = pd.read_csv(D("data", "raw", "synopses.csv")).drop_duplicates("series_id").set_index("series_id")
    syn["text"] = syn.description.map(clean)
    sc = pd.read_csv(D("data", "series_categories.csv"))
    tagsets = sc.groupby("series_id").category.agg(set)
    s = s.join(syn[["text"]], how="left")
    s["text"] = s.text.fillna("")
    has_syn = s.text.str.len() > 80   # the tags-vs-synopsis check only uses series with a real blurb
    rows, flags = [], {}
    for name, pat in DETECT.items():
        rx = re.compile(pat)
        txt = s.text.map(lambda t: bool(rx.search(t)))
        tag = s.index.map(lambda i: bool(tagsets.get(i, set()) & set(TAGS[name])))
        tag = pd.Series(tag, index=s.index)
        flags[name] = txt | tag
        t2, g2 = txt[has_syn], tag[has_syn]
        rows.append({"trope": name, "synopsis_mentions": int(t2.sum()), "tagged": int(g2.sum()),
                     "both": int((t2 & g2).sum()),
                     "synopsis_but_not_tagged": int((t2 & ~g2).sum()),
                     "tagged_but_not_in_synopsis": int((g2 & ~t2).sum()),
                     "either_share": float((t2 | g2).mean()), "n_with_synopsis": int(has_syn.sum())})
    R = pd.DataFrame(rows).sort_values("either_share", ascending=False)
    R.to_csv(D("results", "synopsis_vs_tags.csv"), index=False)
    F = pd.DataFrame(flags).astype(int)
    F.index.name = "series_id"
    F.to_csv(D("data", "named_tropes.csv"))  # tag OR synopsis, per series, for the familiar names
    print(f"{int(has_syn.sum())} synopses of {len(s)} series"); print(R.to_string(index=False))

    # B. rising phrases (comics only)
    c = s[has_syn & s.type.isin(["Manhwa", "Manhua"]) & s.year.between(2010, 2025)]
    stop = set("the a an and or of to in on at for with by from his her their its is are was were be "
               "he she they it this that as who but not has have had into when after one all what "
               "will can him them only out about up more than also which while her own "
               # filler that says nothing about the story
               "must why you your there no none other feels like something far very i i'm me my we our "
               "just so do does did now then how where any every even ever still decide navigate going "
               "there's isn't can't don't what's".split())

    def grams(t):
        w = re.findall(r"[a-z][a-z'-]+", t)
        out = set()
        for n in (2, 3):
            for i in range(len(w) - n + 1):
                g = w[i:i + n]
                if g[0] in stop or g[-1] in stop:
                    continue
                out.add(" ".join(g))
        return out
    G = c.text.map(grams)
    early, late = c.year <= 2017, c.year >= 2020
    ce, cl = collections.Counter(), collections.Counter()
    for g in G[early]: ce.update(g)
    for g in G[late]: cl.update(g)
    ne, nl = early.sum(), late.sum()
    out = []
    publisher = re.compile(r"\b(webtoons?|naver|kakao|line|tapas|tappytoon|lezhin|bilibili|piccoma|manta|ridi|bomtoon|"
                           r"toomics|mangatoon|qq|kuaikan|series|comico|daum|published|serialized|translation|english|official)\b")
    for g, k in cl.items():
        if k < 15 or publisher.search(g):
            continue
        pe, pl = (ce[g] + 1) / (ne + 2), k / nl
        out.append({"phrase": g, "share_2010_17": ce[g] / ne, "share_2020_25": pl, "ratio": pl / pe, "n_late": k})
    P = pd.DataFrame(out, columns=["phrase", "share_2010_17", "share_2020_25", "ratio", "n_late"])
    P = P.sort_values("ratio", ascending=False)
    P.to_csv(D("results", "rising_phrases.csv"), index=False)
    print(f"\nrising phrases (early n={ne}, late n={nl}):"); print(P.head(30).to_string(index=False))


if __name__ == "__main__":
    main()
