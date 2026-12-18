"""Human-readable names for data-built tropes and trope families.

The data decides which tags form a trope; this only puts a readable name on the result.
Rules live in data/trope_names.csv (key, label, blurb, keep): a trope takes the first rule,
in file order, whose key tag is one of its member tags. Rules are keyed by tags rather than
trope ids, so names survive re-running the discovery step on more data.
"""
import os
import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")

# family name -> trope labels that signal it. A family takes the name with the most matches.
FAMILY_RULES = [
    ("Power fantasy", {"Game system", "Dungeons & hunters", "Overpowered from chapter one", "Weak to strong",
                       "Murim & cultivation", "Swords & fighters", "Monsters & superpowers", "Regression",
                       "Hidden power", "Heroes & demon lords", "Male protagonist", "Strong male lead", "VR game"}),
    ("Romance fantasy", {"Villainess", "Reborn as the villainess", "Possessed the villain", "The duke", "Nobility",
                         "European-style setting", "Royalty & prophecy", "Court politics", "The crown prince",
                         "Raising a child", "Doting family", "Trapped in a novel", "Saints & curses"}),
    ("Romance", {"Misunderstandings", "Love triangle", "Childhood friends", "Confession", "She falls first",
                 "He falls first", "Slow burn", "Enemies to lovers", "Exes", "Living together", "Beautiful leads"}),
    ("Boys' love", None),  # any label starting with "BL:"
    ("Dark romance", {"Obsessive love", "Possessive lover", "Captivity", "Twisted romance", "Sexual violence",
                      "Yandere", "Dubious consent", "Infidelity", "Cheating spouses"}),
    ("Crime & thriller", {"Murder & crime", "Psychopaths", "Gangsters", "Violence", "Assassins", "Drugs"}),
    ("Trauma & family drama", {"Trauma", "Grief & suicide", "Abusive family", "Childhood trauma", "Abused protagonist",
                               "Abuse & flashbacks", "Guilt & loss", "The past catches up", "A lost mother", "Revenge"}),
    ("Isekai & magic", {"Isekai", "Transported to another world", "Magic & academies", "Reincarnation",
                        "Fantasy world", "Dragons", "Gods", "Demons & possession", "Transmigrated as an extra"}),
    ("Court intrigue", {"Royalty & prophecy", "Court politics", "Empires & illegitimate heirs", "Imperial China",
                        "Conspiracy & poison", "Power struggle", "Princesses & succession", "Arranged marriage",
                        "Princes & social gaps", "Assassins", "Knights", "Masters & servants"}),
    ("School & work", {"High school", "University", "Office life", "Office romance", "Teacher & student",
                       "Bullying", "Showbiz", "Modern adults"}),
]


def load_rules():
    p = os.path.join(ROOT, "data", "trope_names.csv")
    return pd.read_csv(p).fillna({"blurb": ""}) if os.path.exists(p) else None


def name_tropes(t):
    """t: tropes.csv dataframe (trope_id, members, auto_label, ...). Adds label, blurb, keep."""
    rules = load_rules()
    labels, blurbs, keeps, used = [], [], [], set()
    for row in t.itertuples():
        members = [m.strip() for m in str(row.members).split(";")]
        hit = None
        if rules is not None:
            # walk the group's own tags in order (strongest first), so the name
            # describes what the group is mostly about, not a minor member
            by_key = {r.key: r for r in reversed(list(rules.itertuples()))}
            generic = {"Male Protagonist", "Female Protagonist"}
            order = [m for m in members if m not in generic] or members
            for m in order:
                if m in by_key:
                    hit = by_key[m]
                    break
        if hit is not None:
            lab, bl, kp = hit.label, hit.blurb, int(hit.keep)
        else:
            lab, bl, kp = " & ".join(m.split("/")[0].strip() for m in members[:2]), "", 1
        if lab in used:  # two groups landed on one name: add the group's own top tag
            lab = f"{lab} ({members[0].split('/')[0].strip()})"
        used.add(lab)
        labels.append(lab); blurbs.append(bl); keeps.append(kp)
    return t.assign(label=labels, blurb=blurbs, keep=keeps)


def name_families(fams, labels):
    """fams: list of sets of trope indexes; labels: list of trope labels. Returns one name per family."""
    names, used = [], set()
    for c in fams:
        labs = {labels[i] for i in c}
        scored = []
        for k, (name, sig) in enumerate(FAMILY_RULES):
            score = sum(1 for l in labs if l.startswith("BL:")) if sig is None else len(labs & sig)
            scored.append((-score, k, name))
        scored.sort()
        pick = next((n for s, _, n in scored if s < 0 and n not in used), None)
        if pick is None:
            pick = sorted(c, key=lambda i: i)[0]
            pick = f"{labels[pick]} & co."
        used.add(pick); names.append(pick)
    return names
