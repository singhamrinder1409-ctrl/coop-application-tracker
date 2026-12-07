# Final execution evidence

Run date: 2026-12-07, America/Vancouver. The final experiment and earlier regression tools ran from a clean local Git snapshot clone against an isolated MySQL 8.4.8 server with networking disabled. Normal application databases were not changed. Implementation input hashes are in `inputs.sha256`; preparation scripts and generated database dumps are not repository artifacts.

| File | What it establishes |
| --- | --- |
| verification.txt | Eight hand-worked fixture checks, 141 result/integrity checks, 225 measured executions and 45 configurations completed |
| datasets.json | Exact row counts, seed, skew assumptions and logical fixture hashes at all three sizes |
| checks.tsv | Exact ordered-result checks against independently computed Python answers; original ten reports rerun under both candidate indexes |
| environment.json | Server/runtime versions, page/buffer sizes, optimizer settings and statement-timing requirements |
| timings.tsv | All measured complete-statement times, client wall times and diagnostic root times |
| summary.tsv | Five-run medians/minima/maxima per configuration |
| plans.txt | EXPLAIN and EXPLAIN ANALYZE warm-up plans for every query/index/scale configuration |
| indexes.tsv | Existing and candidate index inventories; candidates are tested separately and removed |
| table_stats.tsv | Estimated row/storage statistics after ANALYZE TABLE; exact row counts are in datasets.json |
| cost-model.txt | Eighteen numeric/input checks and worked page-I/O results, not actual MySQL disk reads |
| query-rewrite.txt | Original R3 timeout finding, plans and corrected AVG report with 10,000 independently expected rows |
| regression.txt | Original six verifiers pass (154 printed checks), cost checks pass, and all eight tools reject optimized assertion-disabled modes (16 checks) |
| inputs.sha256 | Hashes of the exact implementation inputs used by the clean-copy experiment |

Reproduction commands and assumptions are in [the method](../../docs/QUERY_ALGORITHMS.md). [Measured findings](../../docs/QUERY_RESULTS.md) explain what the results do and do not show. Complete-statement timers include EXPLAIN ANALYZE overhead; root timers can omit separate dependent subqueries. Five warm runs on one machine do not establish general performance. The original R3 failed attempt is reported separately and is not counted as a completed benchmark.

Generated databases are retained locally for inspection; the manifest names them. Reproduction creates different database names but the same logical data for a given seed/size. Video duration, instructor/TA access and Brightspace upload remain team actions outside these checks.

## Additional index tradeoff evidence

`additional/` contains `selectivity.tsv` (18 window/index/size summaries), `selectivity_runs.tsv` (90 individual read timings), `insert_runs.tsv` (15 measured insert trials), `plans.txt`, `environment.json`, `inputs.sha256` and `verification.txt`. These were produced by `scripts/extend_experiments.py` from a clean local Git snapshot clone on 2026-12-07. The earlier files above are preserved unchanged. The new environment lists retained disposable database names and timer scope.

Use `python3 scripts/check_evidence.py` for an offline consistency check of both packages. Its negative-case verification is in `additional/checker-verification.txt`; a fresh regression run of the existing six suites, cost examples and checker is in `additional/regression.txt`. The checker cannot establish that recorded SQL actually executed; rerun the database tools for that. Additional findings and limits are explained in the existing query-results document rather than a separate report.
