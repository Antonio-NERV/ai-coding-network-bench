"""Local analysis of published CSV tables. No traffic generation."""

import argparse
import csv
import json
from pathlib import Path
from statistics import median


DATA = Path(__file__).resolve().parent / "data"


def read(directory, table):
    with (directory / (table + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def total(rows, field):
    return sum(int(row[field]) for row in rows)


def coverage(rows):
    totals = {}
    for cohort in ("all", "matched", "small", "medium", "large"):
        sample = [r for r in rows if r["cohort"] == cohort]
        counts = {k: total(sample, k)
                  for k in ("calls", "content_n", "text_n", "content_ge30s_n")}
        for metric in ("content", "text"):
            counts[metric + "_coverage_pct"] = round(
                100 * counts[metric + "_n"] / counts["calls"], 2)
        totals[cohort] = counts
    medium = {r["group"]: {k: int(r[k]) for k in
              ("calls", "content_n", "content_median_ms", "content_p90_ms")}
              for r in rows if r["cohort"] == "medium"}
    # A descriptive contrast selected after inspecting the stratum.
    difference = {k: medium["Q"][k] - medium["T"][k]
                  for k in ("content_median_ms", "content_p90_ms")}
    return {"cohorts": totals, "medium": medium, "medium_Q_minus_T": difference}


def probes(rows):
    web = {r["route"]: int(r["elapsed_ms"]) for r in rows if r["kind"] == "web"}
    uploads = [r for r in rows if r["kind"] == "upload"]
    blocks = {}
    for size, entry in sorted({(int(r["size_kib"]), r["entry"]) for r in uploads}):
        batch = [r for r in uploads
                 if int(r["size_kib"]) == size and r["entry"] == entry]
        times = sorted(int(r["elapsed_ms"]) for r in batch if r["outcome"] == "ok")
        blocks.setdefault(str(size), {})[entry] = {
            "route_count": len({r["route"] for r in batch}),
            "attempts": len(batch),
            "timeouts": sum(r["outcome"] == "timeout" for r in batch),
            "completed_ms": times,
            "completed_median_ms": median(times) if times else None,
        }
    return {"web_first_byte_ms": web, "upload_attempts": len(uploads),
            "upload_by_kib_and_entry": blocks}


def phases(rows):
    overall = {k: total(rows, k) for k in
               ("calls", "text_n", "write_total_ms", "post_total_ms", "content_total_ms")}
    shares = {r["group"]: round(100 * int(r["post_total_ms"]) /
                                int(r["content_total_ms"]), 2) for r in rows}
    return {"totals": overall, "post_write_share_of_total_pct": shares}


def offsets(rows):
    def stats(sample):
        values = [int(r["difference_ms"]) for r in sample]
        return {"n": len(values), "min_ms": min(values),
                "median_ms": median(values), "max_ms": max(values)}

    remote = [r for r in rows if r["comparison"] == "gateway_minus_remote"]
    desktop = [r for r in rows if r["comparison"] == "desktop_minus_gateway"]
    return {"desktop_minus_gateway": stats(desktop),
            "gateway_minus_remote": stats(remote),
            "gateway_minus_remote_regular": stats([r for r in remote
                                                   if r["kind"] == "regular"])}


def analyze(directory=DATA):
    directory = Path(directory)
    return {func.__name__: func(read(directory, func.__name__))
            for func in (coverage, probes, phases, offsets)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA, help="Folder with four CSVs")
    print(json.dumps(analyze(parser.parse_args().data), indent=2, allow_nan=False))
