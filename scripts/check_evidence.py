#!/usr/bin/env python3
"""Check the saved final experiment package without needing a running database.

This checks consistency and unchanged inputs. It does not replace rerunning SQL.
"""

import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

from analyse_queries import INDEXES, ROOT, digest, fixture, oracle, root_time
from extend_experiments import interview_table

if not __debug__:
    raise SystemExit(
        "Verification requires assertions. Run without -O or PYTHONOPTIMIZE."
    )


def rows(path):
    with path.open() as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def fingerprints(folder):
    lines = (folder / "inputs.sha256").read_text().splitlines()
    assert lines, "Empty input manifest"
    for line in lines:
        expected, name = line.split("  ", 1)
        target = (ROOT / name).resolve()
        assert target.is_relative_to(ROOT), "Input outside repository"
        assert hashlib.sha256(target.read_bytes()).hexdigest() == expected, name


def check_final(folder):
    fingerprints(folder)
    env = json.loads((folder / "environment.json").read_text())
    assert env["sizes"] == [1000, 10000, 50000] and env["seed"] == 370
    assert env["measured_runs"] == 5 and env["warmups_per_configuration"] == 1
    datasets = json.loads((folder / "datasets.json").read_text())
    assert [d["applications"] for d in datasets] == env["sizes"]
    expected = {}
    checks = rows(folder / "checks.tsv")
    assert len(checks) == 141
    seen = set()
    for manifest in datasets:
        size = manifest["applications"]
        data = fixture(size, manifest["seed"])
        assert manifest["logical_fixture_sha256"] == digest(data)
        counts = {k: len(v) for k, v in data.items()}
        assert manifest["row_counts"] == counts
        answers = oracle(data)
        for state in ("baseline", *INDEXES):
            for name, answer in answers.items():
                expected[(str(size), state, name)] = answer
        expected[(str(size), "baseline", "nine fixture row counts")] = counts
        expected[(str(size), "baseline", "eleven integrity violation counts")] = [
            ("0",) * 11
        ]
    for row in checks:
        key = tuple(row[k] for k in ("applications", "index_state", "check"))
        assert key not in seen, ("Duplicate check", key)
        seen.add(key)
        answer = expected[key]
        # The violation check records eleven scalar counts within one SQL row.
        count = 11 if key[2] == "eleven integrity violation counts" else len(answer)
        assert row["result"] == "PASS" and int(row["row_count"]) == count, key
        assert row["sha256"] == digest(answer), ("Answer digest", key)
    assert seen == set(expected)
    timings = rows(folder / "timings.tsv")
    summaries = rows(folder / "summary.tsv")
    assert len(timings) == 225 and len(summaries) == 45
    groups = defaultdict(list)
    for row in timings:
        key = tuple(row[k] for k in ("applications", "index_state", "query"))
        assert int(row["returned_rows"]) == len(expected[key]), key
        for field in ("server_statement_ms", "client_wall_ms", "server_root_ms"):
            number = float(row[field])
            assert math.isfinite(number) and number >= 0, (key, field)
        groups[key].append(row)
    assert len(groups) == 45
    seen = set()
    for row in summaries:
        key = tuple(row[k] for k in ("applications", "index_state", "query"))
        assert key not in seen
        seen.add(key)
        group = groups[key]
        assert sorted(int(r["run"]) for r in group) == [1, 2, 3, 4, 5]
        values = [float(r["server_statement_ms"]) for r in group]
        assert float(row["median_server_ms"]) == statistics.median(values), key
        assert float(row["min_server_ms"]) == min(values) and float(
            row["max_server_ms"]
        ) == max(values), key
        assert float(row["median_client_ms"]) == statistics.median(
            float(r["client_wall_ms"]) for r in group
        ), key
        assert int(row["returned_rows"]) == len(expected[key])
    assert seen == set(groups)
    indexes = rows(folder / "indexes.tsv")
    for size in env["sizes"]:

        def inventory(state):
            return {
                (r["table"], r["index"], r["non_unique"], r["columns"])
                for r in indexes
                if r["applications"] == str(size) and r["index_state"] == state
            }

        baseline = inventory("baseline")
        assert ("Application", "student_id", "0", "student_id,posting_id") in baseline
        for state, (table, index) in INDEXES.items():
            columns = (
                "scheduled_at,application_id"
                if state == "interview_time"
                else "date_applied,application_id,priority"
            )
            assert inventory(state) == baseline | {(table, index, "1", columns)}
    stats = rows(folder / "table_stats.tsv")
    assert len(stats) == 81
    assert len({(r["applications"], r["index_state"], r["table"]) for r in stats}) == 81
    for row in stats:
        assert int(row["estimated_rows"]) >= 0
        assert (
            int(row["estimated_data_bytes"]) > 0
            and int(row["estimated_index_bytes"]) >= 0
        )
    plans = (folder / "plans.txt").read_text()
    for key in groups:
        label = f"SIZE {key[0]} | STATE {key[1]} | QUERY {key[2]}"
        assert plans.count(label + "\n") == 1, label
        section = plans.split(label + "\n", 1)[1].split("\nSIZE ", 1)[0]
        assert "EXPLAIN\n" in section and "EXPLAIN ANALYZE (warmup)\n" in section
        assert root_time(section)[1] == len(expected[key]), key
    print("PASS final input hashes, deterministic fixtures and all 141 answer digests")
    print(
        "PASS 225 timings, 45 summaries/plans, candidate inventories and 81 storage rows"
    )


def check_extra(folder):
    fingerprints(folder)
    values = rows(folder / "selectivity_runs.tsv")
    summaries = rows(folder / "selectivity.tsv")
    assert len(values) == 90 and len(summaries) == 18
    seen = set()
    plans = (folder / "plans.txt").read_text()
    for row in summaries:
        key = tuple(row[k] for k in ("applications", "index_state", "window_days"))
        assert key not in seen
        seen.add(key)
        data = fixture(int(row["applications"]), 370)
        # Fixtures cycle through November days 1..28; windows start on day one.
        matching = [
            i for i in data["Interview"] if int(i[4][8:10]) <= int(row["window_days"])
        ]
        label = f"SIZE {key[0]} STATE {key[1]} DAYS {key[2]}"
        assert plans.count(label + "\n") == 1
        section = plans.split(label + "\n", 1)[1].split("\nSIZE ", 1)[0]
        plan_json, _ = json.JSONDecoder().raw_decode(section.lstrip())
        table = interview_table(plan_json)
        assert table is not None
        estimate = (
            float(table["rows_examined_per_scan"]) * float(table["filtered"]) / 100
        )
        assert float(row["estimated_matching_interviews"]) == estimate
        assert row["access_type"] == table["access_type"] and row[
            "chosen_index"
        ] == table.get("key", "NONE")
        assert root_time(section)[1] == len({i[1] for i in matching})
        assert int(row["total_interviews"]) == len(data["Interview"])
        assert int(row["matching_interviews"]) == len(matching)
        assert int(row["returned_applications"]) == len({i[1] for i in matching})
        group = [
            r
            for r in values
            if tuple(r[k] for k in ("applications", "index_state", "window_days"))
            == key
        ]
        assert sorted(int(r["run"]) for r in group) == [1, 2, 3, 4, 5]
        times = [float(r["server_statement_ms"]) for r in group]
        assert all(math.isfinite(t) and t >= 0 for t in times)
        assert float(row["median_server_ms"]) == statistics.median(times)
        assert float(row["min_server_ms"]) == min(times) and float(
            row["max_server_ms"]
        ) == max(times)
    assert seen == {
        (str(n), s, str(w))
        for n in (1000, 10000, 50000)
        for s in ("baseline", "interview_time")
        for w in (2, 14, 28)
    }
    inserted = rows(folder / "insert_runs.tsv")
    assert len(inserted) == 15
    assert {(r["run"], r["index_state"]) for r in inserted} == {
        (str(i), s) for i in range(1, 6) for s in ("baseline", *INDEXES)
    }
    for r in inserted:
        assert (r["applications"], r["interviews"], r["insert_statements"]) == (
            "10000",
            "8000",
            "36",
        )
        assert (
            math.isfinite(float(r["server_insert_ms"]))
            and float(r["server_insert_ms"]) > 0
        )
    print(
        "PASS additional window counts, 90 timings, 18 summaries and 15 insert measurements"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, default=ROOT / "evidence/final")
    args = parser.parse_args()
    check_final(args.evidence_dir)
    extra = args.evidence_dir / "additional"
    assert extra.is_dir(), "Additional experiment evidence is missing"
    check_extra(extra)
    print(
        "Saved evidence is internally consistent. Rerun database tools to verify SQL execution independently."
    )


if __name__ == "__main__":
    main()
