# The Trope Census: what's actually in manhwa, manhua and web novels

*67 Superintelligence Labs · Episode 1 · December 2026*

Most of these stories feel familiar: someone regresses, reincarnates, or wakes up inside a novel as the villainess. We wanted numbers on how common each trope is, when it took off, where it comes from, and whether readers follow it. So we counted about 18,300 series.

**The short version**

1. **The romance-fantasy wave is the biggest shift.** Among new manhwa, European-style settings went from about 2% (2010–14) to about 25% (2020–24). Nobility and female protagonists followed the same curve.
2. **Isekai, regression and "trapped in a novel" all took off around 2019–2021.** Isekai went from about 2% of new manhwa to about 15%. Regression went from near zero to about 12% at its peak.
3. **School stories, "special abilities" and "character growth" shrank.** High-school manhwa went from about 23% to about 8% of new series.
4. **Cultivation is Chinese.** It's in 17% of manhua and 26% of Chinese web novels, against 1% of manhwa.
5. **Some tropes come with more readers.** Strong male leads, genius strategists and "overpowered from chapter one" protagonists are on 50–70% more reading lists than comparable series. Modern-day adult romances and reunion stories are on about 10–15% fewer.
6. **Tags miss things.** Searching the official synopses finds 46% more series for the classic tropes than reader tags alone. Reincarnation and cultivation are the most under-tagged.

---

## Where the data comes from

| | |
|---|---|
| **Series** | Every manhwa, manhua and novel on the [MangaUpdates API](https://api.mangaupdates.com) with at least 3 reader ratings: 18,337 series (12,305 manhwa, 4,471 manhua, 1,561 novels) |
| **Per series** | Reader-voted tags (MangaUpdates calls them categories), genres, start year, Bayesian rating, the number of readers with it on a list, and the official synopsis |
| **Country** | From the [AniList API](https://anilist.co/graphiql), matched on title for about 80% of series. Otherwise from format (manhwa = Korea, manhua = China) or the script the title is written in |
| **Not used** | **NovelUpdates.** It sits behind a Cloudflare challenge, so we couldn't read its robots.txt or terms. We didn't try to get around that. As a result, Korean and Chinese web novels are a thin slice: 181 and 320 series |

Both APIs were called slowly, within their published rate limits.

## How the tropes were found (nobody picked them)

There was no hand-made trope list.

1. **Linking tags.** Tags that appear on enough series were linked when they show up on the same series far more often than chance.
2. **Tags become tropes.** That network splits into tight groups. Each group is a trope, and a series carries it when it has the group's tags (one tag for small groups, two for larger ones).
3. **Tropes become families.** The tropes then cluster into families (Romance fantasy, Power fantasy, Boys' love, Court intrigue, and so on).
4. **What we left out.** Appearance tags (hair color and the like), explicit-content tags and publishing tags (such as "Axed" or "Official English") are not story tropes, so they're excluded.

The result is **92 tropes**. The names are ours (`data/trope_names.csv`), but what's in each group comes from the data.

The "classic" tropes people search by name (regression, system windows, towers, constellations and so on) are checked separately. They count as present if they appear in the tags or the synopsis.

## Findings

### 1. What's common
![Prevalence](charts/01_prevalence.png)

The most common groups are the broad ones: beautiful leads (11% of all series), nobility, European-style settings, strong female leads, revenge. These shares are of *all* 18,337 series, including thinly tagged ones, so they undercount. Among the 8,294 series with 10 or more tags, each trope is roughly twice as common.

### 2. Where each trope lives
![By segment](charts/02_by_segment.png)

| Trope | Manhwa | Manhua | JP novels |
|---|---|---|---|
| European-style setting | 10% | 1% | — |
| Cultivation (classic) | 1% | 17% | 1% |
| Isekai (classic) | 7% | 9% | 23% |

Isekai is still a Japanese light-novel staple. Korean comics own the romance-fantasy palace; Chinese comics own cultivation.

### 3. What rose and fell
![Trends](charts/03_trends.png)

These figures are for new manhwa with 10 or more tags, by start year:

- **Up:** European-style setting (2% → 25%), nobility (4% → 22%), female protagonist (2% → 19%), isekai (1% → 14%), "transmigrated as an extra" (0 → 9%).
- **Down:** high school (23% → 8%), special abilities (26% → 11%), character growth (21% → 8%).

Regression, system windows and villainess stories all peak around 2021–23.

**Caution:** the last year or two dip partly because new series haven't been tagged yet.

### 4. What goes together
![Co-occurrence](charts/04_cooccurrence.png)

Each number is a lift: how many times more often two tropes share a series than chance would predict. Nobility and European-style settings come together at about 8.7 times chance. The full table is in `results/lift_top15.csv`.

### 5. Does it pay?
![Readers](charts/05_popularity.png)
![Rating](charts/06_rating.png)

Each trope is compared with series from the same era, country and format that are just as heavily tagged. That control matters: popular series collect more tags, which would otherwise make every trope look popular.

- **More readers:**
  - overpowered from chapter one (+69%)
  - strong male lead (+55%)
  - genius strategist (+53%)
  - European-style setting (+43%)
  - isekai and reincarnation (about +30%)
- **Fewer readers:**
  - the inner palace / concubine stories (−30%)
  - modern-day adult romance (−12%)
  - reunion romance (−11%)
- **Rating** moves much less (a few tenths of a point). Genius strategists, high-school stories and strong leads score slightly higher.

### 6. What the synopses say
Synopses add 46% more series for the classic tropes than reader tags alone. Reincarnation (1,013 tagged plus 827 more found only in synopses) and cultivation (525 plus 464) are the most under-tagged. "Constellations" is almost never tagged: 8 tagged series against 40 more found only in synopses.

These are the phrases that spread fastest through comic synopses, 2010–17 compared with 2020–25:

- "grand duke"
- "male lead" and "female lead"
- "fantasy novel" and "side character"
- "change her fate" and "destined to die"
- "contract marriage" and "crown prince"

Together they describe the romance-fantasy setup where she wakes up in a novel. The full list is in `results/rising_phrases.csv`.

## Content note
The data contains themes that need warnings, and the page shows them rather than hiding them:

- **Sexual violence:** one data-built trope is made of reader tags for rape and coercion. It sits inside the Boys' love family, because that's where readers tag it most. That says something about how these series are tagged, not about the genre as a whole.
- **Other themes:** suicide, abuse and kidnapping also form their own tropes and are labeled as content warnings.

## Caveats (please read)
- **Tags come from MangaUpdates users.** They're crowd-sourced, uneven and biased toward series people already read. Lightly read series are under-tagged.
- **"Popular" means MangaUpdates readers.** That's a mostly English-speaking audience, not readers in Korea or China.
- **Novels are under-covered.** NovelUpdates was blocked, so the novel numbers are hints, not facts.
- **No chapters were read.** Everything comes from tags and synopses.
- **Everything is association, not cause.**

## What's in the folder
| Path | What |
|---|---|
| `charts/` | The six static charts above |
| `results/` | Tables behind every chart |
| `data/tropes.csv`, `data/category_map.csv` | The data-built tropes and which tags belong to each |
| `data/trope_names.csv` | Human names for the tropes, keyed by tag |
| `scripts/01–08` | The full pipeline, in order. Raw API pulls go to `data/raw/` and aren't committed |
