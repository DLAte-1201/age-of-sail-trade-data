"""Compare explicit cargo/port links with a city-and-dates guess, offline.

Use Python 3.10+. Run from any folder. Defaults to this repository's data/.
Pass --data DIR for either unpacked CSV edition. Pass --csv for a table on stdout.
"""
import argparse
import csv
from pathlib import Path
import sys


def table(folder, name, prefix):
    with (folder / (prefix + name + ".csv")).open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for line, row in enumerate(rows, start=2):
        if None in row or None in row.values():
            raise ValueError(f"Wrong number of columns in {name} row {line}")
    ids = {r["record_id"] for r in rows}
    if not ids or "" in ids or len(ids) != len(rows):
        raise ValueError(f"Missing or duplicate {name} record IDs")
    for r in rows:
        if int(r["year_from"]) > int(r["year_to"]):
            raise ValueError(f"Reversed dates in {r['record_id']}")
    return rows


def compare(folder):
    prefixes = ("", "age-of-sail-trade-sample-", "age-of-sail-trade-1400-1850-")
    editions = [p for p in prefixes if any((folder / (p + k + ".csv")).is_file() for k in ("goods", "ports"))]
    if len(editions) != 1:
        raise ValueError("Choose one folder containing just one edition of goods and ports.")
    ports = table(folder, "ports", editions[0])
    cargoes = table(folder, "goods", editions[0])
    by_id = {s["record_id"]: s for s in ports}
    result = []
    for row in cargoes:
        cities = row["port_ids"].split()
        ids = row["snapshot_ids"].split()
        if not ids or len(ids) != len(cities):
            raise ValueError(f"Unpaired identifiers in {row['record_id']}")
        for city, key in zip(cities, ids, strict=True):
            linked = by_id.get(key)
            if linked and linked["port_id"] != city:
                raise ValueError(f"The city disagrees with snapshot {key} in {row['record_id']}")
            matches = [s["record_id"] for s in ports if s["port_id"] == city
                       and int(s["year_from"]) <= int(row["year_from"])
                       and int(row["year_to"]) <= int(s["year_to"])]
            result.append(dict(cargo_record=row["record_id"], good=row["good"],
                               from_year=row["year_from"], to_year=row["year_to"], port_id=city,
                               snapshot_id=key, status="linked" if linked else "unresolved",
                               candidates_by_city_and_dates=" ".join(matches),
                               extra_candidates=" ".join(k for k in matches if k != key)))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    p.add_argument("--csv", action="store_true", help="write CSV instead of the summary")
    args = p.parse_args()
    try:
        rows = compare(args.data)
    except (ValueError, OSError, KeyError, csv.Error) as error:
        p.error(str(error))
    if args.csv:
        sys.stdout.reconfigure(encoding="utf-8", newline="")
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        return
    print("Cargo records", len({r["cargo_record"] for r in rows}))
    print("Explicit snapshot references", len(rows))
    print("Resolved by ID", sum(r["status"] == "linked" for r in rows))
    print("Unresolved", sum(r["status"] == "unresolved" for r in rows))
    print("City and date candidates", sum(len(r["candidates_by_city_and_dates"].split()) for r in rows))
    print("Additional candidates", sum(len(r["extra_candidates"].split()) for r in rows))
    print("Linked IDs missed by the date rule", sum(
        r["status"] == "linked" and r["snapshot_id"] not in r["candidates_by_city_and_dates"].split()
        for r in rows))


if __name__ == "__main__":
    main()
