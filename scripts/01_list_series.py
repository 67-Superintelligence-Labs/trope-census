"""Step 1: list every Manhwa, Manhua and Novel on MangaUpdates.

The search endpoint caps results at 10,000 per query, so we split by type and start year.
Output: data/raw/mu_list.jsonl (one search record per line). Resumable.
"""
import json, os, sys, time, urllib.request

API = "https://api.mangaupdates.com/v1/series/search"
TYPES = ["Manhwa", "Manhua", "Novel"]
YEARS = list(range(1980, 2027))
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "mu_list.jsonl")
DONE = OUT + ".done"
DELAY = 1.0  # seconds between requests; be polite


def post(body, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(API, data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json",
                                                  "User-Agent": "trope-census-research/0.1"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # network hiccup or 5xx: back off
            print("retry", body, e, file=sys.stderr)
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"failed: {body}")


def main():
    done = set(open(DONE).read().split()) if os.path.exists(DONE) else set()
    with open(OUT, "a") as out, open(DONE, "a") as dn:
        for t in TYPES:
            for y in YEARS:
                key = f"{t}:{y}"
                if key in done:
                    continue
                page, n = 1, 0
                while True:
                    d = post({"type": [t], "year": str(y), "perpage": 100, "page": page})
                    time.sleep(DELAY)
                    res = d.get("results", [])
                    for r in res:
                        rec = r["record"]
                        rec.pop("description", None); rec.pop("image", None)
                        out.write(json.dumps(rec) + "\n")
                    n += len(res)
                    if len(res) < 100 or n >= d.get("total_hits", 0) or n >= 10000:
                        break
                    page += 1
                if d.get("total_hits", 0) > 10000:
                    print("WARNING over cap", key, file=sys.stderr)
                out.flush(); dn.write(key + "\n"); dn.flush()
                print(key, n, flush=True)


if __name__ == "__main__":
    main()
