"""Step 2: fetch full records (user-voted categories, list counts) for each listed series.

Usage: python 02_fetch_details.py MIN_RATING_VOTES
Only series with at least MIN_RATING_VOTES ratings are fetched: below that, category tags are
usually missing or a single person's guess. Output: data/raw/mu_details.jsonl. Resumable.
"""
import json, os, sys, time, urllib.request, urllib.error

BASE = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
LIST = os.path.join(BASE, "mu_list.jsonl")
OUT = os.path.join(BASE, "mu_details.jsonl")
DELAY = 0.25

KEEP = ["series_id", "title", "type", "year", "bayesian_rating", "rating_votes", "status",
        "completed", "licensed", "last_updated"]


def get(sid, tries=5):
    url = f"https://api.mangaupdates.com/v1/series/{sid}"
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "trope-census-research/0.1"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(5 * (i + 1))
        except Exception:
            time.sleep(5 * (i + 1))
    return None


def trim(r):
    o = {k: r.get(k) for k in KEEP}
    o["associated"] = [a.get("title") for a in r.get("associated", [])]
    o["genres"] = [g["genre"] for g in r.get("genres", [])]
    o["categories"] = [{"c": c["category"], "v": c.get("votes", 0),
                        "up": c.get("votes_plus", 0), "down": c.get("votes_minus", 0)}
                       for c in r.get("categories", [])]
    o["publishers"] = [{"name": p.get("publisher_name"), "type": p.get("type")}
                       for p in r.get("publishers", [])]
    o["lists"] = (r.get("rank") or {}).get("lists")
    o["anime"] = bool((r.get("anime") or {}).get("start"))
    o["description"] = r.get("description")  # synopsis, for text-based trope detection (kept out of the repo)
    return o


def main():
    min_votes = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    seen = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            seen.add(json.loads(line)["series_id"])
    todo, ids = [], set()
    for line in open(LIST):
        r = json.loads(line)
        sid = r["series_id"]
        if sid in ids or sid in seen or (r.get("rating_votes") or 0) < min_votes:
            continue
        ids.add(sid); todo.append((r.get("rating_votes") or 0, sid))
    todo.sort(reverse=True)  # most-rated first, so a partial run is still useful
    print("to fetch:", len(todo), flush=True)
    with open(OUT, "a") as out:
        for i, (_, sid) in enumerate(todo):
            r = get(sid)
            time.sleep(DELAY)
            if r:
                out.write(json.dumps(trim(r)) + "\n")
            if i % 100 == 0:
                out.flush(); print(i, flush=True)


if __name__ == "__main__":
    main()
