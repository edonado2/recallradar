# RecallRadar

**You check the label in the store. The recall arrives after you get home.**

**[Try the live demo](https://edonado2.github.io/recallradar/)** — static snapshot with search, allergen filters and a profile saved in your browser. The full Python service below handles ingestion and digests.

## The problem

Undeclared allergens are the leading cause of US food recalls. The FDA's public enforcement database holds **29,634 recall records**, and **6,405** of them cite an undeclared allergen. But a recall is only useful if it reaches the person who bought the product — and today, it mostly doesn't. Searching a government database is something you have to remember to do.

RecallRadar flips that: you tell it what you're allergic to once, and it tells you which recalled products match you, in plain language, with the reason and the distribution states.

A real example from the data:

> **Milk Chocolate Covered Raisins**, recalled 2026-08-24 by Mana Bakery — *undeclared allergen ingredient (Milk, Soy)*.

That is the kind of record the app matches against a profile with `milk` or `soy` selected.

## How it works

```
openFDA food enforcement API  ──paginate──>  normalize + detect allergens
                                                      │
                                                      v
                                               SQLite (recalls)
                                                      │
   profile (allergens, brands, state) ──fuzzy match──> alerts page + email digest
```

- **Ingest** — `python -m recallradar.ingest --pages 1` pulls 1,000 records (about 30 pages covers the whole database). Upserts by `recall_number`, so re-running is safe.
- **Detection** — regex rules for the nine major US allergens: milk, egg, peanut, tree nut, wheat, soy, fish, shellfish, sesame. Recognises "undeclared", "may contain", and synonyms (casein, whey, tahini, etc.).
- **Matching** — intersection of the recall's allergens with your profile, then optional brand fuzzy-match (`rapidfuzz`) and distribution-state filtering. Every alert carries the reason it matched.
- **Digest** — `python -m recallradar.digest --profile demo` prints an email-style digest; set `SMTP_HOST` and a profile email to actually send it.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m recallradar.ingest --pages 1     # optional: the app seeds 6 real records offline
uvicorn recallradar.app:app --reload
```

Open <http://localhost:8000>. Set your allergens at `/profile`, see matches at `/alerts`.

## API

| Route | What it does |
|---|---|
| `GET /recalls?q=&allergen=&state=` | Search recalls as JSON |
| `GET /recalls/{recall_number}` | One recall |
| `POST /profile` | Save allergens, brand keywords, state, email |
| `GET /api/alerts?profile=demo` | Matching recalls with reasons |

## Deploy

`render.yaml` is included — on Render, create a new **Blueprint** from this repo. The Docker image is self-contained and the database seeds itself on first boot.

## Not built yet (honest scope)

- No barcode lookup — that needs a commercial UPC database. Search is by product text.
- No push notifications, only printable email digests.
- No scheduled re-ingest on hosted deployments yet; run the ingest command from a cron job or Render Cron.
- Recall text is messy and the allergen detector is rule-based. It will miss unusual phrasings. Always verify against the official FDA notice; this is a safety aid, not medical advice.

Data source: [openFDA food enforcement](https://open.fda.gov/apis/food/enforcement/). MIT licensed.
