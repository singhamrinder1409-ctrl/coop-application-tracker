#!/usr/bin/env python3
"""Add selectivity and bulk-insert comparisons without changing earlier evidence."""

import argparse
import hashlib
import json
import statistics
import tempfile
import uuid
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from analyse_queries import (
    COLUMNS,
    INDEXES,
    ROOT,
    MySQL,
    fixture,
    insert_sql,
    named_queries,
    root_time,
    strings,
    timed_plan,
    write_tsv,
)

if not __debug__:
    raise SystemExit(
        "Verification requires assertions. Run without -O or PYTHONOPTIMIZE."
    )


def fresh(mysql, size, parents_only=False):
    mysql.db = f"coop_extra_{uuid.uuid4().hex[:10]}_{size}"
    ddl = (
        (ROOT / "schema.sql")
        .read_text()
        .replace("coop_application_tracker_sprint1", mysql.db)
        .replace("CREATE DATABASE IF NOT EXISTS", "CREATE DATABASE")
    )
    mysql.run(ddl, False)
    data = fixture(size, 370)
    loaded = {
        k: v
        for k, v in data.items()
        if not parents_only
        or k not in ("Application", "ApplicationResume", "Interview", "Offer")
    }
    mysql.run(insert_sql(loaded))
    return data


def stats(mysql):
    mysql.run("ANALYZE TABLE Application, Interview;")
    return mysql.rows(
        "SET SESSION information_schema_stats_expiry=0; "
        "SELECT table_name,index_length FROM information_schema.tables "
        "WHERE table_schema=DATABASE() AND table_name IN ('Application','Interview') "
        "ORDER BY table_name;"
    )


def interview_table(node):
    if isinstance(node, dict):
        if node.get("table_name") == "i":
            return node
        for value in node.values():
            found = interview_table(value)
            if found:
                return found
    if isinstance(node, list):
        for value in node:
            found = interview_table(value)
            if found:
                return found
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error("Use an empty or absent output directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    pending = Path(tempfile.mkdtemp(prefix="extra_pending_", dir=output.parent))
    mysql = MySQL()
    timed_plan(mysql, "SELECT 1")
    insert_instrument = mysql.rows(
        "SELECT ENABLED,TIMED FROM performance_schema.setup_instruments WHERE NAME='statement/sql/insert';"
    )
    if insert_instrument != [("YES", "YES")]:
        raise SystemExit(
            "Require an enabled, timed INSERT statement instrument; settings are not changed"
        )
    candidates = named_queries(ROOT / "supporting-files/final/index_candidates.sql")
    measurements, summaries, plans, databases, inserts = [], [], [], [], []
    for size in (1000, 10000, 50000):
        data = fresh(mysql, size)
        databases.append(mysql.db)
        for state in ("baseline", "interview_time"):
            if state != "baseline":
                mysql.run(candidates[state] + ";")
            stats(mysql)
            for days in (2, 14, 28):
                start = date(2026, 11, 1)
                end = start + timedelta(days=days)
                matching = [
                    i for i in data["Interview"] if str(start) <= i[4] < str(end)
                ]
                expected = [(str(i),) for i in sorted({r[1] for r in matching})]
                query = (
                    "SELECT a.application_id FROM Application a WHERE EXISTS ("
                    "SELECT 1 FROM Interview i WHERE i.application_id=a.application_id "
                    f"AND i.scheduled_at>='{start}' AND i.scheduled_at<'{end}') "
                    "ORDER BY a.application_id"
                )
                assert mysql.rows(query + ";") == expected, (size, state, days)
                explain = mysql.run("EXPLAIN FORMAT=JSON " + query + ";")
                table = interview_table(json.loads(explain))
                if table is None:
                    raise ValueError("Interview alias missing from JSON plan")
                estimated = (
                    float(table["rows_examined_per_scan"])
                    * float(table["filtered"])
                    / 100
                )
                warmup, _ = timed_plan(mysql, query)
                plans += [f"SIZE {size} STATE {state} DAYS {days}", explain, warmup]
                values = []
                for run in range(1, 6):
                    plan, elapsed = timed_plan(mysql, query)
                    assert root_time(plan)[1] == len(expected)
                    values.append(elapsed)
                    measurements.append((size, state, days, run, elapsed))
                summaries.append(
                    (
                        size,
                        state,
                        days,
                        len(data["Interview"]),
                        len(matching),
                        len(expected),
                        table["access_type"],
                        table.get("key", "NONE"),
                        estimated,
                        statistics.median(values),
                        min(values),
                        max(values),
                    )
                )
            if state != "baseline":
                table, index = INDEXES[state]
                mysql.run(f"DROP INDEX {index} ON {table};")
        print(
            f"PASS selectivity size={size}: three windows, two index states, exact answers",
            flush=True,
        )
    # Each write trial starts with empty child tables; rotating state order reduces
    # fixed-order bias. Trial zero warms up the workload and is not a measurement.
    for trial in range(6):
        states = ["baseline", "interview_time", "application_date"]
        states = states[trial % 3 :] + states[: trial % 3]
        for state in states:
            data = fresh(mysql, 10000, parents_only=True)
            databases.append(mysql.db)
            if state != "baseline":
                mysql.run(candidates[state] + ";")
            sql = insert_sql({k: data[k] for k in ("Application", "Interview")})
            counter = (
                "SELECT COALESCE(SUM(SUM_TIMER_WAIT),0),COALESCE(SUM(COUNT_STAR),0) "
                "INTO @insert_time,@insert_count FROM performance_schema.events_statements_summary_by_thread_by_event_name "
                "WHERE THREAD_ID=(SELECT THREAD_ID FROM performance_schema.threads "
                "WHERE PROCESSLIST_ID=CONNECTION_ID()) AND EVENT_NAME='statement/sql/insert';"
            )
            result = mysql.rows(
                counter
                + "START TRANSACTION;"
                + sql
                + "COMMIT;"
                + (
                    "SELECT (COALESCE(SUM(SUM_TIMER_WAIT),0)-@insert_time)/1000000000,"
                    "COALESCE(SUM(COUNT_STAR),0)-@insert_count "
                    "FROM performance_schema.events_statements_summary_by_thread_by_event_name "
                    "WHERE THREAD_ID=(SELECT THREAD_ID FROM performance_schema.threads "
                    "WHERE PROCESSLIST_ID=CONNECTION_ID()) AND EVENT_NAME='statement/sql/insert';"
                )
            )
            elapsed, count = result[0]
            assert Decimal(count) == 36 and float(elapsed) > 0, result
            for table in ("Application", "Interview"):
                actual = mysql.rows(
                    f"SELECT {COLUMNS[table]} FROM {table} ORDER BY {COLUMNS[table].split(',')[0]};"
                )
                assert actual == strings(data[table]), (trial, state, table)
            storage = dict(stats(mysql))
            if trial:
                inserts.append(
                    (
                        trial,
                        state,
                        10000,
                        len(data["Interview"]),
                        36,
                        elapsed,
                        storage["Application"],
                        storage["Interview"],
                    )
                )
        print(
            f"PASS bulk-insert trial={trial}: all three states, exact inserted rows",
            flush=True,
        )
    write_tsv(
        pending / "selectivity_runs.tsv",
        ["applications", "index_state", "window_days", "run", "server_statement_ms"],
        measurements,
    )
    write_tsv(
        pending / "selectivity.tsv",
        [
            "applications",
            "index_state",
            "window_days",
            "total_interviews",
            "matching_interviews",
            "returned_applications",
            "access_type",
            "chosen_index",
            "estimated_matching_interviews",
            "median_server_ms",
            "min_server_ms",
            "max_server_ms",
        ],
        summaries,
    )
    write_tsv(
        pending / "insert_runs.tsv",
        [
            "run",
            "index_state",
            "applications",
            "interviews",
            "insert_statements",
            "server_insert_ms",
            "application_index_bytes",
            "interview_index_bytes",
        ],
        inserts,
    )
    (pending / "plans.txt").write_text("\n".join(plans) + "\n")
    (pending / "environment.json").write_text(
        json.dumps(
            {
                "mysql_version": mysql.run("SELECT VERSION();", False).strip(),
                "seed": 370,
                "server_settings": mysql.run(
                    "SELECT @@innodb_page_size,@@innodb_buffer_pool_size,@@sql_mode,@@optimizer_switch;",
                    False,
                ).strip(),
                "databases": databases,
                "warmups": 1,
                "measured_runs": 5,
                "read_timer": "Complete EXPLAIN ANALYZE statement TIMER_WAIT in milliseconds",
                "write_timer": "Sum of 36 INSERT statement TIMER_WAIT values in one transaction; excludes COMMIT, parent loading, DDL, stats and client startup",
                "limits": "Warm/uncontrolled cache, one machine, fixed read state order; write state order rotates; no concurrent writes or update overhead measured",
            },
            indent=2,
        )
        + "\n"
    )
    paths = [
        "scripts/extend_experiments.py",
        "scripts/analyse_queries.py",
        "schema.sql",
        "supporting-files/final/index_candidates.sql",
    ]
    (pending / "inputs.sha256").write_text(
        "".join(
            hashlib.sha256((ROOT / n).read_bytes()).hexdigest() + "  " + n + "\n"
            for n in paths
        )
    )
    (pending / "verification.txt").write_text(
        "PASS 18 exact selectivity result comparisons\nPASS 90 measured selectivity executions with expected row counts\nPASS 18 bulk-insert trials including three unmeasured warmups\nPASS 36 exact inserted-table comparisons\n15 measured insert trials retained; 36 INSERT statements per trial\nAll databases are disposable and retained; normal schema and earlier evidence unchanged.\n"
    )
    if output.exists():
        output.rmdir()
    pending.replace(output)
    print("PASS additional experiment complete", flush=True)


if __name__ == "__main__":
    main()
