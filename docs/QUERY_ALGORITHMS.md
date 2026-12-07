# Query algorithms and experiment method

The final work compares query results, access paths and measured execution on the same nine-table tracker. It also works through page-I/O models. The models explain possible algorithms; they are not claims about MySQL's actual disk reads.

## Reproduce the experiments

Requirements: Python 3 and MySQL 8.0.18 or later for EXPLAIN ANALYZE. The recorded run uses MySQL 8.4.8. Use the same MYSQL_BIN, MYSQL_SOCKET and MYSQL_USER settings as the previous verifiers, with an account allowed to create the database objects, create/drop candidate indexes, run ANALYZE TABLE and execute the queries. Performance Schema statement current/history consumers must already be enabled, with timed statement instruments and permission to read the relevant tables. The tool checks timing availability and does not change global settings.

```sh
python3 scripts/query_costs.py
python3 scripts/analyse_queries.py --output-dir tmp/final-run
```

The default experiment builds 1,000, 10,000 and 50,000 applications, seed 370, with five measured runs per query configuration. Output must be a new or empty directory. Results are published there only after all checks pass; a failed run leaves a separate pending directory for inspection. Generated databases have random names beginning `coop_final_`, are retained, and never replace the normal demonstration database. No generated row dump is committed.

For a shorter setup check, use `--sizes 1000 --runs 1` with a different output directory. That is not equivalent to the full final experiment. `--seed` controls the deterministic fixture pattern. Python optimized modes are rejected because assertions are required.

## Data and independent correctness

Half the applications are concentrated among a small set of students; the remainder are spread across other students. There are two extra students without applications, 20 postings without applications at the recorded scales, duplicate display names, two resume versions per student, missing dates/sources/assignments, zero/NULL wages and multiple interview rounds. The manifest records exact row counts and a logical-fixture SHA-256 for each scale.

Eight small, hand-worked generator checks cover known counts, selected expected report rows, query answers and seed repeatability. For each large fixture, Python aggregation and set operations independently calculate all eight advanced report results, both optional reports and all five experiment query answers. SQL results must match these ordered rows exactly. Table counts and eleven integrity-violation counts are checked. Existing FKs, UNIQUE rules, CHECKs and ownership triggers remain enabled during loading.

After either candidate index is installed, all ten report outputs and all five experiment query answers are checked again. Therefore result equality is a prerequisite for performance comparison, not something inferred from similar timings. The ordinary small-fixture regression remains separate and covers additional empty-set and failure cases.

## Three query families and two index candidates

| Family | Forms compared | Candidate and reason |
| --- | --- | --- |
| Applications with interviews in a two-day window | EXISTS versus JOIN DISTINCT | `Interview(scheduled_at, application_id)` starts with the date filter; the existing unique application/round index starts with application_id |
| Every student's application count | Correlated COUNT versus grouped-count LEFT JOIN | Existing student/posting uniqueness already supplies a student-leading index. This comparison checks whether rewriting the query changes the observed work without assuming a new index is needed |
| First 20 applications in a date range with priority <= 2 | Ordered, filtered query | `Application(date_applied, application_id, priority)` can support the range/order and cover the selected columns; no existing date-leading index is assumed |

The exact SQL is in `supporting-files/final/queries.sql`. `index_candidates.sql` defines the two experimental indexes. The original PK, UNIQUE and FK-created indexes are inventoried before any change.

States are baseline, interview-time candidate only, and application-date candidate only. Each candidate is removed after its independent trial, and the original index inventory is checked. Neither is silently installed in the base schema. The results report explains the tradeoff between measured benefit for a targeted query and space/write costs; write overhead is not benchmarked.

## Timing and plans

For each of 45 configurations (three scales x three index states x five query forms), the tool saves EXPLAIN and an EXPLAIN ANALYZE warm-up plan. It then measures five executions, alternating query-form order between rounds. Every timed root iterator must return the expected row count.

`timings.tsv` records all 225 measured executions. The main timing is Performance Schema TIMER_WAIT for the complete EXPLAIN ANALYZE statement, converted from picoseconds to milliseconds. This includes optimization and instrumentation. The root iterator time is retained only as a diagnostic: a separate dependent subquery in the SELECT list can perform work outside that root's timer. Comparing only root times would therefore misrepresent the correlated-count query. Client wall time includes client startup, transport and the timer lookup; it is not pure server query time. `summary.tsv` gives median, minimum and maximum server times and median client time.

This is a warm-cache experiment: correctness queries and the warm-up already read the data. There is no cold-cache reset or controlled background-load claim. The trials use one machine and fixed state order; alternating query order reduces one bias but does not remove all environmental effects. Small timing differences should not be treated as reliable general speedups.

`table_stats.tsv` records exact table names plus MySQL's estimated row counts/data/index bytes after ANALYZE TABLE with statistics-cache expiry disabled for that session. Exact row counts are in the dataset manifest. Dividing estimated data bytes by the recorded InnoDB page size estimates allocated data pages; it does not count physical pages read by a query. `environment.json` records server version, page/buffer sizes, SQL mode, optimizer settings and runtime platform.

## Four page-I/O examples

Let B(R)=1,000 pages, B(S)=200 pages, T(R)=100,000 tuples and M=52 buffer pages. Assume uniform partitions where stated, ignore caching and join-result writes, and count page reads/writes rather than CPU comparisons. These example sizes are chosen for the arithmetic, not estimated from the measured fixture.

### 1. Selection and access paths

A full scan reads 1,000 pages. For an equality predicate on attribute A, assume V(R,A)=20 equally frequent distinct values. Estimated selectivity is 1/20=5%, giving T(R)/V(R,A)=100,000/20=5,000 matching tuples. This uniformity assumption is an example, not a claim about the skewed experiment data. At 100 tuples per page, a clustered index of height 3 with those matches packed into 50 contiguous pages costs about 3+50=53 reads under this model. If the same tuples need 5,000 scattered data-page fetches with no cache reuse, the estimate is 3+5,000=5,003 reads; some page requests may repeat. The scan is then cheaper. Selectivity and clustering matter, not just the presence of an index.

### 2. Projection and duplicate elimination

A streamed bag projection reads R's 1,000 pages and need not materialize its result. For DISTINCT, suppose projected rows occupy 400 pages and the distinct result 200. Generate sorted projected runs while reading the original input: read 1,000 and write 400. Eight runs fit a single 51-way merge; read 400 and write 200 while removing duplicates. Total: 1,000+400+400+200=2,000 I/Os. This assumes duplicate elimination in the final merge and the stated widths/result size.

### 3. External sorting

Initial runs: ceil(1,000/52)=20. Merge fan-in: M-1=51, so one merge pass is enough. Materialized sorting reads and writes all pages during run generation and merge: 2 x 1,000 x 2=4,000 I/Os. Streaming the final output to a following operator saves the last 1,000-page write, giving 3,000. With M=10, 100 initial runs require three merge passes (100 -> 12 -> 2 -> 1), giving 8,000 materialized I/Os.

### 4. Join algorithms

| Algorithm | Example I/Os | Assumptions |
| --- | --- | --- |
| Tuple nested loop | 1,000 + 100,000 x 200 = 20,001,000 | Rescan S for each R tuple; no cache reuse |
| Page nested loop | 1,000 + 1,000 x 200 = 201,000 | Rescan S for each R page |
| Block nested loop, R outer | 1,000 + ceil(1,000/50) x 200 = 5,000 | M-2=50 pages hold the outer block |
| Block nested loop, S outer | 200 + ceil(200/50) x 1,000 = 4,200 | Swapping inputs reduces repeated scans |
| Index nested loop | 1,000 + 100,000 x (3+1) = 401,000 | Height 3 plus one data fetch per probe; no reuse |
| Sort-merge | 4,000 + 800 + 1,200 = 6,000 | Materialize both sorts, then scan both; duplicate groups fit memory |
| Two-pass hash | 3 x (1,000+200) = 3,600 | Partition/read/write both once, then read partitions; build partitions fit and no overflow |

A two-pass hash estimate is valid here because ceil(200/51)=4 build-partition pages fit in M-2=50 buffers. At M=10, ceil(200/9)=23 does not fit in 8 buffers, so the two-pass estimate is rejected rather than reused blindly. With M=302 the entire 200-page build fits: an in-memory hash join can scan both inputs for 1,200 reads. If both inputs are already sorted and duplicate groups fit, merge join also needs only 1,200 reads. The preferred algorithm changes with ordering, selectivity and available memory.

`query_costs.py` checks 18 numeric/input cases for these examples, including invalid memory/page assumptions. Its output is saved with the experiment evidence.

## Formulas behind the examples

A block nested-loop join uses `B(outer) + ceil(B(outer)/(M-2)) * B(inner)` page I/Os with M >= 3. An index nested loop uses approximately `B(outer) + T(outer) * (index_height + matching_data_page_fetches_per_probe)` under the no-reuse assumption. Materialized external sort costs `2B * (1 + number_of_merge_passes)` with initial runs `ceil(B/M)` and fan-in M-1. A two-pass hash join costs `3 * (B(R)+B(S))` only when the build partitions fit and there is no overflow. These formulas explain the numeric comparisons above.

Selection pushdown is visible in the interview plans: MySQL filters the two-day interview window before deduplicating and looking up applications. At the largest size that reduces 39,999 interviews to 2,857 qualifying interview rows and then 2,262 distinct application IDs. The candidate range index changes how the filter is reached; it does not change its answer. These actual counts come from the saved warm-up plan, not from the example uniformity assumption.

## Mapping models to MySQL

The saved plans identify the operators MySQL actually chose, including any index scans/range scans, nested-loop lookups, materialization, sorting or temporary duplicate elimination. MySQL may transform a correlated or EXISTS query into a different physical plan; source syntax alone does not establish its algorithm.

MySQL 8.4 replaced the old block nested-loop implementation with hash joins. We do not claim that a textbook block nested-loop or sort-merge join was forced or measured. Those are worked models; the observed-plan discussion names only operators present in the recorded plans. Optimizer row/cost estimates, actual rows/loops/time and theoretical page-I/O costs are separate quantities.

## Additional experiments and offline evidence checking

```sh
python3 scripts/check_evidence.py
python3 scripts/extend_experiments.py --output-dir tmp/extra-run
```

The first command needs only Python and the repository. It verifies recorded implementation hashes, regenerated fixture/answer digests, all saved timing medians/ranges, candidate index inventories, storage rows and plan/result coverage. It also checks the additional window counts and their estimates against saved JSON plans. It checks evidence consistency, not whether a database command really ran; the database verifiers remain the way to repeat SQL execution.

The additional experiment uses the same MySQL settings and privileges as the original harness. It also reads the connection's statement-summary table and requires the INSERT instrument to be enabled and timed. It never changes global instrumentation. It generates new `coop_extra_` databases, retains them for inspection and publishes its output only after success. It does not modify the original fixtures or their saved evidence.

Read trials cover three window widths, three sizes and baseline/interview-index states: 18 configurations, one warm-up and five measured runs each (90 measurements). Plans include JSON cardinality estimates and executed operator counts. Write trials use separate fresh databases, one warm-up plus five measured trials for each of three index states. They insert only applications and interviews after parent loading; optional selections/offers are absent in that workload. All 36 inserted-table comparisons pass. INSERT statement durations exclude COMMIT and setup; existing keys, FKs, CHECKs and triggers stay enabled. Raw timing ranges and allocated-index estimates accompany the read/write tradeoff discussion in QUERY_RESULTS.md.
