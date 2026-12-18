# The trope census

A census of tropes across 18,337 manhwa, manhua and web novels. The tropes were not written by hand: they come out of the reader tags, grouped by which ones land on the same series.

[`REPORT.md`](REPORT.md) is the write-up, with the charts and the caveats.

## Pipeline

| Script | What it does |
|---|---|
| `01_list_series.py` | Lists every Manhwa, Manhua and Novel entry on the MangaUpdates API, split by year to stay under the 10,000-result search cap |
| `02_fetch_details.py N` | Fetches reader-voted categories, reader-list counts and synopses for series with at least N ratings, most-rated first, resumable |
| `03_fetch_anilist.py` | Fetches Korean, Chinese and Taiwanese comics and Japanese novels from AniList for country of origin, resumable |
| `04_build_dataset.py` | Joins the fetches into the per-series tables |
| `05_discover_tropes.py` | Builds the trope list from the works: reader tags that land together far above chance are grouped into tropes by network community detection |
| `06_analyze.py` | Writes the static charts in `charts/` and the result tables in `results/` |
| `07_synopsis_tropes.py` | Finds classic trope names in synopses as a check on reader tags, and finds rising synopsis phrases |
| `08_build_page.py` | Builds a self-contained interactive page from `page_template.html` |

Two tags are linked when at least 15 series carry both and they score 0.22 or more on normalized pointwise mutual information. The resulting network splits into communities, and each community is a trope. A series carries the trope when it has the community's tags: one for small communities, two for larger ones. Appearance tags, explicit-content tags and publishing tags are excluded, since they describe the book rather than what happens in it.

## What is in this repository

| Path | Contents |
|---|---|
| `results/` | The aggregate tables behind the report: prevalence, prevalence by segment, trends by year, co-occurrence lift, popularity effects, synopsis-against-tags, rising phrases |
| `charts/` | The static charts in the report |
| `data/tropes.csv` | The 92 data-built tropes, their member tags and their shares |
| `data/trope_names.csv` | The names and one-line descriptions given to each trope |
| `data/category_map.csv` | Which reader tag belongs to which trope, with per-tag series counts |
| `scripts/` | The pipeline above |

## What is not in this repository

The per-series tables are left out. They are a bulk extract of the MangaUpdates database rather than derived statistics, and republishing them is not ours to do. That covers `data/series.csv`, `data/series_categories.csv`, `data/series_tropes.csv`, `data/named_tropes.csv` and the interactive page built by `08_build_page.py`, which embeds the per-series index. Raw API downloads and synopsis text are also left out.

The scripts rebuild all of it from the two public APIs. Both were called slowly, inside their published rate limits.

## Status

Unpublished and not peer reviewed. Everything here comes from reader tags and official synopses; no chapters were read. The findings are associations between tags, and none of them show that one thing causes another.
