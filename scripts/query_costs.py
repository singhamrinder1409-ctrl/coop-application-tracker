#!/usr/bin/env python3
"""Worked page-I/O models with independent numeric checks; not MySQL timings."""

import math

if not __debug__:
    raise SystemExit(
        "Verification requires assertions. Run without -O or PYTHONOPTIMIZE."
    )


def require_pages(pages, buffers):
    if pages < 1 or buffers < 3:
        raise ValueError("Use positive page counts and at least three buffer pages")


def merge_passes(pages, buffers):
    require_pages(pages, buffers)
    runs = math.ceil(pages / buffers)
    passes = 0
    while runs > 1:
        runs = math.ceil(runs / (buffers - 1))
        passes += 1
    return passes


def external_sort(pages, buffers, stream_final=False):
    passes = merge_passes(pages, buffers)
    # Fully materialized: read/write initial runs and every merge pass.
    return 2 * pages * (1 + passes) - (pages if stream_final else 0)


def distinct_projection(input_pages, projected_pages, result_pages, buffers):
    require_pages(input_pages, buffers)
    if not 1 <= result_pages <= projected_pages <= input_pages:
        raise ValueError("Expected result <= projected <= input pages")
    if projected_pages <= buffers:
        return input_pages + result_pages
    passes = merge_passes(projected_pages, buffers)
    # Read full-width input; write projected runs; merge; deduplicate in final pass.
    return (
        input_pages
        + projected_pages
        + 2 * projected_pages * (passes - 1)
        + projected_pages
        + result_pages
    )


def block_join(outer_pages, inner_pages, buffers):
    require_pages(outer_pages, buffers)
    require_pages(inner_pages, buffers)
    return outer_pages + math.ceil(outer_pages / (buffers - 2)) * inner_pages


def hash_join(left_pages, right_pages, buffers):
    require_pages(left_pages, buffers)
    require_pages(right_pages, buffers)
    build = min(left_pages, right_pages)
    total = left_pages + right_pages
    if build <= buffers - 2:
        return total, "one-pass build fits"
    if math.ceil(build / (buffers - 1)) <= buffers - 2:
        return 3 * total, "two-pass uniform partitions fit"
    return None, "more passes needed; no two-pass estimate"


def main():
    assert external_sort(1000, 52) == 4000
    assert external_sort(1000, 52, True) == 3000
    assert external_sort(200, 52) == 800
    assert external_sort(1000, 10) == 8000
    assert distinct_projection(1000, 400, 200, 52) == 2000
    assert distinct_projection(1000, 40, 20, 52) == 1020
    assert block_join(1000, 200, 52) == 5000
    assert block_join(200, 1000, 52) == 4200
    assert hash_join(1000, 200, 52)[0] == 3600
    assert hash_join(1000, 200, 302)[0] == 1200
    assert hash_join(1000, 200, 10)[0] is None
    assert 1000 + 100000 * 200 == 20001000
    assert 1000 + 1000 * 200 == 201000
    assert 1000 + 100000 * (3 + 1) == 401000
    assert external_sort(1000, 52) + external_sort(200, 52) + 1200 == 6000
    for operation in [
        lambda: external_sort(1000, 2),
        lambda: block_join(0, 200, 52),
        lambda: distinct_projection(1000, 400, 500, 52),
    ]:
        try:
            operation()
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid model input accepted")
    print("PASS 18 numeric/input checks for page-I/O examples")
    print("Assume B(R)=1000, B(S)=200, T(R)=100000, M=52 pages.")
    print(
        "All costs exclude join-result writes and caching. These are models, not measured I/O."
    )
    print("operator\tpage_ios\tassumption")
    examples = [
        ("selection_scan", 1000, "read each R page"),
        ("selection_clustered_index", 53, "height 3 + 50 contiguous matching pages"),
        (
            "selection_unclustered_index",
            5003,
            "height 3 + 5000 scattered tuple fetches; no cache reuse",
        ),
        ("bag_projection_streamed", 1000, "read R; no materialized result writes"),
        (
            "distinct_projection",
            distinct_projection(1000, 400, 200, 52),
            "400 projected pages; 200 distinct-result pages; one merge pass",
        ),
        (
            "external_sort",
            external_sort(1000, 52),
            "20 runs; fan-in 51; one merge pass; materialized",
        ),
        (
            "external_sort_streamed",
            external_sort(1000, 52, True),
            "omit final output write",
        ),
        ("tuple_nested_loop", 1000 + 100000 * 200, "rescan S per outer tuple"),
        ("page_nested_loop", 1000 + 1000 * 200, "rescan S per outer page"),
        (
            "block_nested_loop_R_outer",
            block_join(1000, 200, 52),
            "50 outer buffer pages",
        ),
        (
            "block_nested_loop_S_outer",
            block_join(200, 1000, 52),
            "swapped outer; four chunks",
        ),
        (
            "index_nested_loop",
            1000 + 100000 * 4,
            "height 3 + one data page per probe; no reuse",
        ),
        (
            "sort_merge",
            external_sort(1000, 52) + external_sort(200, 52) + 1200,
            "both inputs externally sorted/materialized; duplicate groups fit",
        ),
        (
            "hash_join",
            hash_join(1000, 200, 52)[0],
            "two-pass; uniform partitions; no overflow",
        ),
        ("presorted_merge_join", 1200, "inputs already sorted; duplicate groups fit"),
        (
            "larger_memory_hash_join",
            hash_join(1000, 200, 302)[0],
            "M=302; build fits in memory",
        ),
    ]
    for name, cost, assumption in examples:
        print(f"{name}\t{cost}\t{assumption}")
    print(
        "NOTE M=10: smaller build does not fit after one partition pass; two-pass hash estimate rejected."
    )


if __name__ == "__main__":
    main()
