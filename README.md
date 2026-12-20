# Zentrend

**What Gen Z buys, category by category, with the evidence.**

Zentrend follows 61 purchase categories, 306 trends and 128 brands, from skincare and sneakers to energy drinks, vinyl, second-hand fashion and buy now pay later. It reads studies, press, public conversation and official statistics, measures what rises and what falls, and answers questions with citations that are checked before they are shown. English and French. No API key needed.

![Home](docs/screenshots/home.png)

<table>
<tr><td><img src="docs/screenshots/category.png" alt="A category page"></td><td><img src="docs/screenshots/trends.png" alt="What moves inside a category"></td></tr>
<tr><td><img src="docs/screenshots/analyst.png" alt="The analyst"></td><td><img src="docs/screenshots/figures.png" alt="Figures from studies, one dot per percent"></td></tr>
</table>

## Everything measured is real

There is no synthetic panel and no placeholder figure. These sources run without a key:

| Source | What it measures | What it does not |
|---|---|---|
| 217 studies, rankings and papers on consumers, most of them about young people | Stated habits, budgets, where they shop | A single method: samples and dates differ |
| 36 press and consultancy feeds | What the trade press ties together | Full articles: most feeds give a summary |
| Wikipedia pageviews, 6 languages | Curiosity, day by day since 2023 | Purchases, age, country |
| Bluesky posts | Posting pace, purchase intent, fatigue, tone | Gen Z alone: its audience is older |
| Open Food Facts, Open Beauty Facts | New products on shelves, brands, countries | Units sold |
| Apple charts: apps, songs, e-books | Ranks of the day in 6 markets | Gen Z alone: all ages, no revenue |
| Eurostat | What 16-24 year-olds buy online in Europe | Narrow products |
| US Bureau of Labor Statistics | Spending of households under 25 | Individuals |
| Wikipedia most-read, 8 countries | Subjects nobody asked to track | Subjects without an article |
| Google Trends, daily feed | Today's surging searches | History per product (use the CSV import) |

**TikTok** has no free feed that allows automated collection. Its signal here is indirect: what studies and articles say about it, which categories it is named with, and official exports you import as files. YouTube, Reddit and eBay connectors are written but **not exercised against the live services**, because they need your own free key (see [.env.example](.env.example)).

## What it does

- **Shelf**: every category is an object you can spin, with its own colour and its leading figure.
- **Right now**: the names that sell, are searched or are played today, each read in a dated ranking. A name leaves the page 240 days after its source was published, so the site cannot freeze on an old year. 46 of the 61 categories have such a list.
- **Category page**: what is current, what moves inside, what studies found, the official figure, the shops and brands named, the reading list, and an analyst limited to that category.
- **Trend page**: the curve, a 13-week projection, whether it sells, and what people, press and statistics say.
- **Trends**: every subject ranked, rising ones set against the supply that can be observed, and abnormal rises found outside the watchlist.
- **Brands**: the subjects each brand is tied to in the press, and the rising ones it is absent from.
- **Markets**: what 16-24s buy, country by country.
- **Analyst**: a question in plain language, an answer with sources.
- **Compare** and **Alerts**: two to four subjects on one curve, stage changes and your own thresholds.

Attention is never presented as sales. When only curiosity is measured, the page says so.

## How well does it work?

**Retrieval.** One question per category, in French and English, 112 in all. A passage counts only when it contains the exact figure that answers (`uv run python -m eval.categories --all`):

| Mode | Answer ranked first | Answer in the top 5 | Median time |
|---|---:|---:|---:|
| Lexical | 25% | 55% | 4 ms |
| Dense | 44% | 74% | 14 ms |
| Hybrid | 46% | 71% | 19 ms |
| Hybrid + rerank | **60%** | **81%** | 0.8 s |

On 25 beauty questions, each in both languages, the answer is in the top 5 for 92% (`eval.beauty`). Both sets were written knowing that the answer exists in the corpus: they measure the search, not the coverage.

Reranking earns its time on figures only. When the question is merely "which texts are about this subject" (`make eval`), plain hybrid search does as well or better: precision@5 of 0.58 against 0.52 in English, 0.39 against 0.36 in French.

**The detector describes, it does not predict.** It was replayed on 23 past dates (January 2025 to September 2026), seeing only the data available then. Over the next 13 weeks, attention rose by more than 10% in 23.5% of all cases. Among subjects called *growing* it was 24.0%, and among those called *emerging* 29.7%. Read a stage as a picture of today.

**The projection is modest.** It beats "nothing changes" on 123 of 274 curves, and is only shown as a direction there. Elsewhere the app says "stable". Median error: 14.2%. A curve whose usual error exceeds 60% gets no projection.

## Getting started

Needs [uv](https://docs.astral.sh/uv/), Node 22 or later and pnpm.

```bash
make install
make build
make api        # http://localhost:8477
```

The first start collects the sources in the background. Wikipedia limits the request rate, so the full history takes a few hours; pages fill in as it arrives. `make collect` does the same from the command line.

**Mac app**: `make app` builds `Zentrend.app`, installs it in `~/Applications` and puts a shortcut on the Desktop. `./mac/build.sh --dock` also adds it to the Dock. The app starts its own server and stops it when you quit. It needs the Xcode command line tools, and this folder must stay in place.

## Architecture

```mermaid
flowchart LR
    S[10 open sources<br/>+ keyed connectors + file imports] --> J[jobs: schedule, retry, deduplicate]
    J --> D[(SQLite<br/>observations, documents, mentions)]
    D --> E[intelligence: categories, season, stage,<br/>market reading, projection, alerts]
    D --> R[retrieval: BM25 + embeddings<br/>rank fusion, reranker]
    E --> A[analyst: plan, gather, write]
    R --> A
    A --> V[verifier: every figure<br/>and citation checked]
    E --> API[FastAPI]
    V --> API
    API --> W[React, Three.js, GSAP, D3]
    W --> M[Mac app]
```

- `backend/app/catalog`: the categories, the trends, the list of studies and the leading figure of each category. A leading figure is shown only while its exact words are still in the collected source.
- `backend/app/connectors`: one file per family of sources. Adding one means writing a `run` function and one line in the registry.
- `backend/app/intelligence`: series, stages, categories, market reading, replay on the past.
- `backend/app/rag`: texts are cut into short passages so that a figure is found by the sentence that states it. The planner turns a question into data calls and searches, the writer drafts from that evidence, and the verifier checks every figure against it. The writer is the Anthropic API when a key is set, the local Claude Code CLI if installed, or a built-in writer.
- `web/src/stage`: 80 objects modelled in code, and the engine that displays them. [docs/design.md](docs/design.md) explains the art direction.
- `mac`: a native window in one Swift file.

The server listens on your own machine and has no user accounts. Do not expose it to the internet as it is.

## Tests

```bash
make test
make lint
```

Tests run without network access or model downloads, on fixtures. They cover the series maths, stages, categories, studies, connectors, API, citation checks, text contrast and the objects.

## Limits

- Attention on Wikipedia covers all ages. Only Eurostat and BLS isolate young people.
- Most studies sample the United States, the United Kingdom or France. Beauty is the best covered sector.
- The "right now" rankings are mostly American and often cover all ages; each one says so. TikTok Shop figures are estimates by FastMoss. The list itself is edited by hand from its sources.
- The count of shops and brands is a count of texts that name them, not of sales.
- The watchlist was chosen in 2026, so the replay on the past carries some hindsight.
- Press history starts at the first collection for most titles.

## License

[MIT](LICENSE).
