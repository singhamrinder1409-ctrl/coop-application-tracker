# Course competency alignment

The [final report](../SPRINT_PLAN.md) compares delivery with the previous plan and proposes measurable future work. Detailed mappings are project interpretations of the assignment's named modules; no additional official competency list was supplied.

| Competency | Final evidence | Proposed growth beyond this submission |
| --- | --- | --- |
| Data Analytics | Independent Python answers for ten advanced/optional reports and five experiment queries at three sizes; two equivalent-query comparisons with repeated complete-statement timing | Persistent-connection experiments with randomized order and 20 runs; report variation and compare results with the present measurements |
| Data Modelling | Original nine-table design, complete diagrams, FD/key/normalization evidence and ownership rules; skewed fixtures retain constraints | Evaluate a status-history extension through explicit requirements, keys, FDs and migration checks before implementing it |
| Back-end Engineering | Four page-I/O operator examples, nested-loop/hash/sort-merge models, real MySQL plans, two independent index trials and a corrected slow report | Two-connection scheduling tests and a small authenticated API with prepared statements and owner-access tests |

## Module evidence

- Relational design: identifiers, multiplicities, FDs, minimal bases, FD projection, BCNF, 3NF and MVD/4NF examples remain in the design documents. Weak entities, inheritance and the eight design-quality criteria are retained.
- Advanced SQL: eight reports, four equivalence pairs, two views, a scheduling transaction and optional CTE/window reports remain in [the SQL guide](ADVANCED_SQL.md). R3 now preaggregates AVG; correlated examples remain in E2 and the final workload comparison.
- Analysing Query Algorithms: [method and models](QUERY_ALGORITHMS.md) cover selection, projection/deduplication, sorting, join algorithms, access paths, estimates, selectivity and buffer limits. [Measured results](QUERY_RESULTS.md) map actual operators and comparisons to saved evidence. Textbook I/O estimates are not measured disk reads.

The base tables and 59 columns are unchanged. Experimental indexes are created only in disposable databases and removed after independent trials. No new diagram or normalization claim is needed for those access-path experiments. The original design and migration suites are rerun in the final regression.

The future plan connects these competencies with operating systems, software engineering, security, algorithms and experimental methods as proposed learning areas, without claiming enrollment or experience. Each member's proposed before/after query explanation and peer review makes personal growth assessable outside the course rubric.

## Relational-algebra examples retained

With `a := ρ_a(Application)` and `b := ρ_b(Application)`, application uniqueness is:

`σ_(a.student_id=b.student_id ∧ a.posting_id=b.posting_id ∧ a.application_id≠b.application_id)(a × b) = ∅`.

The Student FD student_id -> full_name can be expressed using renamed copies s and t:

`σ_(s.student_id=t.student_id ∧ s.full_name≠t.full_name)(s × t) = ∅`.

The cross-table resume-ownership rule uses explicit joins on application_id and resume_id. A natural join on both student_id columns could discard the mismatches it is meant to detect. Optional-value qualifications are in NORMALIZATION.md.
