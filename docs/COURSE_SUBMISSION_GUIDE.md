# Guide to the final submission

Start with the [final progress report and hypothetical future plan](../SPRINT_PLAN.md). The unchanged [previous report](archive/SPRINT2_REPORT_AND_PLAN.txt) contains the goals against which this work is evaluated.

| Grading criterion | Where to check it |
| --- | --- |
| Achievement of previous goals | The five-goal table maps each promise to its result. [Final evidence](../evidence/final/README.md) includes independent correctness checks, all three dataset sizes, cost models, plans, individual timings and regression results |
| Justification for missed goals | The report explains the original R3 timeout, the rewrite and successful rerun, plus the limits of warm-cache/single-machine measurements. Human recording/access/upload steps are explicitly unverified |
| Course-level growth planning | The hypothetical next plan names Data Analytics, Data Modelling and Back-end Engineering, connects proposed work with related academic/professional skills, and measures individual understanding through before/after explanations and peer review |
| Module-level growth planning | The plan identifies concurrency, authorization, measurement and optional historical-design limitations, with effort estimates and objective acceptance criteria. The module-level follow-through table explicitly maps selection, duplicate elimination, sorting/memory, join algorithms and equivalent-query/index tradeoffs to future checks |

One member submits the repository URL, exact final published hash and measured video. Confirm private-repository access for the instructor and TA. Keep the export below eight minutes to satisfy both supplied length statements. Scripts/checklists for recording stay local; they are not additional repository deliverables. The pasted reference to a formative first attempt does not establish this final submission's assessment weight.

## Earlier commitments and feedback retained

| Earlier requirement | Current location | Verification evidence |
| --- | --- | --- |
| BCNF for every table, with FDs and keys | [Complete bases and table checks](../NORMALIZATION.md#complete-bases-and-table-by-table-checks) | First nine table checks in [final regression](../evidence/final/regression.txt) |
| Complete ERD attributes and relationships | [Conceptual diagram](../CONCEPTUAL_ERD.md), [relational diagram](../ERD.md) | Chen descriptive-attribute and all-nine-FK mapping checks in the same regression |
| ERD-implied FDs, minimal bases and projection | [ERD FDs](../NORMALIZATION.md#fds-in-the-erd), [minimal basis/projection](../NORMALIZATION.md#minimal-basis-and-fd-projection-worked-example) | Closure-equivalence and complete projected-basis checks |
| 3NF and 4NF | [3NF comparison](../NORMALIZATION.md#3nf-why-it-differs-from-bcnf), [4NF discussion](../NORMALIZATION.md#4nf-and-independent-multivalued-facts) | Synthesis, preservation counterexample, tuple-swap and lossless reconstruction checks; domain MVD assumptions remain stated |
| At least five constraints, resume ownership, weak entities and inheritance | [Integrity rules and alternatives](CONSTRAINTS.md) | Database rejection tests, ownership checks and preserved migration results |
| Normal/edge data, useful reports and workflow | [Advanced SQL guide](ADVANCED_SQL.md), [final results](QUERY_RESULTS.md) | Exact report answers, scheduling success/rollback and larger-fixture checks |
| Explicit competencies, limitations and measurable planning | [Final report](../SPRINT_PLAN.md#course-competencies-demonstrated) and its hypothetical plan | Each plan row names a limitation and acceptance test; related academic/professional learning and individual peer review are included |

The supplied Sprint 1 feedback has scores but no written criterion comments. The final mapping addresses delivery traceability and module coverage without attributing additional technical requirements to the TA. No separate rubric-audit file is needed.
