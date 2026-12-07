# Final query results

Recorded on 2026-12-07 from a clean local Git snapshot clone, using MySQL 8.4.8 on macOS arm64. Synthetic data uses seed 370. The server has a 128 MiB InnoDB buffer pool and 16 KiB pages. [Environment](../evidence/final/environment.json), [all individual timings](../evidence/final/timings.tsv), [summary](../evidence/final/summary.tsv) and [plans](../evidence/final/plans.txt) are saved.

The tables below show median milliseconds for the complete instrumented EXPLAIN ANALYZE statement, measured through Performance Schema. Each configuration has one warm-up and five measured executions. These are warm-cache observations on one machine, not uninstrumented production latency. Minimum and maximum values are retained in the summary. All result checks pass before timings are compared.

## Fixtures and correctness

| Applications | Students | Interviews | Offers |
| --- | --- | --- | --- |
| 1,000 | 107 | 800 | 125 |
| 10,000 | 1,052 | 8,000 | 1,250 |
| 50,000 | 5,252 | 39,999 | 6,250 |

Each fixture has 120 postings, 20 employers and six statuses. Half its applications belong to a small hot group; two extra students have none. One quarter of applications have no selected resume. Missing dates/sources, repeated display names, multiple rounds and NULL/zero wages are deliberate cases. The [manifest](../evidence/final/datasets.json) records exact counts and fixture hashes.

Eight hand-worked generator checks and 141 result/integrity checks passed. All ten advanced/optional reports and five experiment queries match independent Python answers. The original six verification tools also pass: 154 printed checks across design, theory, diagrams, database behavior, migration and Advanced SQL. The 18 cost-model checks are separate from these database results. [Regression log](../evidence/final/regression.txt).

## Allocated-page estimates

Baseline Application statistics, derived directly from the saved table statistics using 16,384 bytes per page:

| Exact applications | Estimated rows | Estimated allocated data pages | Estimated secondary-index pages |
| --- | --- | --- | --- |
| 1,000 | 1,000 | 14 | 5 |
| 10,000 | 9,954 | 161 | 51 |
| 50,000 | 49,454 | 673 | 291 |

These are storage-allocation estimates, not counts of pages physically read by a query. The exact tuple counts come from the generator and SQL COUNT checks; optimizer estimates can differ. All other tables and index states remain in the saved statistics file.

## Interview-time index

Query: find applications with an interview from 10 November up to, but excluding, 12 November 2026. Compare the same EXISTS query with and without `Interview(scheduled_at, application_id)`.

| Applications | Baseline ms | Candidate ms |
| --- | --- | --- |
| 1,000 | 0.397 | 0.300 |
| 10,000 | 1.855 | 0.879 |
| 50,000 | 8.446 | 3.218 |

At 50,000 applications, the baseline scans 39,999 interviews and filters to 2,857 rows. MySQL materializes/deduplicates these into 2,262 application IDs and uses primary-key lookups. With the candidate it reads the 2,857 matching interview entries through a covering range scan. Deduplication, application lookups and output sorting remain. The candidate reduces measured time for this selective date-window report at all three tested sizes.

## Application-date index

Query: first 20 applications in the October date window with priority at most two, ordered by date and application ID. The independent candidate is `Application(date_applied, application_id, priority)`.

| Applications | Baseline ms | Candidate ms |
| --- | --- | --- |
| 1,000 | 0.288 | 0.158 |
| 10,000 | 1.811 | 0.165 |
| 50,000 | 8.571 | 0.168 |

At 50,000 applications, the baseline scans 50,000 rows, filters to 6,429 and sorts for the first 20. The candidate performs a covering date-range scan in the required order; the recorded warm-up reads 50 index rows before returning 20 matches. There is no separate sort in that plan. This explains the large reduction here without assuming the index would benefit every date query.

## Equivalent query forms

Baseline indexes only:

| Applications | EXISTS ms | JOIN DISTINCT ms | Correlated COUNT ms | Grouped counts ms |
| --- | --- | --- | --- | --- |
| 1,000 | 0.397 | 0.388 | 0.335 | 0.384 |
| 10,000 | 1.855 | 1.907 | 2.238 | 2.183 |
| 50,000 | 8.446 | 8.928 | 10.740 | 10.199 |

EXISTS and JOIN DISTINCT return exactly the same application IDs. MySQL materializes/deduplicates the matching interviews for EXISTS; JOIN DISTINCT uses a duplicate-removing temporary result. Both still use nested-loop primary-key lookups. Their timings are close compared with the targeted index effect, and the observed ordering is not evidence of a universal winner.

Both count formulations retain zero-application students. The existing student-leading unique application index already supports the correlated lookups. The grouped form scans it once, materializes 5,250 nonempty groups at the largest size and left-joins the 5,252 students. Its modest difference here does not justify claiming that all correlated queries are slow. The unrelated index candidates do not give these count queries a useful new student access path; the complete summary retains those trials too.

A measurement trap matters here: the correlated-count plan has a separate dependent subquery below a second root. Its first root reports only the Student scan, roughly half a millisecond at the largest size, while the complete statement takes about eleven milliseconds. We therefore use the complete statement timer for comparisons and keep root time only as a diagnostic. Client wall time also includes starting the client and reading the timer, so it is not the main comparison.

## R3 correction

The original average-priority report exceeded the 180-second client check limit at 50,000 applications. Its plan used a dependent average subquery for each application; refreshing table statistics did not remove that work. We rewrote it to group AVG once per student and join applications to the result. It now matches the 10,000 expected answer rows at that size and passes the original small-fixture tests too.

The [rewrite record](../evidence/final/query-rewrite.txt) saves the original plan, refreshed plan, final SQL and executed final plan. Its single final root measurement is diagnostic evidence of the corrected plan, not a five-run benchmark. The original timeout and that root time measure different things; no speedup ratio is claimed. The previous SQL is retained in Git history.

## Extra selectivity and write experiments

These additional experiments were run on 2026-12-07 from a clean local Git snapshot clone. They preserve the original experiments above. New interview windows start on 1 November and last 2, 14 or 28 days; the original window starts on 10 November, so their two-day counts differ. Every result matches independently calculated application IDs before timing. All three dataset sizes are saved; the tables below show 50,000 applications.

### Selectivity changes the index recommendation

| Window days | Matching interviews | Baseline median ms | Interview-index median ms |
| --- | --- | --- | --- |
| 2 | 2,856 | 8.534 | 3.235 |
| 14 | 20,001 | 18.275 | 22.883 |
| 28 | 39,999 | 30.037 | 46.899 |

The index helps the narrow window but is slower for the two broader windows in this run. At 28 days, the baseline materializes/deduplicates interviews before performing 23,333 application lookups. The indexed plan performs 39,999 application lookups before removing duplicate application rows with a temporary table. The changed plan does more lookups; the presence of a covering range index alone does not guarantee a faster complete query. We do not force a scan or claim this is a universal crossover point.

### Estimated versus actual matching rows

The estimate is `rows_examined_per_scan * filtered / 100` for interview alias i in EXPLAIN FORMAT=JSON, before application-ID deduplication. Actual matches come from the independent fixture calculation and agree with the executed plan. Ratios are actual/estimated, so one means an exact estimate.

| Window days | Index state | Estimated matching interviews | Actual matches | Ratio |
| --- | --- | --- | --- | --- |
| 2 | baseline | 4,412.1 | 2,856 | 0.65 |
| 2 | interview_time | 2,856.0 | 2,856 | 1.00 |
| 14 | baseline | 4,412.1 | 20,001 | 4.53 |
| 14 | interview_time | 20,094.0 | 20,001 | 1.00 |
| 28 | baseline | 4,412.1 | 39,999 | 9.07 |
| 28 | interview_time | 20,094.0 | 39,999 | 1.99 |

The baseline predicts the same filtered count for all three windows despite their different actual sizes. The indexed estimate is accurate for the narrow window but underestimates the 28-day case. These are observed estimate errors, not proof that one estimate alone caused the optimizer's choice. We retain both JSON estimates and executed plans so the intermediate counts can be checked.

### Insert cost and allocated index storage

Each trial creates a fresh disposable database, loads the same parents, installs at most one candidate, then inserts 10,000 applications and 8,000 interviews in 36 batched INSERT statements within one transaction. Each state's first trial is an unmeasured workload warm-up; five further trials are retained. State order rotates between trials. Both inserted tables are compared in full with their expected rows after every trial, including warm-ups.

The timer sums Performance Schema INSERT statement durations for that connection. It excludes COMMIT, parent loading, index creation, statistics collection and client startup; it is not end-to-end ingestion latency. Storage columns are estimated total secondary-index bytes for each table after loading, not the candidate's isolated file size.

| State | Median INSERT ms | Min-max ms | Application index bytes | Interview index bytes |
| --- | --- | --- | --- | --- |
| baseline | 147.729 | 143.416-154.865 | 835,584 | 180,224 |
| interview_time | 154.745 | 152.351-158.233 | 835,584 | 458,752 |
| application_date | 154.469 | 151.329-160.103 | 1,097,728 | 180,224 |

Both candidate states have higher insert medians in this workload, with overlapping observed ranges. The extra allocated secondary-index bytes are 262,144 for the application-date candidate and 278,528 for the interview-time candidate relative to baseline. The comparison measures this bulk-insert workload, not individual-write latency, updates, concurrent users or a production read/write mix. It supports a conditional recommendation rather than installing every index by default.

[Additional raw runs, summaries, plans and environment](../evidence/final/additional/verification.txt) are retained beside the original evidence. Run `python3 scripts/extend_experiments.py --output-dir tmp/extra-run` to reproduce them; the output directory must be empty or absent.

## Index decisions and limits

Both candidates are retained as reproducible, optional SQL for the two demonstrated reporting needs. We leave `schema.sql` unchanged because the current small demonstration does not establish an operational read/write workload. The harness installs each candidate separately, measures it, removes it and checks that the original index inventory is restored. The added trials show that broader date windows can regress and that the candidates increase allocated index storage and bulk-insert medians. Deploy only for a justified query mix; update overhead and concurrent workloads remain unmeasured.

The original PK/UNIQUE/FK-created indexes and candidate inventories are in [indexes.tsv](../evidence/final/indexes.tsv). Estimated table/index bytes are in [table_stats.tsv](../evidence/final/table_stats.tsv). Those allocation estimates can be divided by page size for approximate allocated pages; they are not measured physical reads. No cold-cache, disk-I/O, concurrent-load or production-scale claim is made. Actual plans show nested-loop lookups, scans, materialization, sorting and duplicate removal; hash and sort-merge remain theoretical comparisons rather than observed operators in these trials.
