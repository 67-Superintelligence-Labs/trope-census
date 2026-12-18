"""Step 4: join MangaUpdates details with AniList and write the clean tables.

Outputs (data/):
  series.csv            one row per series: id, title, type, format, country, year, ratings, popularity
  series_categories.csv long table: series_id, category, net_votes (only categories with net votes > 0)
Country rules:
  Manhwa -> KR, Manhua -> CN (MangaUpdates lumps Taiwan/HK in; AniList overrides when matched).
  Novels: AniList countryOfOrigin when a title matches; otherwise the writing system of the
  original-language title (Hangul -> KR, Japanese kana -> JP, Chinese characters only -> CN).
"""
import json, os, re, unicodedata
import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
RAW = os.path.join(ROOT, "data", "raw")


def norm(t):
    if not t:
        return ""
    t = unicodedata.normalize("NFKC", t).lower()
    t = re.sub(r"\((novel|manhwa|manhua|webtoon|light novel|web novel)\)", "", t)
    return re.sub(r"[\W_]+", "", t)


def script_country(titles):
    s = "".join(t or "" for t in titles)
    if re.search(r"[\uac00-\ud7af]", s):
        return "KR"
    if re.search(r"[\u3040-\u30ff]", s):
        return "JP"
    if re.search(r"[\u4e00-\u9fff]", s):
        return "CN"
    return None


def load_anilist():
    idx = {}
    for line in open(os.path.join(RAW, "anilist.jsonl")):
        m = json.loads(line)
        kind = "novel" if m["format"] == "NOVEL" else "comic"
        names = [m["title"].get(k) for k in ("romaji", "english", "native")] + (m.get("synonyms") or [])
        for n in names:
            k = norm(n)
            if len(k) >= 4:
                idx.setdefault((kind, k), []).append(m)
    return idx


def main():
    al = load_anilist()
    rows, cats, seen, syn = [], [], set(), []

    def records():
        # newest fetch (with synopses) first; older records without synopses only fill gaps
        for f in ("mu_details.jsonl", "mu_details_nodesc.jsonl"):
            if os.path.exists(os.path.join(RAW, f)):
                for line in open(os.path.join(RAW, f)):
                    yield json.loads(line)

    for r in records():
        sid = r["series_id"]
        if sid in seen:
            continue
        seen.add(sid)
        kind = "novel" if r["type"] == "Novel" else "comic"
        titles = [r["title"]] + (r.get("associated") or [])
        # AniList match: any title, same kind; only accept if all candidates agree on one id
        cands = {}
        for t in titles:
            for m in al.get((kind, norm(t)), []):
                cands[m["id"]] = m
        m = next(iter(cands.values())) if len(cands) == 1 else None
        if r["type"] == "Manhwa":
            country = "KR"
        elif r["type"] == "Manhua":
            country = m["countryOfOrigin"] if m and m["countryOfOrigin"] in ("CN", "TW") else "CN"
        else:
            country = (m["countryOfOrigin"] if m else None) or script_country(titles)
        lists = r.get("lists") or {}
        year = pd.to_numeric(r.get("year"), errors="coerce")
        rows.append({
            "series_id": sid, "title": r["title"], "type": r["type"], "country": country,
            "year": year, "status_completed": r.get("completed"), "licensed": r.get("licensed"),
            "has_anime": r.get("anime"),
            "mu_bayesian_rating": r.get("bayesian_rating"), "mu_rating_votes": r.get("rating_votes"),
            "mu_list_count": sum(v for v in lists.values() if isinstance(v, int)),
            "mu_reading": lists.get("reading"), "mu_completed_lists": lists.get("complete"),
            "mu_dropped_lists": lists.get("unfinished"),
            "anilist_id": m["id"] if m else None, "anilist_popularity": m["popularity"] if m else None,
            "anilist_score": m["averageScore"] if m else None,
            "genres": "|".join(r.get("genres") or []),
            "n_categories": sum(1 for c in r["categories"] if c["v"] > 0),
        })
        if r.get("description"):
            syn.append({"series_id": sid, "description": r["description"]})
        for c in r["categories"]:
            if c["v"] > 0:
                cats.append({"series_id": sid, "category": c["c"], "net_votes": c["v"]})
    s = pd.DataFrame(rows)
    s.to_csv(os.path.join(ROOT, "data", "series.csv"), index=False)
    pd.DataFrame(cats).to_csv(os.path.join(ROOT, "data", "series_categories.csv"), index=False)
    # synopses are MangaUpdates' text: kept in data/raw (not committed), used only for analysis
    pd.DataFrame(syn).to_csv(os.path.join(RAW, "synopses.csv"), index=False)
    print(len(s), "series;", len(cats), "category rows")
    print(s.groupby(["type", "country"], dropna=False).size())
    print("AniList matched:", s.anilist_id.notna().mean().round(3))


if __name__ == "__main__":
    main()
