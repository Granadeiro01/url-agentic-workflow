# Good-enough specification (URL collection workflow)

This document defines when a run of the URL workflow is considered "good enough" for a given user task. All criteria are measurable and deterministic so they can be checked in code or scripts later.

---

## Data model reference

Persisted rows are stored in `data/collected_urls.db` (or the path set by `URL_WORKFLOW_DB_PATH`), table `collected_urls`. See [src/tools/url_store_tool.py](../src/tools/url_store_tool.py) for the schema.

| Column | Type | Description |
|--------|------|-------------|
| `url` | TEXT UNIQUE | The collected URL |
| `score` | INTEGER (nullable) | LLM relevance score 1–5; NULL when `--no-evaluate` was used |
| `reason` | TEXT (nullable) | LLM one-line reason; NULL when `--no-evaluate` was used |
| `source_query` | TEXT | The search query that produced this URL (equals the user prompt for single-query runs) |
| `collected_at` | TEXT | UTC ISO-8601 timestamp |

---

## Example: task-specific constraints

**Task:** "Relevant URLs about cyberattacks on French firms in the CAC 40, year 2017 (disclosure, report date, or attack date in 2017)."

This task introduces three derived constraint families:

| Constraint | What to check | Deterministic rule |
|-----------|---------------|--------------------|
| **Topic** | Cyber incident language | Snippet or URL contains at least one of: `cyber`, `attack`, `breach`, `ransomware`, `incident`, `compromise`, `hack`, `data leak` |
| **Entity scope** | CAC 40 / French firm | Snippet or URL contains `CAC 40` or `French` or at least one entry from a task-specific company allowlist (e.g. `Total`, `BNP Paribas`, `AXA`, …; maintainer updates list per task) |
| **Time scope** | Year 2017 | Snippet or URL contains `2017`; optionally fail if the snippet contains only a clearly different year (e.g. `2024`) and no other year string |

"Good enough" for this task means every persisted URL passes all three checks, in addition to the general run-level criteria below.

---

## General run-level criteria

These apply to every run regardless of task. All are measurable against the DB rows produced by the run.

| # | Criterion | Definition | How to measure |
|---|-----------|------------|----------------|
| 1 | **Threshold respected** | When the evaluator ran, every persisted row has `score >= threshold`. | `SELECT COUNT(*) FROM collected_urls WHERE score IS NOT NULL AND score < <threshold>` for the run's rows = 0 |
| 2 | **Minimum yield** | Run produced at least N_min persisted URLs. | `persisted_count >= N_min` (recommended default: N_min = 5; minimum acceptable: N_min = 1) |
| 3 | **Task keywords present** | Each URL's snippet matches at least one of the task's required terms. | For each persisted row, check that `snippet` (and optionally `url`) contains at least one string from the task's required keyword list. All rows must pass. |
| 4 | **Temporal fit** | If the task specifies a time window, each snippet/URL reflects it. | Snippet or URL contains the allowed year (e.g. `2017`). Optionally: snippet does not contain only a different year when a specific year is required. |
| 5 | **No duplicate URLs in run** | The set of URLs persisted in a single run contains no duplicates. | Distinct `url` count for the run equals total persisted count. (The DB enforces `UNIQUE` on `url` across all runs; this criterion is about within-run deduplication.) |
| 6 | **Query alignment** | The stored query reflects the task's constraints. | `source_query` for the run's rows contains the required constraint terms (e.g. `2017`, `CAC 40`). Fails if the wrong query was issued. |

### Optional criteria

Adopt when the use case warrants it; they can be added to the checklist below:

- **Domain diversity:** Number of distinct hostnames in the run's persisted URLs >= K (recommended K = 2). Prevents all results coming from a single source.
- **Blocklist:** Snippet does not contain any of a small blocklist (e.g. `fiction`, `movie`, `trailer`) when the task is about real-world events. Catches clearly off-topic results that scored above threshold due to superficial keyword matches.

---

## Run-level "good enough" checklist

A run is **good enough** if and only if all of the following are true:

1. **Yield:** `persisted_count >= N_min` (default: 5).
2. **Scores:** If the evaluator was used (any row has a non-NULL `score`), every row has `score >= threshold`.
3. **Task constraints:** Every persisted URL passes the task-specific rules:
   - At least one required keyword is present in the snippet (or URL).
   - Temporal fit is satisfied (allowed year present, forbidden years absent).
   - Entity scope is satisfied (entity term present, or allowlist matched).
4. **No duplicates in run:** Distinct URL count for the run = persisted count.
5. **Query alignment:** `source_query` of the run's rows contains the required constraint terms.

Optional criteria (domain diversity, blocklist) can be appended to this checklist when adopted.

---

## Task-specific rule format

When implementing an inspection script or automation, each task should be described with the following fields:

| Field | Type | Example |
|-------|------|---------|
| `required_keywords` | list of strings | `["cyber", "attack", "breach", "ransomware", "incident", "compromise", "hack", "data leak"]` |
| `keyword_match` | `any` or `all` | `any` (at least one must match per URL) |
| `allowed_years` | list of ints (nullable) | `[2017]` |
| `forbidden_years_only` | bool | `true` (fail if snippet contains only a year not in `allowed_years`) |
| `entity_terms` | list of strings (nullable) | `["CAC 40", "French", "Total", "BNP Paribas", "AXA"]` |
| `blocklist` | list of strings (nullable) | `["fiction", "movie", "trailer"]` |
| `n_min` | int | `5` |
| `threshold` | int | `3` |

No code in this spec; the format above is the contract that a future config file or script should implement.

---

## Inspecting the DB

A separate script or CLI can evaluate the criteria above against `data/collected_urls.db` (e.g. last run or filtered by `source_query` / `collected_at` time window); see Point 3 implementation.
