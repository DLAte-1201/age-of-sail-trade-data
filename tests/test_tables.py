import csv
import hashlib
import json
import unittest
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

import routes
from places.check_joins import compare

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def read_json(name):
    return json.loads((ROOT / name).read_bytes())


def rows(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, strict=True))


def index(records, key="record_id"):
    return {row[key]: row for row in records}


class TableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = {path.stem: rows(path) for path in DATA.glob("*.csv")}
        cls.sources = index(cls.tables["sources"], "source_id")
        cls.ports = index(cls.tables["ports"])
        cls.preview = read_json("pacific.json")["records"]

    def test_csv_shape_identity_and_edition(self):
        counts = {"ports": 10, "goods": 12, "ships": 5, "timeline": 10, "fieldnotes": 3, "sources": 35}
        self.assertEqual({k: len(v) for k, v in self.tables.items()}, counts)
        self.assertEqual(read_json("explorer.json")["data"]["rows"], counts)
        catalog = read_json("dataset.json")
        self.assertEqual(catalog["version"], "1.2")
        hashes = {Path(d["contentUrl"]).name: d["sha256"] for d in catalog["distribution"]}
        seen = set()
        for table, records in self.tables.items():
            path = DATA / f"{table}.csv"
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), hashes[path.name], table)
            for line, row in enumerate(records, 2):
                with self.subTest(table=table, line=line):
                    self.assertNotIn(None, row)
                    self.assertTrue(all(value and value.strip() for value in row.values()))
                    key = row["source_id" if table == "sources" else "record_id"]
                    self.assertRegex(key, r"^[SPGVEF][A-F0-9]{7}$")
                    self.assertNotIn(key, seen)
                    seen.add(key)

    def test_every_date_and_citation(self):
        cited = set()
        for source in self.sources.values():
            url = urlsplit(source["source_url"])
            self.assertEqual(url.scheme, "https")
            self.assertEqual(url.hostname.removeprefix("www."), source["host"])
            self.assertNotRegex(url.geturl(), r"\s")
        for table, records in self.tables.items():
            if table == "sources":
                continue
            for row in records:
                with self.subTest(record=row["record_id"]):
                    first, last = int(row["year_from"]), int(row["year_to"])
                    self.assertTrue(1500 <= first <= last <= 1829)
                    self.assertIn(row["evidence"], {"single year", "attested", "disputed", "editorial"})
                    if row["evidence"] == "single year":
                        self.assertEqual(first, last)
                    ids = row["source_ids"].split()
                    self.assertEqual(len(ids), len(set(ids)))
                    self.assertFalse(set(ids) - self.sources.keys())
                    self.assertEqual(row["source_url"], self.sources[ids[0]]["source_url"])
                    cited.update(ids)
        self.assertEqual(cited, self.sources.keys())

    def test_ship_units_and_people_ranges(self):
        basis = {"V0C0C1E0": "reported tons", "VA3798C2": "tons burthen", "VFFE3FBA": "reported tons",
                 "V368B9A2": "reported tonnes", "V592DB13": "reported tons"}
        for row in self.tables["ships"]:
            with self.subTest(ship=row["record_id"]):
                self.assertEqual(row["tonnage_basis"], basis[row["record_id"]])
                for field in ("tons", "crew"):
                    self.assertTrue(0 < int(row[field + "_low"]) <= int(row[field + "_high"]))
        ships = index(self.tables["ships"])
        self.assertEqual(ships["VFFE3FBA"]["sample"], "People aboard")
        self.assertEqual(ships["VA3798C2"]["evidence"], "disputed")

    def test_coordinates_and_location_citations(self):
        sites = {}
        for port in self.ports.values():
            point = float(port["longitude"]), float(port["latitude"])
            self.assertTrue(-180 <= point[0] <= 180 and -90 <= point[1] <= 90)
            self.assertEqual(sites.setdefault(port["port_id"], point), point)
            location = [self.sources[k]["source_url"] for k in port["source_ids"].split()
                        if self.sources[k]["use"] == "Map location"]
            self.assertEqual(location, [port["coordinate_url"]])
        self.assertEqual(len(sites), 4)

    def test_all_links_match_the_named_port_and_period_or_a_known_gap(self):
        missing = Counter()
        for row in self.tables["goods"]:
            with self.subTest(record=row["record_id"]):
                self.assertIn(row["basis"], {"Voyage", "Order", "Trade"})
                links = list(zip(row["port_ids"].split(), row["snapshot_ids"].split(), strict=True))
                self.assertTrue(any(key in self.ports for _, key in links))
                for city, key in links:
                    if key not in self.ports:
                        missing[city, key] += 1
                        continue
                    port = self.ports[key]
                    self.assertEqual(port["port_id"], city)
                    self.assertLessEqual(int(port["year_from"]), int(row["year_from"]))
                    self.assertGreaterEqual(int(port["year_to"]), int(row["year_to"]))
        self.assertEqual(missing, {("newyork", "P21CF543"): 3, ("ambon", "PA2ECCEF"): 1,
                                   ("batavia", "P03A96A6"): 1, ("banda", "PC228E16"): 2,
                                   ("manila", "PFCD6197"): 1, ("london", "P2F90C53"): 1,
                                   ("bombay", "PEE9B787"): 1})

    def test_pacific_preview_completes_the_two_ports_and_all_their_sources(self):
        demo = routes.pacific_data()
        self.assertEqual(set(index(self.preview)), {"PFCD6197", "GB9821E5", "GBC1179D"})
        for row in self.preview:
            self.assertEqual((row["year_from"], row["year_to"]), (1571, 1815))
            self.assertFalse(set(row["source_ids"].split()) - demo["sources"].keys())
            self.assertEqual(row["source_url"], demo["sources"][row["source_ids"].split()[0]])
        self.assertEqual(demo["sources"]["S6687C32"], demo["snapshots"]["PFCD6197"]["coordinate_url"])
        for row in demo["goods"]:
            self.assertEqual([demo["snapshots"][key]["port_id"] for key in row["snapshot_ids"].split()],
                             row["port_ids"].split())

    def test_published_join_audit_matches_the_program(self):
        report = compare(DATA)
        published = rows("places/join-audit.csv")
        self.assertEqual(len(report), 22)
        for saved, computed in zip(published, report, strict=True):
            key = saved.pop("attestation_uri")
            if computed.pop("status") == "linked":
                self.assertEqual(saved.pop("sample_status"), "linked")
                self.assertTrue(key.endswith("#" + saved["snapshot_id"]))
            else:
                self.assertEqual(saved.pop("sample_status"), "outside sample")
                self.assertEqual(key, "")
            self.assertEqual(saved, computed)

    def test_lesson_and_card_directions_years_and_citations(self):
        cargo = index(routes.pacific_data()["goods"])
        cards = read_json("cards/cargo.json")["historical"]
        lesson = read_json("lesson/lesson.json")
        shipments = rows("lesson/cargoes.csv")
        self.assertEqual(Counter(r["cargo_id"] for r in shipments), Counter(cargo.keys()))
        self.assertEqual(Counter(r["record_id"] for r in cards["cargo"]), Counter(cargo.keys()))
        for row in shipments:
            original = cargo[row["cargo_id"]]
            card = index(cards["cargo"])[row["cargo_id"]]
            self.assertEqual(row["cargo"], original["good"])
            self.assertEqual(card["name"], original["good"])
            self.assertEqual(row["evidence_type"], original["basis"])
            self.assertEqual([row["from_snapshot"], row["to_snapshot"]], original["snapshot_ids"].split())
            self.assertEqual(card["port_snapshot_ids"], original["snapshot_ids"].split())
            self.assertEqual([row["from_port"], row["to_port"]], card["segment"])
            self.assertEqual([s.lower() for s in card["segment"]], original["port_ids"].split())
            self.assertEqual([row["start_year"], row["end_year"]], [original["year_from"], original["year_to"]])
            self.assertEqual([int(row["start_year"]), int(row["end_year"])], cards["years_in_records"])
            self.assertEqual(row["cargo_source"], original["source_url"])
            self.assertEqual(card["evidence"], original["source_url"])
            self.assertEqual(row["period_source"], lesson["evidence"]["period"])

    def test_passage_estimates_keep_units_and_direction(self):
        expected = {("A", "Manila", "Acapulco"): ("5", "6", "", "calendar months"),
                    ("B", "Manila", "Acapulco"): ("7", "9", "", "calendar months"),
                    ("B", "Acapulco", "Manila"): ("60", "90", "", "days"),
                    ("C", "Manila", "Acapulco"): ("5", "7", "8", "calendar months")}
        for row in rows("lesson/crossings.csv"):
            key = row["source"], row["from_port"], row["to_port"]
            self.assertEqual(tuple(row[k] for k in ("low", "high", "occasional", "unit")), expected.pop(key))
            self.assertEqual(row["url"], read_json("lesson/lesson.json")["evidence"][row["source"]])
        self.assertFalse(expected)

    def test_maps_and_place_attestations(self):
        for filename, sites in [("ports.geojson", routes.load_data(DATA)["sites"]),
                                ("pacific.geojson", routes.pacific_data()["sites"])]:
            points = read_json(filename)["features"]
            self.assertEqual(Counter(p["properties"]["Port"].lower() for p in points), Counter(sites.keys()))
            for point in points:
                port = sites[point["properties"]["Port"].lower()][0]
                self.assertEqual(point["geometry"], {"type": "Point", "coordinates":
                                 [float(port["longitude"]), float(port["latitude"])]})
                self.assertEqual(point["properties"]["Evidence"], port["source_url"])

    def test_all_place_citations_point_to_the_current_catalog(self):
        records = set()
        for city in read_json("places/ports.jsonld")["spatialEntities"]:
            for statement in city["attestations"]:
                for citation in statement["sources"]:
                    if citation["authorityType"] == "source":
                        key = citation["title"].split()[0]
                        with self.subTest(source=key):
                            self.assertEqual(citation["uri"], self.sources[key]["source_url"], key)
                if "timespans" in statement:
                    key = statement["@id"].split("#")[1]
                    self.assertNotIn(key, records)
                    records.add(key)
                    port = self.ports[key]
                    self.assertTrue(city["@id"].endswith("#" + port["port_id"]))
                    span, = statement["timespans"]
                    self.assertEqual((span["startEarliest"], span["endLatest"]), (port["year_from"], port["year_to"]))
        self.assertEqual(records, self.ports.keys())
