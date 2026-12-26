"""Check the released tables, calculations and figure offline."""

from xml.etree import ElementTree

from analyze import DATA, analyze, read
from plot import render


def expect(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label} differs from the release")


def main():
    sizes = {"coverage": 20, "probes": 20, "phases": 3, "offsets": 82}
    expect({p.stem for p in DATA.glob("*.csv")}, set(sizes), "file set")
    tables = {}
    for name, n in sizes.items():
        rows = read(DATA, name)
        expect(len(rows), n, name)
        for r in rows:
            expect(None not in r and None not in r.values(), True, "table width")
        tables[name] = rows

    metrics = ("calls", "content_n", "text_n", "content_ge30s_n")
    lookup = {(r["group"], r["cohort"]): r for r in tables["coverage"]}
    expect(len(lookup), 20, "coverage keys")
    for group in "QRST":
        for metric in metrics:
            parts = sum(int(lookup[group, x][metric]) for x in ("small", "medium"))
            expect(int(lookup[group, "matched"][metric]), parts, "cohort sum")
    for r in lookup.values():
        n, content, text, slow = (int(r[k]) for k in metrics)
        expect(0 <= slow <= content <= n and 0 <= text <= n, True, "counts")
        expect(int(r["content_median_ms"]) <= int(r["content_p90_ms"]), True, "quantiles")
    for r in tables["phases"]:
        elapsed = int(r["write_total_ms"]) + int(r["post_total_ms"])
        expect(elapsed, int(r["content_total_ms"]), "phase arithmetic")

    result = analyze()
    cov = result["coverage"]
    for key, expected in (("all", (3134, 2548, 82, 152)), ("matched", (967, 548, 23, 10))):
        expect(tuple(cov["cohorts"][key][m] for m in metrics), expected, key)
    expect(cov["medium_Q_minus_T"], {"content_median_ms": -569, "content_p90_ms": 10883},
           "medium contrast")
    p = result["probes"]
    expect(p["web_first_byte_ms"], {"A1": 907, "B1": 830}, "web checks")
    expect(p["upload_attempts"], 18, "uploads")
    batches = p["upload_by_kib_and_entry"]
    expect(batches["4096"]["A"]["completed_ms"], [1632, 3783], "4 MiB A")
    expect(batches["4096"]["B"]["timeouts"], 2, "4 MiB B")
    expect(batches["4096"]["B"]["completed_median_ms"], None, "censoring")
    batch = batches["2048"]["B"]
    expect((batch["attempts"], batch["route_count"], batch["timeouts"]), (7, 3, 1), "2 MiB B")
    expect((min(batch["completed_ms"]), max(batch["completed_ms"])), (14831, 16047), "range")
    expect(result["phases"]["totals"]["calls"], 99, "phase calls")
    expect(result["phases"]["totals"]["text_n"], 8, "phase text count")
    expect(result["phases"]["post_write_share_of_total_pct"]["Y"], 91.26, "Y")
    diff = result["offsets"]
    expect(diff["desktop_minus_gateway"],
           {"n": 8, "min_ms": 4, "median_ms": 6, "max_ms": 10}, "desktop")
    for suffix, n in (("", 74), ("_regular", 71)):
        item = diff["gateway_minus_remote" + suffix]
        expect((item["n"], item["median_ms"]), (n, 596), "remote")
    figure = (DATA.parent / "figures" / "overview.svg").read_text(encoding="utf-8")
    ElementTree.fromstring(figure)
    expect(figure, render(), "SVG")
    print("Verified four tables (125 rows), reported contrasts and SVG.")


if __name__ == "__main__":
    main()
