# Task configs

Each YAML file in this directory defines the "good enough" constraints for a specific URL collection task. See `docs/good_enough_spec.md` for the full specification.

## How to add a task

1. Copy `cac40_2017_cyberattacks.yaml` to a new file (e.g. `us_banks_2023_breaches.yaml`).
2. Update `name`, `description`, and all constraint fields for your task.
3. Use the new config with the inspection CLI:

   ```bash
   python3 inspect_urls.py --last-n 20 --task configs/tasks/us_banks_2023_breaches.yaml
   ```

## Fields reference

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `name` | string | yes | — | Human-readable task name |
| `description` | string | no | — | Optional free-text description |
| `n_min` | int | no | 5 | Minimum number of persisted URLs for the run to pass |
| `threshold` | int (1–5) | no | 3 | Minimum LLM relevance score (when evaluator was used) |
| `required_keywords` | list | no | null | Keywords; at least one (or all, per `keyword_match`) must appear per URL |
| `keyword_match` | `any`/`all` | no | `any` | Whether any or all keywords must match per URL |
| `allowed_years` | list of ints | no | null | Snippet/URL must contain at least one of these years |
| `forbidden_years_only` | bool | no | false | Fail URL if snippet contains only years outside `allowed_years` |
| `entity_terms` | list | no | null | Snippet/URL must contain at least one entity term |
| `blocklist` | list | no | null | Snippet/URL must not contain any of these terms |
| `domain_diversity_min` | int | no | null | Minimum number of distinct domains in the result set |
