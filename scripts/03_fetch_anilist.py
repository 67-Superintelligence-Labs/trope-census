"""Step 3: pull Korean/Chinese comics and all novels from AniList (country, popularity, tags).

Used to (a) give each MangaUpdates series a country of origin, mainly for novels,
and (b) add AniList popularity/score as a second popularity measure.
AniList currently allows 30 requests/minute; we stay under it. Output: data/raw/anilist.jsonl.
"""
import json, os, sys, time, urllib.request

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "anilist.jsonl")
Q = """query($page:Int,$country:CountryCode,$format:MediaFormat,$after:FuzzyDateInt,$before:FuzzyDateInt){
 Page(page:$page,perPage:50){ pageInfo{hasNextPage}
  media(type:MANGA,countryOfOrigin:$country,format:$format,startDate_greater:$after,startDate_lesser:$before,sort:ID){
   id idMal title{romaji english native} synonyms format countryOfOrigin
   startDate{year} popularity favourites averageScore meanScore isAdult
   genres tags{name rank isMediaSpoiler} } } }"""
# AniList stops paging at 5,000 results per query, so split by start-year range.
# Series with no start date on AniList are not included.
YEAR_EDGES = [1900, 2000, 2010, 2015, 2018, 2020, 2021, 2022, 2023, 2024, 2025, 2030]
BASE_SLICES = [{"country": "KR"}, {"country": "CN"}, {"country": "TW"},
               {"country": "JP", "format": "NOVEL"}]
SLICES = [{**b, "after": a * 10000, "before": z * 10000}
          for b in BASE_SLICES for a, z in zip(YEAR_EDGES, YEAR_EDGES[1:])]


def post(vars_, tries=6):
    body = json.dumps({"query": Q, "variables": vars_}).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request("https://graphql.anilist.co", data=body,
                headers={"Content-Type": "application/json", "Accept": "application/json",
                         "User-Agent": "trope-census-research/0.1"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            wait = int(e.headers.get("Retry-After", 60)) if e.code == 429 else 10 * (i + 1)
            print("http", e.code, "waiting", wait, file=sys.stderr); time.sleep(wait)
        except Exception as e:
            print("err", e, file=sys.stderr); time.sleep(10 * (i + 1))
    raise RuntimeError(vars_)


def main():
    # Resumable: slices listed in OUT.done are skipped; already-saved ids are not rewritten.
    done_path = OUT + ".done"
    done = set(open(done_path).read().splitlines()) if os.path.exists(done_path) else set()
    seen = set()
    if os.path.exists(OUT):
        seen = {json.loads(l)["id"] for l in open(OUT)}
    with open(OUT, "a") as out, open(done_path, "a") as dn:
        for s in SLICES:
            if json.dumps(s, sort_keys=True) in done:
                continue
            page = 1
            while True:
                d = post({**s, "page": page})["data"]["Page"]
                for m in d["media"]:
                    if m["id"] in seen:
                        continue
                    seen.add(m["id"])
                    out.write(json.dumps(m) + "\n")
                time.sleep(2.2)
                if not d["pageInfo"]["hasNextPage"]:
                    break
                page += 1
            out.flush(); dn.write(json.dumps(s, sort_keys=True) + "\n"); dn.flush()
            print(s, "pages", page, flush=True)


if __name__ == "__main__":
    main()
