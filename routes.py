#!/usr/bin/env python3
"""Join Age of Sail Trade cargo rows to their linked port snapshots.

Read the ports, goods and sources tables from this kit, the original free ZIP
or the full edition. Use one extracted folder at a time. The Pacific demo
also reads the three public preview records packaged in pacific.json.

  python3 routes.py --from "New York" --to Canton --year 1784
  python3 routes.py --pacific --from Manila --to Acapulco --year 1700
  python3 routes.py "raw cotton" --geojson > cotton.geojson
  python3 routes.py --data data porcelain

Use --from, --to and --year together to find named places in route order.
Both endpoints of the date range count. A period match need not be a voyage
in that year. The route report lists each cargo citation once. A cargo-only
search shows port details and the first citation for each row.

Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
from functools import cache
from pathlib import Path

PRODUCT_PREFIX = "age-of-sail-trade-1400-1850-"
SAMPLE_PREFIX = "age-of-sail-trade-sample-"
PREFIXES = ("", SAMPLE_PREFIX, PRODUCT_PREFIX)
TABLES = ("ports", "goods", "sources")
DEFAULT_DATA = Path(__file__).resolve().parent / "data"
PACIFIC_JSON = Path(__file__).resolve().parent / "pacific.json"
CSV_LABEL = "free CSV (data/*.csv)"
JSON_LABEL = "public-preview extract (pacific.json)"


def fail(message: str):
    raise SystemExit(f"error: {message}")


def table_paths(data_dir: Path) -> dict[str, Path]:
    """Paths of the three tables from exactly one edition layout; mixed editions are rejected."""
    found = {p: {t: data_dir / f"{p}{t}.csv" for t in TABLES if (data_dir / f"{p}{t}.csv").is_file()} for p in PREFIXES}
    used = [p for p in PREFIXES if found[p]]
    inner = data_dir / SAMPLE_PREFIX.rstrip("-")
    if not used and (inner / f"{SAMPLE_PREFIX}ports.csv").is_file():
        fail(f'the tables are one folder down. Try --data "{inner}"')
    if len(used) > 1:
        fail(f"mixed editions in {data_dir}: use one layout only ({', '.join(repr(p + 'ports.csv') for p in used)})")
    prefix = used[0] if used else ""
    for table in TABLES:
        if table not in found[prefix]:
            fail(f"missing table '{table}': expected {table}.csv, {SAMPLE_PREFIX}{table}.csv or {PRODUCT_PREFIX}{table}.csv in {data_dir}")
    return found[prefix]


def load_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def build_data(goods: list[dict[str, str]], ports: list[dict[str, str]], sources: list[dict[str, str]]) -> dict:
    sites: dict[str, list[dict[str, str]]] = {}
    snapshots: dict[str, dict[str, str]] = {}
    for row in ports:
        snapshots[row["record_id"]] = row
        sites.setdefault(row["port_id"], []).append(row)
    return {
        "goods": goods,
        "sites": sites,
        "snapshots": snapshots,
        "sources": {row["source_id"]: row["source_url"] for row in sources},
    }


def load_data(data_dir: Path) -> dict:
    paths = table_paths(data_dir)
    tables = {table: load_rows(paths[table]) for table in TABLES}
    return build_data(tables["goods"], tables["ports"], tables["sources"])


def pacific_data() -> dict:
    """Demo data: three cargo rows, two from pacific.json and one from the free CSV, plus their ports."""
    base = load_data(DEFAULT_DATA)
    if not PACIFIC_JSON.is_file():
        fail(f"missing extract: {PACIFIC_JSON}")
    preview = json.loads(PACIFIC_JSON.read_text(encoding="utf-8"))
    records = preview["records"]

    def pick(rows, record_id, label):
        for row in rows:
            if row.get("record_id") == record_id:
                return {**{k: str(v) for k, v in row.items() if k != "table"}, "data_source": label}
        fail(f"demo record {record_id} not found in {label}")

    goods_json = [r for r in records if r.get("table") == "goods"]
    ports_json = [r for r in records if r.get("table") == "ports"]
    goods = [pick(base["goods"], "G3A656BA", CSV_LABEL)] + [pick(goods_json, i, JSON_LABEL) for i in ("GB9821E5", "GBC1179D")]
    ports = [pick(base["snapshots"].values(), "PC88424C", CSV_LABEL), pick(ports_json, "PFCD6197", JSON_LABEL)]
    sources = [{"source_id": k, "source_url": v} for k, v in base["sources"].items()]
    sources.extend({"source_id": k, "source_url": v} for k, v in preview["coordinate_sources"].items())
    return build_data(goods, ports, sources)


def src(row: dict[str, str]) -> dict[str, str]:
    return {"data_source": row["data_source"]} if "data_source" in row else {}


def tag(row: dict[str, str]) -> str:
    return f" | source: {row['data_source']}" if "data_source" in row else ""


def ids(field: str) -> list[str]:
    return field.split()


def years(row: dict[str, str]) -> str:
    first, last = row.get("year_from", ""), row.get("year_to", "")
    return first if first == last else f"{first}-{last}"


def year_key(row: dict[str, str]) -> int:
    value = str(row.get("year_from", ""))
    return int(value) if value.lstrip("-").isdigit() else 0


def match_goods(goods: list[dict[str, str]], term: str) -> list[dict[str, str]]:
    """Cargo rows whose good contains term (case-insensitive), deterministically ordered."""
    needle = term.strip().lower()
    rows = [row for row in goods if needle in row.get("good", "").lower()]
    return sorted(rows, key=lambda row: (year_key(row), row.get("good", "").lower(), row.get("record_id", "")))


def place_key(name: str) -> str:
    return " ".join(name.casefold().split())


def covers(row: dict[str, str], start: str, end: str, year: int) -> bool:
    try:
        first, last = int(row["year_from"]), int(row["year_to"])
        if first > last:
            raise ValueError
    except (KeyError, ValueError, TypeError):
        fail(f"invalid years in goods record {row.get('record_id', '?')}")
    if not first <= year <= last:
        return False
    departed = False
    for stop in row["route"].split(">"):
        names = place_key(stop).split(" and ")
        if departed and end in names:
            return True
        if start in names:
            departed = True
    return False


@cache
def source_access():
    path = Path(__file__).with_name("source_access.json")
    return json.loads(path.read_bytes()) if path.is_file() else {}


def archive_url(source_id, url):
    extra = source_access().get(source_id, {})
    if extra.get("kind") == "archive" and extra["original"] == url:
        return extra["url"]
    return None


def passage_report(start: str, end: str, year: int, rows: list[dict], data: dict) -> str:
    heading = f"{start} > {end}"
    out = [f"{heading} | {year}"]
    if not rows:
        out.append("No matching cargo records. The tables cover only selected routes and years.")
        return "\n".join(out)
    sources = {}
    missing = set()
    for row in rows:
        basis = row["basis"]
        if basis == "Order":
            basis += " (planned movement only)"
        elif basis == "Trade" and row["year_from"] != row["year_to"]:
            basis += " (period evidence, no annual sailing confirmed)"
        out.append(f"{row['good']} | {basis} | {years(row)} | {row['record_id']}{tag(row)}")
        if row["route"] != heading:
            out.append(f"  {row['route']}")
        cited = ids(row.get("source_ids", ""))
        for key in cited:
            sources[key] = data["sources"].get(key)
        if not any(sources[key] for key in cited):
            cited.append(row["record_id"])
            sources[row["record_id"]] = row.get("source_url")
        out.append(f"  Sources: {' '.join(cited)}")
        missing.update(resolve_stops(row, data)[1])
    if missing:
        out.append(f"Port snapshots missing here: {' '.join(sorted(missing))}")
    for source_id, url in sources.items():
        out.append(f"[{source_id}] {url or 'unavailable'}")
        if archive := archive_url(source_id, url):
            out.append(f"  Archive: {archive}")
    return "\n".join(out)


def resolve_stops(goods_row: dict[str, str], data: dict) -> tuple[list[dict], list[str]]:
    """Link one cargo row to ports.

    Sites come from goods.port_ids plus any site a resolvable snapshot_ids
    entry points to. Each stop keeps the snapshots pinned by this row and the
    full archive for that site, so 'site known, this period snapshot missing'
    stays distinguishable from 'site id unresolved'.
    """
    pinned: dict[str, list[dict[str, str]]] = {}
    unresolved: list[str] = []
    for snapshot_id in ids(goods_row.get("snapshot_ids", "")):
        snapshot = data["snapshots"].get(snapshot_id)
        if snapshot is None:
            unresolved.append(snapshot_id)
        else:
            pinned.setdefault(snapshot["port_id"], []).append(snapshot)
    stops: list[dict] = []
    seen: set[str] = set()
    for port_id in ids(goods_row.get("port_ids", "")) + list(pinned):
        if port_id not in seen:
            seen.add(port_id)
            stops.append({
                "port_id": port_id,
                "pinned": pinned.get(port_id, []),
                "archive": data["sites"].get(port_id, []),
            })
    return stops, unresolved


def evidence(goods_row: dict[str, str], data: dict) -> tuple[str, str | None, list[str]]:
    """One evidence URL: first source_ids hit in sources.csv, else the row's own source_url."""
    unresolved: list[str] = []
    for source_id in ids(goods_row.get("source_ids", "")):
        url = data["sources"].get(source_id)
        if url:
            return url, source_id, unresolved
        unresolved.append(source_id)
    return goods_row.get("source_url", ""), None, unresolved


def text_report(term: str, rows: list[dict[str, str]], data: dict, data_dir: Path) -> str:
    title = f"cargo '{term}'" if term else "all cargoes"
    out = [f"Age of Sail Trade join | {title} | data {data_dir}"]
    if not rows:
        out.append(f"No cargo rows match '{term}'.")
        return "\n".join(out)
    out.append(f"{len(rows)} matching cargo row(s), ordered by year_from, good, record_id:")
    unresolved_all: list[str] = []
    for row in rows:
        out.append("")
        out.append(f"{row.get('good', '')} | {years(row)} | basis {row.get('basis', '')} | record {row.get('record_id', '')}{tag(row)}")
        out.append(f"  route: {row.get('route', '')}")
        stops, unresolved_snapshots = resolve_stops(row, data)
        for stop in stops:
            if not stop["archive"]:
                out.append(f"  port {stop['port_id']}: UNRESOLVED (no ports.csv row with port_id '{stop['port_id']}')")
                unresolved_all.append(stop["port_id"])
                continue
            head = stop["archive"][0]
            place = f"{head['period_name']} ({head['modern_place']}, {head['region']})"
            if stop["pinned"]:
                pins = ", ".join(f"{s['record_id']} {years(s)} '{s['era']}'" for s in stop["pinned"])
                out.append(f"  port {stop['port_id']}: {place} | pinned snapshot {pins}{tag(head)}")
            else:
                out.append(f"  port {stop['port_id']}: {place} | {len(stop['archive'])} snapshot(s) in archive, none pinned to this row{tag(head)}")
        if unresolved_snapshots:
            out.append(f"  unresolved snapshot_ids: {' '.join(unresolved_snapshots)} (no ports.csv record_id match)")
            unresolved_all.extend(unresolved_snapshots)
        url, source_id, unresolved_sources = evidence(row, data)
        if unresolved_sources:
            out.append(f"  unresolved source_ids: {' '.join(unresolved_sources)} (no sources.csv match)")
            unresolved_all.extend(unresolved_sources)
        if url:
            out.append(f"  evidence: {'[' + source_id + '] ' if source_id else ''}{url}")
            if archive := archive_url(source_id, url):
                out.append(f"  Archive: {archive}")
        else:
            out.append("  evidence: none")
    if unresolved_all:
        out.append("")
        out.append(f"unresolved ids kept visible: {', '.join(sorted(set(unresolved_all)))}")
    return "\n".join(out)


def geojson_collection(term: str, rows: list[dict[str, str]], data: dict) -> dict:
    """GeoJSON FeatureCollection of linked port points.

    One Feature per site (points use [longitude, latitude]) grouping every
    archive snapshot for that site with a label, the matched cargo rows and
    their provenance. Unresolved ids stay listed at the top level; RFC 7946
    permits such foreign members.
    """
    features: dict[str, dict] = {}
    provenance: dict[str, dict[str, str]] = {}
    unresolved: dict[tuple[str, str], dict] = {}

    def note_unresolved(kind: str, ident: str, cargo_record_id: str) -> None:
        entry = unresolved.setdefault((ident, kind), {"id": ident, "kind": kind, "cargo_record_ids": []})
        if cargo_record_id not in entry["cargo_record_ids"]:
            entry["cargo_record_ids"].append(cargo_record_id)

    for row in rows:
        cargo_record_id = row.get("record_id", "")
        stops, unresolved_snapshots = resolve_stops(row, data)
        for stop in stops:
            port_id = stop["port_id"]
            if not stop["archive"]:
                note_unresolved("port_id", port_id, cargo_record_id)
                continue
            head = stop["archive"][0]
            try:
                coordinates = [float(head["longitude"]), float(head["latitude"])]
            except (TypeError, ValueError):
                note_unresolved("port_coordinates", port_id, cargo_record_id)
                continue
            feature = features.setdefault(port_id, {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": coordinates},
                "properties": {
                    "site": port_id,
                    "label": head["period_name"],
                    "modern_place": head["modern_place"],
                    "region": head["region"],
                    "coordinate_url": head["coordinate_url"],
                    **src(head),
                    "snapshots": [],
                    "cargo": [],
                },
            })
            props = feature["properties"]
            bucket = provenance.setdefault(port_id, {})
            for snapshot in stop["archive"]:
                if snapshot["record_id"] not in {s["record_id"] for s in props["snapshots"]}:
                    props["snapshots"].append({
                        "record_id": snapshot["record_id"],
                        "label": f"{snapshot['period_name']} {years(snapshot)} ({snapshot['era']})",
                        "year_from": snapshot["year_from"],
                        "year_to": snapshot["year_to"],
                        "era": snapshot["era"],
                        "main_goods": snapshot["main_goods"],
                        "source_url": snapshot["source_url"],
                        **src(snapshot),
                    })
                for source_id in ids(snapshot.get("source_ids", "")):
                    if source_id in data["sources"]:
                        bucket[source_id] = data["sources"][source_id]
            if cargo_record_id not in {c["record_id"] for c in props["cargo"]}:
                props["cargo"].append({
                    "record_id": cargo_record_id,
                    "good": row.get("good", ""),
                    "year_from": row["year_from"],
                    "year_to": row["year_to"],
                    "years": years(row),
                    "route": row.get("route", ""),
                    "basis": row.get("basis", ""),
                    **src(row),
                })
            for source_id in ids(row.get("source_ids", "")):
                if source_id in data["sources"]:
                    bucket[source_id] = data["sources"][source_id]
        for snapshot_id in unresolved_snapshots:
            note_unresolved("snapshot_id", snapshot_id, cargo_record_id)

    ordered_features = []
    for port_id in sorted(features):
        props = features[port_id]["properties"]
        props["snapshots"].sort(key=lambda s: (year_key(s), s["record_id"]))
        props["cargo"].sort(key=lambda c: (year_key(c), c["record_id"]))
        props["provenance"] = [
            {"source_id": source_id, "url": url}
            for source_id, url in sorted(provenance.get(port_id, {}).items())
        ]
        ordered_features.append(features[port_id])

    labels = sorted({r["data_source"] for r in [*rows, *data["snapshots"].values()] if "data_source" in r})
    return {
        "type": "FeatureCollection",
        "query": term,
        **({"data_sources": labels} if labels else {}),
        "matched_rows": len(rows),
        "unresolved_ids": sorted(unresolved.values(), key=lambda entry: (entry["id"], entry["kind"])),
        "features": ordered_features,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     allow_abbrev=False)
    parser.add_argument("--from", dest="start", metavar="PLACE", help="earlier place in the written route")
    parser.add_argument("--to", dest="end", metavar="PLACE", help="later place in the written route")
    parser.add_argument("--year", type=int, help="year within the record's dates, including both endpoints")
    parser.add_argument("cargo", nargs="?", default=None, help="cargo term matched against goods.good (substring, case-insensitive; quote multi-word terms); optional with --pacific")
    parser.add_argument("--data", metavar="DIR", help=f"data directory (default: {DEFAULT_DATA}); accepts plain, {SAMPLE_PREFIX}* (free ZIP) or {PRODUCT_PREFIX}* (paid) names, one edition only")
    parser.add_argument("--geojson", action="store_true", help="print a GeoJSON FeatureCollection of linked port points instead of the text report")
    parser.add_argument("--pacific", action="store_true", help="opt-in demo: three Manila galleon cargo records (free CSV + public-preview pacific.json)")
    args = parser.parse_args(argv)
    if args.pacific and args.data:
        parser.error("--pacific cannot be combined with --data")
    passage = any(value is not None for value in (args.start, args.end, args.year))
    if passage:
        if not (args.start and args.start.strip() and args.end and args.end.strip() and args.year and args.year > 0):
            parser.error("supply --from PLACE --to PLACE --year YEAR together, with a positive year")
    elif args.cargo is None and not (args.pacific or args.geojson):
        parser.error("supply a cargo, --from/--to/--year, --pacific or --geojson")
    term = args.cargo or ""
    if args.pacific:
        data_dir, data = f"demo: {CSV_LABEL} + {JSON_LABEL}", pacific_data()
    else:
        data_dir = Path(args.data) if args.data else DEFAULT_DATA
        if not data_dir.is_dir():
            fail(f"data directory not found: {data_dir}")
        data = load_data(data_dir)
    rows = match_goods(data["goods"], term)
    if passage:
        start, end = place_key(args.start), place_key(args.end)
        rows = [row for row in rows if covers(row, start, end, args.year)]
    if args.geojson:
        collection = geojson_collection(term, rows, data)
        if passage:
            collection["passage"] = {"from": args.start, "to": args.end, "year": args.year}
        print(json.dumps(collection, indent=2, ensure_ascii=False))
    elif passage:
        print(passage_report(args.start.strip(), args.end.strip(), args.year, rows, data))
        if not (args.pacific or args.data) and {start, end} == {"manila", "acapulco"}:
            print("For the separate 1571-1815 preview on this crossing, add --pacific.")
    else:
        print(text_report(term, rows, data, data_dir))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
