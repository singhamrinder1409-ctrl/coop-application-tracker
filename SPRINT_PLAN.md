# Final progress report and future plan

Group 3: Amrinder Singh, Jaiman Singh and Aashna Sadeque. We worked together on the design, SQL, experiments, checks and documentation. This submission continues the same Co-op Application Tracker. The [previous report and Sprint 3 commitments](docs/archive/SPRINT2_REPORT_AND_PLAN.txt) are preserved unchanged.

## Promised goals and final results

| Goal from the previous plan | Success criteria | Final result and evidence | Status |
| --- | --- | --- | --- |
| S3-1: controlled larger datasets | 1,000, 10,000 and 50,000 applications; deterministic data; constraints, independent answers and row/page statistics | All three sizes loaded with seed 370. Eight small-fixture checks and 141 result/integrity checks passed. All ten advanced/optional reports and five experiment queries match independently calculated rows before and after candidate indexes. [Manifests and checks](evidence/final/README.md) | Delivered |
| S3-2: page-I/O analysis | Worked selection, projection/deduplication, sorting and join examples, with units and memory assumptions | Four operator examples and seven join variants distinguish page I/O from elapsed time. Changing memory or input ordering changes the estimates. Eighteen numeric/input checks pass. [Models](docs/QUERY_ALGORITHMS.md), [calculated examples](evidence/final/cost-model.txt) | Delivered |
| S3-3: query algorithms and real plans | Compare nested-loop, block nested-loop, index nested-loop, sort-merge and hash models; plans for at least three queries at every scale | Five query forms in three families have EXPLAIN and EXPLAIN ANALYZE plans at each scale and index state. The analysis identifies range scans, nested-loop lookups, materialization, sorting and duplicate elimination actually observed. Textbook models are labelled separately. [Plans and method](docs/QUERY_ALGORITHMS.md), [results](docs/QUERY_RESULTS.md) | Delivered |
| S3-4: equivalent queries and indexes | EXISTS/JOIN DISTINCT and correlated/preaggregated counts; two independent index candidates; one warm-up plus five measured runs; exact outputs first | 45 query/index/scale configurations and 225 measured executions. Saved individual timings, medians, original index inventories and estimates support each comparison. Both candidates help their targeted query in this experiment; neither is silently installed in the normal demo. [Results and decisions](docs/QUERY_RESULTS.md) | Delivered |
| S3-5: regression and reproducibility | Earlier checks still pass; fresh-copy experiments reproduce results; report, URL/hash, video and access | Runnable commands and saved clean-copy results are supplied. R3 was rewritten after a large-data timeout and its expected results remain unchanged. [Final evidence](evidence/final/README.md) | Technical work delivered; recording, recipient access and Brightspace submission need team confirmation |

## What changed

The nine base tables, 59 columns, relationships and integrity rules remain unchanged. The earlier design, normalization, ownership, migration, advanced reports, views and scheduling transaction are retained. New experiment SQL and standard-library Python tools add controlled datasets, independent result checks, measured plans and numeric algorithm models.

The larger fixture exposed a limitation that the six-application demonstration could not show. R3 recalculated a student's average for each application and exceeded the 180-second client check limit at 50,000 applications. We changed it to calculate each student average once and join that result to applications. Its result matches all 10,000 independently expected rows at that scale, and the original small-fixture result is unchanged. The [rewrite record](evidence/final/query-rewrite.txt) contains both plans. The timeout is not an exact server duration, so we do not calculate a speedup ratio from it.

## Earlier feedback carried forward

The kickoff feedback required complete ERD attributes, table-by-table BCNF reasoning, named competencies/current limitations, and coverage of ERD-implied FDs, minimal bases, FD projection, 3NF and 4NF. These remain in the diagrams, normalization report and theory examples; the final regression checks the unchanged design and worked examples again. The supplied Sprint 1 feedback has scores but no written criterion comments. The final goal/evidence table and the module-to-future-check table below make delivery and planning easier to assess without inventing additional TA requirements.

## Results and remaining limits

The [measurement report](docs/QUERY_RESULTS.md) gives the actual figures and their limits. Correctness is checked before comparing time. Complete statement timing is used because a root iterator timer can omit a separate dependent subquery. Theoretical page I/O, optimizer estimates, actual rows and measured milliseconds are kept separate.

No core technical goal was left without evidence. The original R3 attempt failed the large-fixture check; its correction and successful rerun are included rather than treating the partial attempt as complete. We compared real operators available in MySQL, while block nested-loop and sort-merge remain explained models. We did not force algorithms that this engine does not expose.

The fixtures are synthetic, warm-cache and limited to 50,000 applications on one machine. Five runs show the variation observed here; they do not establish production performance or cold-disk behavior. Table storage statistics are estimates, not physical query-read counts. Additional trials now compare index bulk-insert cost, allocated storage and three date-window widths. Concurrent workloads, updates, deadlocks, crash recovery and API authorization remain unmeasured. The tracker has no status history, so current-status reports cannot reconstruct past transitions. The standalone scheduling procedure still requires a fresh connection outside a caller transaction.

The team must still review the exported video, measure its duration, confirm instructor/TA access and complete the Brightspace upload. Repository tests cannot establish those steps.

## Additional evidence beyond the original goals

The [extra experiments](docs/QUERY_RESULTS.md#extra-selectivity-and-write-experiments) add 18 selectivity configurations, 90 measured reads and 15 measured bulk-insert trials. All read answers and all inserted application/interview rows match independent expected data. The interview index helps the narrow window but regresses for broader windows here; both candidates add storage and higher insert medians with overlapping timing ranges. This makes the index recommendation conditional on the workload.

`python3 scripts/check_evidence.py` checks the saved package without MySQL, including implementation hashes, fixture/answer digests, timing summaries, index inventories and plan estimates. It does not replace SQL execution. Earlier evidence and the archived previous report remain unchanged. The [submission guide](docs/COURSE_SUBMISSION_GUIDE.md#earlier-commitments-and-feedback-retained) links earlier requirements directly to their current sections and checks.

## Course competencies demonstrated

| Competency | Improvement in the final work | Evidence and limit |
| --- | --- | --- |
| Data Analytics | Compare equivalent formulations using independently expected ordered results, then repeated timings | Two query pairs at three sizes; all results match. Small timing differences do not establish a universal winner |
| Data Modelling | Retain identifiers, FDs, normalization and owner constraints while generating skewed, nullable and missing-child data | Original design suites plus large-fixture checks. No new domain fact or entity is invented to justify an index |
| Back-end Engineering | Explain storage/memory cost models, inspect real access paths and fix a measured bottleneck | Four operator examples, join comparisons, complete statement timings and R3 rewrite. Concurrency and crash testing remain future work |

The module coverage includes selection/access paths, projection and duplicate elimination, external sorting, nested-loop variants, sort-merge/hash models, cardinality/selectivity, memory assumptions, equivalent-query comparisons and index evaluation. These are explicit project mappings to Analysing Query Algorithms, not quotations of an unseen official competency list. Earlier Advanced SQL and relational-design evidence remains available in the repository.

## Hypothetical next sprint

This is a proposed two-week extension after the course, not work claimed complete. We would share an 18 person-hour core plan with a three-hour buffer. If time ran short, we would reduce the optional status-history extension first. These are estimates; we did not record past hours and cannot claim a measured team velocity.

| Proposed work / effort | Competency and current limitation | Measurable acceptance criteria | Connection beyond this course |
| --- | --- | --- | --- |
| Concurrent scheduling / 5h | Back-end Engineering: the transaction is tested sequentially; competing writers and deadlocks are untested | Run 100 two-connection scheduling trials, including the same round and different rounds. Check one accepted duplicate-round winner, no partial status change and no unintended lost update. Record isolation level, errors and any bounded retry policy | Operating systems and database concurrency: locking, scheduling and recovery |
| Small authenticated API / 5h | Back-end Engineering and Data Modelling: SQL currently has no end-user authorization layer | Add prepared statements for one student's applications and interview scheduling. Test unauthenticated requests, cross-student reads/writes and valid owner access; database ownership constraints must still reject mismatches | Software engineering and security: interface contracts, authentication, authorization and integration tests |
| Stronger measurement method / 4h | Data Analytics: one machine, warm cache and five instrumented runs limit generalization | Repeat the two query pairs at all three sizes through a persistent connection, with 20 runs and randomized order. Save medians, spread and environment. Separate query time from client startup and compare with the present results without assuming the same outcome | Algorithms and experimental methods: complexity, confounding factors and reproducible comparisons |
| Individual understanding and peer review / 4h | All three competencies: a shared implementation does not prove each member can explain or extend it independently | Each member first explains one unseen query and plan without notes, then repeats with a new example after review. Score correctness, NULL/duplicate handling, access-path explanation, cost assumptions and limitations; target at least four of five, retain corrections and peer feedback | Technical interviews, code review and professional communication; evaluate progress outside the course's grading structure |

### Module-level follow-through

The stronger measurement and peer-review tasks above include these checks within their stated effort estimates. They extend the query-algorithm topics covered this sprint rather than replacing them with API work alone.

| Topic | Current limitation | Proposed objective check |
| --- | --- | --- |
| Selection, selectivity and access paths | Three interview window widths are measured on one fixed synthetic distribution | Repeat the three windows under three different documented skew distributions, verify exact answers, and compare estimated/actual rows and index choice with the present fixed-distribution results |
| Projection and duplicate elimination | Duplicate removal is observed, but its input multiplicity is not varied independently | Compare fixtures with one and three qualifying rounds per application. Require EXISTS and JOIN DISTINCT to return the same distinct IDs; record rows entering duplicate removal and explain changes in work |
| Sorting and memory | External-sort arithmetic is worked, but spilling under controlled memory is not measured | Recalculate the 1,000-page example at M=10 and M=52 without notes, explaining 8,000 versus 4,000 materialized I/Os. Inspect query plans at two documented session sort-buffer settings and report whether spill evidence is actually available, rather than assuming it occurs |
| Join algorithms and estimates | One engine and fixed fixtures limit which algorithms are observed | For the interview pair, compare predicted cardinalities with actual rows at all three sizes, explain the observed nested-loop lookup, and justify when the worked hash or sorted-input model would be preferable. Do not claim to force an unavailable operator |
| Equivalent queries and index tradeoffs | Warm reads and single-writer bulk inserts do not establish a stable operational read/write mix | Use the proposed persistent-connection, 20-run comparison with exact-result checks and randomized order. Extend the completed insert comparison with controlled UPDATE trials and a specified read/write mix; report timing spread and storage before recommending deployment |

Optional extension: add an application status-change history only after agreeing on what a transition means. Propose keys, FDs and a lossless design, migrate without losing current status, and test event ordering and historical counts. This would connect relational design and analytics with software requirements work. It is not included in the core 18 hours.

## Submission

One group member submits the repository URL, exact final published commit hash and group video in Brightspace. If the repository is private, confirm that instructor and TA can open the submitted version. The three-person formula gives 11 minutes but the supplied example says eight; keeping the measured export below eight minutes satisfies both. The local script targets about 7:30. Recording scripts and team checklists stay outside GitHub.
