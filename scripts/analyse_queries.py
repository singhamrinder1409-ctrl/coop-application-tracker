#!/usr/bin/env python3
"""Build deterministic disposable fixtures, verify results, then measure query plans.

Python standard library only. MYSQL_BIN, MYSQL_SOCKET and MYSQL_USER work as in
verify.py. Never uses the normal demonstration database or drops a database.
"""

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import re
import statistics
import subprocess
import tempfile
import time
import uuid
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

if not __debug__:
    raise SystemExit(
        "Verification requires assertions. Run without -O or PYTHONOPTIMIZE."
    )

ROOT = Path(__file__).resolve().parents[1]
STATUS = ["saved", "applied", "interview", "offer", "rejected", "withdrawn"]
INDEXES = {
    "interview_time": ("Interview", "idx_final_interview_time"),
    "application_date": ("Application", "idx_final_application_date"),
}


def named_queries(path):
    parts = re.split(r"^-- name: (\w+)\s*$", path.read_text(), flags=re.M)
    assert len(parts) > 1, path
    return {parts[i]: parts[i + 1].strip().rstrip(";") for i in range(1, len(parts), 2)}


def strings(rows):
    return [
        tuple("NULL" if value is None else str(value) for value in row) for row in rows
    ]


def digest(rows):
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def fixture(size, seed):
    if size < 12:
        raise ValueError("Use at least twelve applications")
    hot_target = size // 2
    hot_students = math.ceil(hot_target / 100)
    cold_students = max(10, size // 10)
    student_count = hot_students + cold_students + 2
    names = {
        s: ("Sample Student" if s in (7, 8) else f"Sample Student {s}")
        for s in range(1, student_count + 1)
    }
    apps = []
    interviews = []
    assignments = []
    offers = []
    for i in range(1, size + 1):
        if i <= hot_target:
            student = (i - 1) // 100 + 1
            posting = (i - 1) % 100 + 1
        else:
            j = i - hot_target - 1
            student = hot_students + 1 + j % cold_students
            posting = 1 + (j // cold_students + student * 7 + seed) % 100
        priority = (i + seed) % 5 + 1
        applied = (
            None
            if (i + seed) % 7 == 0
            else str(date(2026, 10, 1) + timedelta(days=i % 28))
        )
        source = None if (i + seed) % 11 == 0 else "Sample portal"
        status = (i + seed) % 6 + 1
        apps.append(
            (
                i,
                student,
                posting,
                status,
                applied,
                source,
                priority,
                "Sample note " + "x" * 120,
            )
        )
        if i % 4:
            assignments.append((i, 2 * student - 1 + i % 2))
        rounds = 2 if i % 3 == 0 else (1 if i % 5 == 0 else 0)
        for r in range(1, rounds + 1):
            scheduled = (
                str(date(2026, 11, 1) + timedelta(days=(i + r) % 28)) + " 10:00:00"
            )
            interviews.append((len(interviews) + 1, i, r, "video", scheduled))
        if i % 8 == 0:
            wage = "0.00" if i % 24 == 0 else (None if i % 16 == 0 else "25.00")
            offers.append((len(offers) + 1, i, wage, "2026-11-02", "2026-11-09"))
    assert len({(a[1], a[2]) for a in apps}) == size
    students = [
        (
            s,
            names[s],
            f"sample_{s}",
            None if s % 3 else f"s{s}@example.com",
            "Computer Science" if s % 3 == 0 else "Software Engineering",
        )
        for s in names
    ]
    employers = [(e, f"Sample Employer {e}") for e in range(1, 21)]
    postings = [
        (
            p,
            (p - 1) % 20 + 1,
            f"Sample Job {p}",
            "Spring 2027",
            ["remote", "hybrid", "in_person"][p % 3],
            "2026-10-01",
            "2026-10-31",
            "open" if p <= 100 and p % 3 else "closed",
        )
        for p in range(1, 121)
    ]
    resumes = [
        (2 * s - 2 + version, s, f"Version {version}", version, "2026-09-01")
        for s in names
        for version in (1, 2)
    ]
    return {
        "Student": students,
        "Employer": employers,
        "JobPosting": postings,
        "ApplicationStatus": [(i + 1, n, int(i >= 4)) for i, n in enumerate(STATUS)],
        "ResumeVersion": resumes,
        "Application": apps,
        "ApplicationResume": assignments,
        "Interview": interviews,
        "Offer": offers,
    }


COLUMNS = {
    "Student": "student_id,full_name,username,email,program",
    "Employer": "employer_id,employer_name",
    "JobPosting": "posting_id,employer_id,job_title,work_term,location_type,date_posted,application_deadline,posting_status",
    "ApplicationStatus": "status_id,status_name,is_terminal",
    "ResumeVersion": "resume_id,student_id,resume_label,version_number,created_on",
    "Application": "application_id,student_id,posting_id,status_id,date_applied,source,priority,notes",
    "ApplicationResume": "application_id,resume_id",
    "Interview": "interview_id,application_id,interview_round,interview_type,scheduled_at",
    "Offer": "offer_id,application_id,hourly_wage,offer_date,response_deadline",
}


def literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, int):
        return str(value)
    return "'" + value.replace("'", "''") + "'"


def insert_sql(data):
    statements = []
    for table, rows in data.items():
        for start in range(0, len(rows), 500):
            batch = rows[start : start + 500]
            values = ",".join(
                "(" + ",".join(literal(v) for v in row) + ")" for row in batch
            )
            statements.append(f"INSERT INTO {table}({COLUMNS[table]}) VALUES {values};")
    return "\n".join(statements)


def oracle(data):
    # Python aggregation/set operations, independent of the SQL query formulations.
    students = {s[0]: s[1] for s in data["Student"]}
    postings = {p[0]: p for p in data["JobPosting"]}
    employers = {e[0]: e[1] for e in data["Employer"]}
    apps = data["Application"]
    assigned = {a for a, _ in data["ApplicationResume"]}
    interviewed = {i[1] for i in data["Interview"]}
    offered = {o[1] for o in data["Offer"]}
    by_student = defaultdict(list)
    for app in apps:
        by_student[app[1]].append(app)
    workloads = [
        (
            s,
            students[s],
            len(by_student[s]),
            sum(a[3] not in (5, 6) for a in by_student[s]),
            sum(a[0] in interviewed for a in by_student[s]),
            sum(a[0] in offered for a in by_student[s]),
        )
        for s in students
    ]
    employer_counts = Counter(postings[a[2]][1] for a in apps)
    statuses = Counter(a[3] for a in apps)
    open_postings = {p[0] for p in data["JobPosting"] if p[7] == "open"}
    missing = [a for a in apps if a[0] not in assigned]
    need_action = {a[1] for a in missing} | {s for s in students if not by_student[s]}
    expected = {
        "R1": workloads,
        "R2": [
            (e, employers[e], employer_counts[e])
            for e in employers
            if employer_counts[e] >= 2
        ],
        "R3": [
            (a[0], a[1], a[6])
            for a in apps
            if a[6] * len(by_student[a[1]]) > sum(x[6] for x in by_student[a[1]])
        ],
        "R4": [
            (s, students[s])
            for s in students
            if not any(a[0] in interviewed for a in by_student[s])
        ],
        "R5": [(a[0], a[1]) for a in missing],
        "R6": [(s,) for s in sorted(need_action)],
        "R7": [(i + 1, name, statuses[i + 1]) for i, name in enumerate(STATUS)],
        "R8": [
            (s, students[s])
            for s in students
            if open_postings <= {a[2] for a in by_student[s] if a[4] is not None}
        ],
        "O1": [
            (
                i + 1,
                name,
                statuses[i + 1],
                str(
                    (Decimal(100) * statuses[i + 1] / len(apps)).quantize(
                        Decimal(".01"), rounding=ROUND_HALF_UP
                    )
                ),
            )
            for i, name in enumerate(STATUS)
        ],
    }
    ranks = []
    for s in students:
        for rank, a in enumerate(
            sorted(by_student[s], key=lambda a: (a[6], a[2], a[0])), 1
        ):
            ranks.append((s, a[0], a[6], rank))
    expected["O2"] = ranks
    scheduled = {i[1] for i in data["Interview"] if "2026-11-10" <= i[4] < "2026-11-12"}
    expected["interviews_exists"] = [(i,) for i in sorted(scheduled)]
    expected["interviews_join"] = expected["interviews_exists"]
    counts = [(s, len(by_student[s])) for s in students]
    expected["workload_correlated"] = counts
    expected["workload_grouped"] = counts
    filtered = sorted(
        (
            a
            for a in apps
            if a[4] is not None and "2026-10-10" <= a[4] < "2026-10-20" and a[6] <= 2
        ),
        key=lambda a: (a[4], a[0]),
    )[:20]
    expected["date_priority"] = [(a[0], a[4], a[6]) for a in filtered]
    return {name: strings(rows) for name, rows in expected.items()}


def check_generator():
    sample = fixture(12, 370)
    expected = oracle(sample)
    assert {t: len(r) for t, r in sample.items()} == {
        "Student": 13,
        "Employer": 20,
        "JobPosting": 120,
        "ApplicationStatus": 6,
        "ResumeVersion": 26,
        "Application": 12,
        "ApplicationResume": 9,
        "Interview": 10,
        "Offer": 1,
    }
    assert expected["R1"][0] == ("1", "Sample Student 1", "6", "4", "3", "0")
    assert expected["R1"][2] == ("3", "Sample Student 3", "1", "1", "0", "1")
    assert expected["R3"] == [("2", "1", "3"), ("3", "1", "4"), ("4", "1", "5")]
    assert expected["interviews_exists"] == [("9",)]
    assert expected["date_priority"] == [
        ("10", "2026-10-11", "1"),
        ("11", "2026-10-12", "2"),
    ]
    assert digest(sample) == digest(fixture(12, 370))
    assert digest(sample) != digest(fixture(12, 371))
    print("PASS eight independent small-fixture/determinism checks", flush=True)


class MySQL:
    def __init__(self):
        self.args = [
            os.environ.get("MYSQL_BIN", "mysql"),
            "--batch",
            "--raw",
            "--skip-column-names",
            "-u",
            os.environ.get("MYSQL_USER", "root"),
        ]
        if os.environ.get("MYSQL_SOCKET"):
            self.args += ["--socket=" + os.environ["MYSQL_SOCKET"]]
        self.db = None

    def run(self, source, database=True):
        result = subprocess.run(
            self.args + ([self.db] if database and self.db else []),
            input=source,
            text=True,
            capture_output=True,
            timeout=180,
        )
        if result.returncode:
            raise RuntimeError(result.stderr)
        return result.stdout

    def rows(self, source):
        return [tuple(line.split("\t")) for line in self.run(source).splitlines()]

    def load(self, path):
        return self.run(
            path.read_text().replace("coop_application_tracker_sprint1", self.db)
        )


def write_tsv(path, fields, rows):
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def root_time(plan):
    found = re.search(
        r"actual time=([\d.eE+-]+)\.\.([\d.eE+-]+) rows=([\d.eE+-]+) loops=(\d+)", plan
    )
    if not found or found[4] != "1":
        raise ValueError(
            "Expected an executed root iterator with one loop: " + plan[:500]
        )
    return float(found[2]), float(found[3])


def timed_plan(mysql, query):
    """Time the whole instrumented statement, including dependent subqueries."""
    source = (
        "EXPLAIN ANALYZE "
        + query.rstrip(";")
        + ";\n"
        + (
            "SELECT '__FINAL_STATEMENT_MS__', TIMER_WAIT/1000000000 "
            "FROM performance_schema.events_statements_history "
            "WHERE THREAD_ID=(SELECT THREAD_ID FROM performance_schema.threads "
            "WHERE PROCESSLIST_ID=CONNECTION_ID()) "
            "AND SQL_TEXT LIKE 'EXPLAIN ANALYZE%' ORDER BY EVENT_ID DESC LIMIT 1;"
        )
    )
    output = mysql.run(source)
    plan, marker, tail = output.rpartition("__FINAL_STATEMENT_MS__\t")
    if not marker or tail.strip() == "NULL":
        raise RuntimeError(
            "Statement timing unavailable: enable timed statement history and allow Performance Schema reads"
        )
    elapsed = float(tail.strip())
    if elapsed < 0:
        raise ValueError("Negative statement timer")
    return plan.rstrip(), elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--sizes", nargs="+", type=int, default=[1000, 10000, 50000])
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--seed", type=int, default=370)
    options = parser.parse_args()
    if (
        options.runs < 1
        or any(n < 12 for n in options.sizes)
        or len(set(options.sizes)) != len(options.sizes)
    ):
        parser.error("Use distinct sizes >= 12 and at least one measured run")
    check_generator()
    output = options.output_dir.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error(
            "Output directory must be empty or absent; keep previous runs separately"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    pending = Path(tempfile.mkdtemp(prefix="final_pending_", dir=output.parent))
    mysql = MySQL()
    version = mysql.run("SELECT VERSION();", False).strip()
    match = re.match(r"(\d+)\.(\d+)\.(\d+)", version)
    if not match or tuple(map(int, match.groups())) < (8, 0, 18):
        raise SystemExit("EXPLAIN ANALYZE needs MySQL 8.0.18 or later")
    consumers = mysql.rows(
        "SELECT NAME,ENABLED FROM performance_schema.setup_consumers WHERE NAME IN ('events_statements_current','events_statements_history') ORDER BY NAME;"
    )
    if len(consumers) != 2 or any(row[1] != "YES" for row in consumers):
        raise SystemExit(
            "Require enabled Performance Schema statement current/history consumers; no settings are changed automatically"
        )
    timed_plan(mysql, "SELECT 1")
    queries = named_queries(ROOT / "supporting-files/final/queries.sql")
    candidates = named_queries(ROOT / "supporting-files/final/index_candidates.sql")
    reports = named_queries(ROOT / "supporting-files/sprint2/reports.sql")
    reports.update(
        named_queries(ROOT / "supporting-files/sprint2/optional_reports.sql")
    )
    assert set(candidates) == set(INDEXES)
    assert len(queries) == 5 and len(reports) == 10
    results = []
    measurements = []
    summaries = []
    plans = []
    index_rows = []
    table_rows = []
    manifests = []
    settings = (
        mysql.run(
            "SELECT @@innodb_page_size, @@innodb_buffer_pool_size, @@join_buffer_size, @@sort_buffer_size, @@sql_mode, @@optimizer_switch;",
            False,
        )
        .strip()
        .split("\t")
    )
    run = {
        "mysql_version": version,
        "platform": platform.system(),
        "machine": platform.machine(),
        "python_version": platform.python_version(),
        "seed": options.seed,
        "sizes": options.sizes,
        "measured_runs": options.runs,
        "warmups_per_configuration": 1,
        "timing_scope": "Performance Schema TIMER_WAIT milliseconds for the complete EXPLAIN ANALYZE statement; root iterator retained as diagnostic only; client wall includes CLI startup/transport and timer lookup",
        "statement_consumers": dict(consumers),
        "cache": "warm/uncontrolled; correctness queries and warmup already read the data; no cold-cache claim",
        "server_settings": dict(
            zip(
                [
                    "innodb_page_size",
                    "innodb_buffer_pool_size",
                    "join_buffer_size",
                    "sort_buffer_size",
                    "sql_mode",
                    "optimizer_switch",
                ],
                settings,
            )
        ),
    }
    inventory_sql = (
        "SELECT table_name,index_name,non_unique,GROUP_CONCAT(column_name ORDER BY seq_in_index) "
        "FROM information_schema.statistics WHERE table_schema=DATABASE() "
        "GROUP BY table_name,index_name,non_unique ORDER BY table_name,index_name;"
    )
    for size in options.sizes:
        mysql.db = "coop_final_" + uuid.uuid4().hex[:10] + "_" + str(size)
        data = fixture(size, options.seed)
        expected = oracle(data)
        initial = (
            (ROOT / "schema.sql")
            .read_text()
            .replace("coop_application_tracker_sprint1", mysql.db)
            .replace("CREATE DATABASE IF NOT EXISTS", "CREATE DATABASE")
        )
        mysql.run(initial, False)
        mysql.run(insert_sql(data))
        mysql.load(ROOT / "supporting-files/sprint2/views.sql")
        mysql.load(ROOT / "supporting-files/sprint2/transactions.sql")
        mysql.run("ANALYZE TABLE " + ",".join(data) + ";")
        counts = {table: len(rows) for table, rows in data.items()}
        actual_counts = {
            table: int(mysql.rows(f"SELECT COUNT(*) FROM {table};")[0][0])
            for table in data
        }
        assert actual_counts == counts, (actual_counts, counts)
        results.append(
            (
                size,
                "baseline",
                "nine fixture row counts",
                "PASS",
                len(data),
                digest(actual_counts),
            )
        )
        violations = mysql.rows("""SELECT
          (SELECT COUNT(*) FROM Application a LEFT JOIN Student s ON s.student_id=a.student_id WHERE s.student_id IS NULL),
          (SELECT COUNT(*) FROM Application a LEFT JOIN JobPosting p ON p.posting_id=a.posting_id WHERE p.posting_id IS NULL),
          (SELECT COUNT(*) FROM Application a LEFT JOIN ApplicationStatus st ON st.status_id=a.status_id WHERE st.status_id IS NULL),
          (SELECT COUNT(*) FROM Application WHERE priority IS NULL OR priority NOT BETWEEN 1 AND 5),
          (SELECT COUNT(*) FROM ApplicationResume ar JOIN Application a USING(application_id) JOIN ResumeVersion r USING(resume_id) WHERE a.student_id<>r.student_id),
          (SELECT COUNT(*) FROM (SELECT student_id,posting_id FROM Application GROUP BY student_id,posting_id HAVING COUNT(*)>1) d),
          (SELECT COUNT(*) FROM Interview WHERE interview_round<=0),
          (SELECT COUNT(*) FROM Offer WHERE hourly_wage<0 OR response_deadline<offer_date),
          (SELECT COUNT(*) FROM JobPosting WHERE application_deadline<date_posted),
          (SELECT COUNT(*) FROM ResumeVersion WHERE version_number<=0),
          (SELECT COUNT(*) FROM ApplicationStatus WHERE is_terminal NOT IN (0,1));""")
        assert violations == [("0",) * 11], violations
        results.append(
            (
                size,
                "baseline",
                "eleven integrity violation counts",
                "PASS",
                11,
                digest(violations),
            )
        )
        for name, query in reports.items():
            actual = mysql.rows(query + ";")
            assert actual == expected[name], (
                size,
                name,
                actual[:5],
                expected[name][:5],
            )
            results.append(
                (size, "baseline", name, "PASS", len(actual), digest(actual))
            )
        initial_indexes = mysql.rows(inventory_sql)
        for state in ["baseline", "interview_time", "application_date"]:
            if state != "baseline":
                mysql.run(candidates[state] + ";")
            mysql.run(
                "ANALYZE TABLE "
                + ",".join(data)
                + "; SET SESSION information_schema_stats_expiry=0;"
            )
            for row in mysql.rows(inventory_sql):
                index_rows.append((size, state) + row)
            for row in mysql.rows(
                "SELECT table_name,table_rows,data_length,index_length FROM information_schema.tables WHERE table_schema=DATABASE() AND table_type='BASE TABLE' ORDER BY table_name;"
            ):
                table_rows.append((size, state) + row)
            if state != "baseline":
                for name, query in reports.items():
                    actual = mysql.rows(query + ";")
                    assert actual == expected[name], (size, state, name)
                    results.append(
                        (size, state, name, "PASS", len(actual), digest(actual))
                    )
            for name, query in queries.items():
                actual = mysql.rows(query + ";")
                assert actual == expected[name], (
                    size,
                    state,
                    name,
                    actual[:5],
                    expected[name][:5],
                )
                results.append((size, state, name, "PASS", len(actual), digest(actual)))
                explain = mysql.run("EXPLAIN " + query + ";")
                warmup, _ = timed_plan(mysql, query)
                root_time(warmup)
                plans += [
                    f"SIZE {size} | STATE {state} | QUERY {name}",
                    "EXPLAIN",
                    explain.rstrip(),
                    "EXPLAIN ANALYZE (warmup)",
                    warmup.rstrip(),
                    "",
                ]
            # Alternate formulation order between rounds to reduce fixed-order bias.
            for repeat in range(1, options.runs + 1):
                order = list(queries) if repeat % 2 else list(reversed(queries))
                for name in order:
                    start = time.perf_counter()
                    plan, statement_ms = timed_plan(mysql, queries[name])
                    wall_ms = (time.perf_counter() - start) * 1000
                    server_ms, returned = root_time(plan)
                    assert returned == len(expected[name]), (
                        size,
                        state,
                        name,
                        returned,
                    )
                    measurements.append(
                        (
                            size,
                            state,
                            name,
                            repeat,
                            statement_ms,
                            wall_ms,
                            int(returned),
                            server_ms,
                        )
                    )
            for name in queries:
                group = [r for r in measurements if r[:3] == (size, state, name)]
                summaries.append(
                    (
                        size,
                        state,
                        name,
                        len(expected[name]),
                        statistics.median(r[4] for r in group),
                        min(r[4] for r in group),
                        max(r[4] for r in group),
                        statistics.median(r[5] for r in group),
                    )
                )
            if state != "baseline":
                table, index = INDEXES[state]
                mysql.run(f"DROP INDEX {index} ON {table};")
                assert mysql.rows(inventory_sql) == initial_indexes
            print(
                f"PASS size={size} state={state}: five query results checked; {options.runs} runs each",
                flush=True,
            )
        manifests.append(
            {
                "applications": size,
                "database": mysql.db,
                "seed": options.seed,
                "row_counts": counts,
                "logical_fixture_sha256": digest(data),
                "hot_applications": size // 2,
                "unfilled_postings": len(
                    {p[0] for p in data["JobPosting"]}
                    - {a[2] for a in data["Application"]}
                ),
                "zero_application_students": sum(
                    row[2] == "0" for row in expected["R1"]
                ),
                "notes": "Half of applications concentrated in hot students; two resume versions per student; multiple interviews, missing selections/dates/sources and NULL/zero wages.",
            }
        )
    write_tsv(
        pending / "checks.tsv",
        ["applications", "index_state", "check", "result", "row_count", "sha256"],
        results,
    )
    write_tsv(
        pending / "timings.tsv",
        [
            "applications",
            "index_state",
            "query",
            "run",
            "server_statement_ms",
            "client_wall_ms",
            "returned_rows",
            "server_root_ms",
        ],
        measurements,
    )
    write_tsv(
        pending / "summary.tsv",
        [
            "applications",
            "index_state",
            "query",
            "returned_rows",
            "median_server_ms",
            "min_server_ms",
            "max_server_ms",
            "median_client_ms",
        ],
        summaries,
    )
    write_tsv(
        pending / "indexes.tsv",
        ["applications", "index_state", "table", "index", "non_unique", "columns"],
        index_rows,
    )
    write_tsv(
        pending / "table_stats.tsv",
        [
            "applications",
            "index_state",
            "table",
            "estimated_rows",
            "estimated_data_bytes",
            "estimated_index_bytes",
        ],
        table_rows,
    )
    (pending / "plans.txt").write_text("\n".join(plans))
    (pending / "environment.json").write_text(json.dumps(run, indent=2) + "\n")
    (pending / "datasets.json").write_text(json.dumps(manifests, indent=2) + "\n")
    (pending / "verification.txt").write_text(
        f"ALL FINAL EXPERIMENT CHECKS PASSED\n8 small-fixture/determinism checks\n{len(results)} result/integrity checks\n{len(measurements)} measured executions\n{len(summaries)} query/index/scale configurations\nBoth candidate indexes were removed after each independent trial.\nAll generated databases retained for inspection.\n"
    )
    if output.exists():
        output.rmdir()
    pending.replace(output)
    print(
        f"Complete: {len(results)} checks, {len(measurements)} measurements; saved to {output}",
        flush=True,
    )


if __name__ == "__main__":
    main()
