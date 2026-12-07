# Sources and assistance

## Assignment and baseline

- `Feedback for Project Kick-Off - Fall 2026 CSC 370 A01 A02 X - University of Victoria.pdf`: feedback on BCNF evidence, ERD completeness, competency/current-limitation planning and Advanced Relational Design coverage.
- `Project Sprint 1 - Fall 2026 CSC 370 A01 A02 X - University of Victoria.pdf`: the four grading criteria.
- Sprint 1 assignment text supplied with this project: current scope through Advanced Relational Design, next scope through Advanced SQL, repository URL/hash and video requirements.
- Original kickoff plan, schema and data: preserved in `docs/archive/`.

## Course material

Sean Chester's supplied CSC 370 materials include 14 lecture PDFs, one practice-exam PDF, 16 transcripts and three worksheet archives. `docs/COURSE_ALIGNMENT.md` connects the course topics to the project.

| PDF | Use in this submission |
| --- | --- |
| CSC370-01_ Welcome!-1.pdf | Competency names, slides 6-8 |
| CSC370-02_ Storing Data w_ SQL-1.pdf | CREATE/ALTER TABLE, scalar types and inserting data |
| CSC370-03_ SQL DQL-2.pdf | Retrieval, projection, selection, renaming, joins and set operations |
| CSC370-4 Conceptual Design .pdf | Chen notation, identifiers, attributes, relationships and roles |
| CSC370-05 Multiplicity.pdf | Participation, relationship keys and relational mapping |
| CSC370-06 FD's & Keys.pdf | Domain FDs, closures, keys and superkeys |
| CSC370-07 BCNF Decomposition.pdf | Violating FDs, decomposition and lossless joins |
| CSC370-08_ Constraints in Relational Algebra.pdf | Empty-result/subset constraints, self-joins and referential integrity |
| CSC370-09_ Inheritance.pdf | Subtype and weak-entity alternatives |
| CSC370-10_ Improving Conceptual Designs.pdf | Eight design-quality criteria and transformation classification |
| CSC370-11_ ERDs to FDs_.pdf | Checking identifier/link FDs and conceptual normality |
| CSC370-12_ Projecting FD's.pdf | FD-set equivalence, minimal bases and projection |
| CSC370-23_ 3NF - corrected.pdf | Prime attributes, preservation tradeoffs and synthesis with key augmentation |
| CSC370-24_ 4NF & MVD's.pdf | Tuple-swap definition, MVD properties and 4NF decomposition |

The three worksheets provide practice in ERD keys/DDL, projecting FDs and 3NF synthesis. Their methods are applied to project-shaped examples. The file named `CSC 485A_586F Lectur-transcript.txt` identifies CSC 370 in its opening; it supplies the introductory guidance that visualization is outside scope and APIs are aspirational. Other transcripts support the corresponding lessons. Relative dates in transcripts are not used to set this submission's deadline.

The corrected 3NF deck and closure calculations identify both {city,title} and {theatre,title} as cinema keys. The 4NF review slide 7 gives an inconsistent key statement; the corrected 3NF material and closure calculations support both keys. Course files are referenced without redistributing the supplied PDFs or transcripts.

The ten-page `Fall 2026 CSC 370 A01 A02 X - Data Modelling Practice Exam (1 booklet).pdf` supplies rehearsal formats: explain changed constraints with counterexamples, derive ERD FDs, adjust keys/DDL, and justify design alternatives (questions 16-21). Its movie/ticket examples are not tracker requirements.

## MySQL documentation

- [CREATE TABLE](https://dev.mysql.com/doc/refman/8.4/en/create-table.html): table constraints and explicit storage-engine selection.
- [Trigger syntax and examples](https://dev.mysql.com/doc/refman/8.4/en/trigger-syntax.html): trigger bodies and OLD/NEW references.
- [Stored routines and privileges](https://dev.mysql.com/doc/refman/8.4/en/stored-routines-privileges.html): CREATE ROUTINE, ALTER ROUTINE and EXECUTE permissions.

The changes use the course methods and MySQL interfaces listed above.

## Assistance and review

OpenAI Codex assisted with the SQL changes, verification scripts, diagrams, theory examples and draft documentation.

## Sprint 2 requirements and SQL references

- `Project Sprint 2 - Fall 2026 CSC 370 A01 A02 X - University of Victoria.pdf`: four grading criteria; current progress evidence and next-sprint planning are evaluated separately.
- `Feedback for Project Sprint 1 - Fall 2026 CSC 370 A01 A02 X - University of Victoria.pdf`: 380/400, comprising 90/100/100/90 across the four criteria. There are no written criterion comments in the supplied file.
- Sprint 2 assignment text supplied by the group: current scope through Advanced SQL; next scope through Analysing Query Algorithms; repository URL, exact commit hash, group video and private-repository access requirements. The formula/example conflict is handled by targeting below eight minutes. The pasted formative-weight sentence is not used to infer the actual Sprint 2 assessment weight.
- The unchanged previous plan in `docs/archive/SPRINT1_REPORT_AND_PLAN.md`: source of the six Sprint 2 commitments, including the optional CTE/window goal.
- [CREATE VIEW](https://dev.mysql.com/doc/refman/8.4/en/create-view.html): explicit view columns and invoker security.
- [RESIGNAL](https://dev.mysql.com/doc/refman/8.4/en/resignal.html): preserve the SQL error after rollback in the stored procedure handler.
- [Implicit commits](https://dev.mysql.com/doc/refman/8.4/en/implicit-commit.html): DDL and START TRANSACTION boundaries; nested transactions are not supported by this operation.
- [Common table expressions](https://dev.mysql.com/doc/refman/8.4/en/with.html): O1's named intermediate result sets.
- [Window functions](https://dev.mysql.com/doc/refman/8.4/en/window-functions-usage.html): O2's per-student ROW_NUMBER ranking.

These interfaces were checked against official MySQL documentation. No new application dependencies were added. The existing assistance acknowledgement applies to the Sprint 2 SQL, verification and documentation as well. Advanced SQL and query-algorithm topic lists in the report are labelled project coverage/proposed experiments rather than quotations of material that was not supplied.

## Final requirements and experiment references

- `Project Final Submission - Fall 2026 CSC 370 A01 A02 X - University of Victoria.pdf`: final four-criterion rubric supplied by the group.
- Final assignment text supplied by the group: report against previous promises, explain limitations, and propose a hypothetical extension connecting course competencies with further academic/professional growth. URL, exact hash, group video and recipient access are required. The conflicting length example is handled by targeting below eight minutes; no assessment weight is inferred from the pasted first-attempt sentence.
- Unchanged `docs/archive/SPRINT2_REPORT_AND_PLAN.txt`: the five Sprint 3 commitments and their original success criteria. No new final-specific TA criticism was supplied.
- [EXPLAIN](https://dev.mysql.com/doc/refman/8.4/en/explain.html): actual execution plans and EXPLAIN ANALYZE instrumentation.
- [ANALYZE TABLE](https://dev.mysql.com/doc/refman/8.4/en/analyze-table.html): refresh statistics before comparing index states.
- [InnoDB persistent statistics](https://dev.mysql.com/doc/refman/8.4/en/innodb-persistent-stats.html) and [TABLES metadata](https://dev.mysql.com/doc/refman/8.4/en/information-schema-tables-table.html): row/storage estimates, which are not exact physical query-read counts.
- [Hash joins](https://dev.mysql.com/doc/refman/8.4/en/hash-joins.html) and [block nested-loop/batched access](https://dev.mysql.com/doc/refman/8.4/en/bnl-bka-optimization.html): engine-specific operators; textbook models do not imply every algorithm is exposed by MySQL 8.4.
- [Statement event fields](https://dev.mysql.com/doc/refman/8.4/en/performance-schema-events-statements-current-table.html), [statement history](https://dev.mysql.com/doc/refman/8.4/en/performance-schema-events-statements-history-table.html) and [event timing](https://dev.mysql.com/doc/refman/8.4/en/performance-schema-timing.html): complete statement TIMER_WAIT values and picosecond units. The tool reads the completed EXPLAIN ANALYZE event in the same connection; it does not replace missing statement timing with a partial root timer.

The operator examples are explicit project calculations under stated assumptions, checked by `scripts/query_costs.py`; they are not quotations or engine cost units. The existing assistance acknowledgement also applies to the final SQL, experiments and documentation. No new runtime dependency was added to the repository.

The additional insert experiment reads [statement summary tables](https://dev.mysql.com/doc/refman/8.4/en/performance-schema-statement-summary-tables.html), using per-thread INSERT COUNT_STAR and SUM_TIMER_WAIT deltas rather than resetting global instrumentation. Candidate write costs are scoped to INSERT statements, with COMMIT/setup excluded. EXPLAIN FORMAT=JSON supplies rows_examined_per_scan and filtered; actual matches are calculated independently and checked against the executed plan.
