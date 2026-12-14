"""Offline tests for routes.py: the actual sample plus synthetic fixtures.

Run from this directory:  python -B -m unittest
No network access; only local CSV files are read.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import routes

EXAMPLE_DIR = Path(__file__).resolve().parent

PORTS_HEADER = "port_id,period_name,modern_place,region,year_from,year_to,era,main_goods,latitude,longitude,coordinate_url,record_id,source_url,source_ids"
GOODS_HEADER = "good,year_from,year_to,era,origin,route,basis,context,port_ids,record_id,source_url,source_ids,snapshot_ids"
SOURCES_HEADER = "source_id,host,subject,source_url,use"

PORTS_ROWS = [
    'alpha,Alpha,Alphaville,Test Sea,1600,1650,Early test,"Tea, Gold",10.5,-20.25,https://example.com/alpha,PA1,https://example.com/pa,SA1',
    "alpha,Alpha,Alphaville,Test Sea,1800,1820,Late test,Spice,10.5,-20.25,https://example.com/alpha,PA2,https://example.com/pa2,SA2",
    "beta,Beta,Betaville,Test Sea,1700,1710,Mid test,Cotton,-30.0,150.75,https://example.com/beta,PB1,https://example.com/pb,SB1",
]
GOODS_ROWS = [
    "Tea,1828,1828,Late era,Testland,Alpha > Nowhere,Trade,ctx,nowhere alpha,GT1,https://example.com/gt1,SX99,PA1 PX99",
    "Tea,1571,1571,Old era,Testland,Alpha > Beta,Trade,ctx,alpha beta,GT2,https://example.com/gt2,SA1,PA1 PB1",
    "Tea,1784,1784,Mid era,Testland,Alpha,Trade,ctx,alpha,GT0,https://example.com/gt0,SA1,PA1",
    "Tea,1784,1784,Mid era,Testland,Beta,Trade,ctx,beta,GT3,https://example.com/gt3,SA1,PB1",
    "Gold,1784,1784,Mid era,Testland,Beta > Alpha,Trade,ctx,beta alpha,GG1,https://example.com/gg,SB1,PB1 PA1",
]
SOURCES_ROWS = [
    "SA1,example.com,Tea / Test,https://example.com/sa,Historical evidence",
    "SA2,example.com,Tea / Test,https://example.com/sa2,Historical evidence",
    "SB1,example.com,Gold / Test,https://example.com/sb,Historical evidence",
]


def write_fixture(root: Path, prefix: str = "") -> None:
    for name, header, rows in (
        ("ports.csv", PORTS_HEADER, PORTS_ROWS),
        ("goods.csv", GOODS_HEADER, GOODS_ROWS),
        ("sources.csv", SOURCES_HEADER, SOURCES_ROWS),
    ):
        (root / f"{prefix}{name}").write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")


def run_routes(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", "routes.py", *args],
        capture_output=True, text=True, cwd=EXAMPLE_DIR,
    )


def assert_valid_feature_collection(case: unittest.TestCase, collection: dict) -> None:
    case.assertEqual(collection["type"], "FeatureCollection")
    case.assertIsInstance(collection["features"], list)
    for feature in collection["features"]:
        case.assertEqual(feature["type"], "Feature")
        geometry = feature["geometry"]
        case.assertEqual(geometry["type"], "Point")
        lon, lat = geometry["coordinates"]
        case.assertIsInstance(lon, float)
        case.assertIsInstance(lat, float)
        case.assertTrue(-180.0 <= lon <= 180.0, lon)
        case.assertTrue(-90.0 <= lat <= 90.0, lat)
        props = feature["properties"]
        for key in ("site", "label", "modern_place", "region", "coordinate_url"):
            case.assertIsInstance(props[key], str)
        for snapshot in props["snapshots"]:
            case.assertIsInstance(snapshot["label"], str)
            case.assertTrue(snapshot["label"])
        for cargo in props["cargo"]:
            case.assertTrue(cargo["good"])
            case.assertTrue(cargo["route"])
        for entry in props["provenance"]:
            case.assertTrue(entry["url"].startswith("https://"))


class SampleRunTests(unittest.TestCase):
    def test_export_all_without_placeholder_query(self):
        result = run_routes("--geojson")
        self.assertEqual(result.returncode, 0, result.stderr)
        collection = json.loads(result.stdout)
        self.assertEqual(collection["matched_rows"], 12)
        self.assertEqual(len(collection["features"]), 4)
        self.assertTrue(collection["unresolved_ids"])

    """End-to-end runs against the shipped data/ sample."""

    def test_porcelain_text_report(self):
        done = run_routes("porcelain")
        self.assertEqual(done.returncode, 0, done.stderr)
        out = done.stdout
        self.assertIn("3 matching cargo row(s)", out)
        self.assertEqual(out.count("Porcelain |"), 3)
        self.assertIn("Porcelain | 1571-1815 | basis Trade | record G3A656BA", out)
        self.assertIn("route: China > Manila > Acapulco", out)
        self.assertIn("route: Canton > New York", out)
        self.assertIn("port acapulco: Acapulco (Acapulco, Pacific Mexico) | pinned snapshot PC88424C 1571-1815 'Manila galleon trade'", out)
        self.assertIn("port manila: UNRESOLVED (no ports.csv row with port_id 'manila')", out)
        self.assertIn("unresolved snapshot_ids: PFCD6197 (no ports.csv record_id match)", out)
        self.assertIn("evidence: [S4AA4C8E] https://www.metmuseum.org/essays/the-manila-galleon-trade-1565-1815", out)
        self.assertIn("unresolved ids kept visible", out)
        for missing in ("manila", "london", "newyork", "PFCD6197", "P2F90C53", "P21CF543"):
            self.assertIn(missing, out)

    def test_porcelain_geojson(self):
        done = run_routes("porcelain", "--geojson")
        self.assertEqual(done.returncode, 0, done.stderr)
        collection = json.loads(done.stdout)
        assert_valid_feature_collection(self, collection)
        self.assertEqual(collection["matched_rows"], 3)
        self.assertEqual([f["properties"]["site"] for f in collection["features"]], ["acapulco", "canton"])
        acapulco = collection["features"][0]
        self.assertEqual(acapulco["geometry"]["coordinates"], [-99.88, 16.86])  # [lon, lat]
        self.assertEqual([c["record_id"] for c in acapulco["properties"]["cargo"]], ["G3A656BA"])
        canton = collection["features"][1]
        snapshots = canton["properties"]["snapshots"]
        self.assertEqual([s["record_id"] for s in snapshots],
                         ["PDD96D37", "PF561461", "P7101FFB", "P5D32E6A", "PDF6A283"])
        self.assertEqual([int(s["year_from"]) for s in snapshots], [1750, 1784, 1786, 1800, 1828])
        self.assertTrue(all(s["label"].startswith("Canton ") for s in snapshots))
        self.assertEqual([c["record_id"] for c in canton["properties"]["cargo"]], ["G8373FAE", "GEE40045"])
        self.assertEqual({(e["id"], e["kind"]) for e in collection["unresolved_ids"]},
                         {("manila", "port_id"), ("london", "port_id"), ("newyork", "port_id"),
                          ("PFCD6197", "snapshot_id"), ("P2F90C53", "snapshot_id"), ("P21CF543", "snapshot_id")})

    def test_explicit_data_dir_with_sample(self):
        done = run_routes("--data", str(EXAMPLE_DIR / "data"), "coffee")
        self.assertEqual(done.returncode, 0, done.stderr)
        out = done.stdout
        self.assertIn("1 matching cargo row(s)", out)
        self.assertIn("Coffee | 1711-1749", out)
        self.assertIn("port amsterdam: Amsterdam (Amsterdam, North Sea) | pinned snapshot P3A08EDB 1711-1749 'Early 18th century'", out)
        self.assertIn("port batavia: Batavia (Jakarta, Java Sea) | 2 snapshot(s) in archive, none pinned to this row", out)
        self.assertIn("unresolved snapshot_ids: P03A96A6", out)

    def test_pacific_demo_text(self):
        done = run_routes("--pacific")
        self.assertEqual(done.returncode, 0, done.stderr)
        out = done.stdout
        self.assertIn("3 matching cargo row(s)", out)
        for record in ("G3A656BA", "GB9821E5", "GBC1179D"):
            self.assertIn(f"record {record}", out)
        self.assertIn("route: China > Manila > Acapulco", out)
        self.assertIn("route: Acapulco > Manila > Asian markets", out)
        self.assertIn("record G3A656BA | source: free CSV", out)
        self.assertIn("record GB9821E5 | source: public-preview extract (pacific.json)", out)
        self.assertIn("port manila: Manila (Manila, Philippines) | pinned snapshot PFCD6197", out)
        self.assertIn("port acapulco: Acapulco (Acapulco, Pacific Mexico) | pinned snapshot PC88424C", out)
        self.assertNotIn("UNRESOLVED", out)

    def test_pacific_demo_geojson_and_search_term(self):
        done = run_routes("--pacific", "--geojson")
        self.assertEqual(done.returncode, 0, done.stderr)
        collection = json.loads(done.stdout)
        assert_valid_feature_collection(self, collection)
        self.assertEqual(collection["matched_rows"], 3)
        self.assertEqual(len(collection["data_sources"]), 2)
        self.assertEqual(collection["unresolved_ids"], [])
        points = {f["properties"]["site"]: f for f in collection["features"]}
        self.assertEqual(points["acapulco"]["geometry"]["coordinates"], [-99.88, 16.86])
        self.assertEqual(points["manila"]["geometry"]["coordinates"], [120.98, 14.6])
        for feature in points.values():
            self.assertEqual([c["record_id"] for c in feature["properties"]["cargo"]], ["G3A656BA", "GB9821E5", "GBC1179D"])
            self.assertIn("data_source", feature["properties"])
        self.assertEqual(points["manila"]["properties"]["cargo"][1]["data_source"], routes.JSON_LABEL)
        one = json.loads(run_routes("--pacific", "silk", "--geojson").stdout)
        self.assertEqual(one["matched_rows"], 1)

    def test_pacific_rejects_data_and_default_stays_csv_only(self):
        done = run_routes("--pacific", "--data", str(EXAMPLE_DIR / "data"))
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("--pacific cannot be combined with --data", done.stderr)
        self.assertNotIn("GB9821E5", run_routes("silk").stdout)
        self.assertNotIn("data_source", run_routes("porcelain", "--geojson").stdout)

    def test_no_matches_text(self):
        done = run_routes("unobtainium")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("No cargo rows match 'unobtainium'.", done.stdout)

    def test_no_matches_geojson(self):
        done = run_routes("unobtainium", "--geojson")
        self.assertEqual(done.returncode, 0, done.stderr)
        collection = json.loads(done.stdout)
        self.assertEqual(collection["type"], "FeatureCollection")
        self.assertEqual(collection["features"], [])
        self.assertEqual(collection["matched_rows"], 0)
        self.assertEqual(collection["unresolved_ids"], [])


class FixtureTests(unittest.TestCase):
    """Synthetic tables exercising missing ids, ordering and coordinates."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self._tmp.name)
        write_fixture(self.data_dir)

    def tearDown(self):
        self._tmp.cleanup()

    def load(self) -> dict:
        return routes.load_data(self.data_dir)

    def test_missing_ids_stay_visible(self):
        data = self.load()
        rows = routes.match_goods(data["goods"], "tea")
        report = routes.text_report("tea", rows, data, self.data_dir)
        self.assertIn("port nowhere: UNRESOLVED (no ports.csv row with port_id 'nowhere')", report)
        self.assertIn("unresolved snapshot_ids: PX99 (no ports.csv record_id match)", report)
        self.assertIn("unresolved source_ids: SX99 (no sources.csv match)", report)
        self.assertIn("evidence: https://example.com/gt1", report)  # fell back to the cargo row URL
        self.assertIn("unresolved ids kept visible: PX99, SX99, nowhere", report)

    def test_cargo_row_ordering(self):
        data = self.load()
        self.assertEqual([row["record_id"] for row in routes.match_goods(data["goods"], "tea")],
                         ["GT2", "GT0", "GT3", "GT1"])

    def test_geojson_grouping_order_and_provenance(self):
        data = self.load()
        rows = routes.match_goods(data["goods"], "tea")
        collection = routes.geojson_collection("tea", rows, data)
        assert_valid_feature_collection(self, collection)
        self.assertEqual([f["properties"]["site"] for f in collection["features"]], ["alpha", "beta"])
        alpha = collection["features"][0]
        self.assertEqual([s["record_id"] for s in alpha["properties"]["snapshots"]], ["PA1", "PA2"])
        self.assertEqual([c["record_id"] for c in alpha["properties"]["cargo"]], ["GT2", "GT0", "GT1"])
        self.assertEqual([p["source_id"] for p in alpha["properties"]["provenance"]], ["SA1", "SA2"])
        beta = collection["features"][1]
        self.assertEqual([c["record_id"] for c in beta["properties"]["cargo"]], ["GT2", "GT3"])
        self.assertEqual([p["source_id"] for p in beta["properties"]["provenance"]], ["SA1", "SB1"])
        self.assertEqual(collection["unresolved_ids"],
                         [{"id": "PX99", "kind": "snapshot_id", "cargo_record_ids": ["GT1"]},
                          {"id": "nowhere", "kind": "port_id", "cargo_record_ids": ["GT1"]}])

    def test_coordinates_are_longitude_latitude(self):
        data = self.load()
        rows = routes.match_goods(data["goods"], "tea")
        collection = routes.geojson_collection("tea", rows, data)
        alpha, beta = collection["features"]
        self.assertEqual(alpha["geometry"]["coordinates"], [-20.25, 10.5])
        self.assertEqual(beta["geometry"]["coordinates"], [150.75, -30.0])

    def test_full_product_prefix_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            prefixed = Path(tmp)
            write_fixture(prefixed, prefix=routes.PRODUCT_PREFIX)
            data = routes.load_data(prefixed)
            self.assertEqual(len(data["goods"]), 5)
            done = run_routes("--data", tmp, "tea")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("4 matching cargo row(s)", done.stdout)

    def test_free_zip_prefix_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_fixture(Path(tmp), prefix=routes.SAMPLE_PREFIX)
            self.assertEqual(routes.SAMPLE_PREFIX, "age-of-sail-trade-sample-")
            done = run_routes("--data", tmp, "tea")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("4 matching cargo row(s)", done.stdout)

    def test_mixed_editions_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_fixture(Path(tmp), prefix=routes.SAMPLE_PREFIX)
            write_fixture(Path(tmp), prefix=routes.PRODUCT_PREFIX)
            done = run_routes("--data", tmp, "tea")
            self.assertNotEqual(done.returncode, 0)
            self.assertIn("mixed editions", done.stderr)
        write_fixture(self.data_dir, prefix=routes.SAMPLE_PREFIX)  # plain + free ZIP
        self.assertIn("mixed editions", run_routes("--data", str(self.data_dir), "tea").stderr)

    def test_missing_data_dir_is_reported(self):
        done = run_routes("--data", str(self.data_dir / "nope"), "tea")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("data directory not found", done.stderr)

    def test_missing_table_is_reported(self):
        (self.data_dir / "ports.csv").unlink()
        with self.assertRaises(SystemExit) as raised:
            routes.load_data(self.data_dir)
        self.assertIn("missing table 'ports'", str(raised.exception))
        done = run_routes("--data", str(self.data_dir), "tea")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("missing table 'ports'", done.stderr)


if __name__ == "__main__":
    unittest.main()
