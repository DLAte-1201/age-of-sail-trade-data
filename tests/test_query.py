import json
import tempfile
import unittest
from pathlib import Path

import routes
from test_routes import run_routes, write_fixture


def query(start, end, year, *args):
    return run_routes("--from", start, "--to", end, "--year", str(year), *args)


class PassageTests(unittest.TestCase):
    def answer(self, *args):
        result = query(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_voyage_uses_direction_and_cites_both_cargoes(self):
        out = self.answer(" New   York ", "CANTON", 1784)
        for name in ("Animal skins", "Ginseng", "GF47118C", "GBE3577B", "Voyage", "1784",
                     "S11560D8", "https://afe.easia.columbia.edu/special/china_1750_us.htm",
                     "P21CF543", "New York > Canton"):
            self.assertIn(name, out)
        cargo = [line.split(" | ")[0] for line in out.splitlines() if " | Voyage | " in line]
        self.assertEqual(cargo, ["Animal skins", "Ginseng"])
        self.assertNotIn("Porcelain |", out)
        self.assertNotIn("GEE40045", out)
        self.assertEqual(out.count("https://afe.easia.columbia.edu/"), 1)
        self.assertEqual(out.count("P21CF543"), 1)
        back = self.answer("Canton", "New York", 1785)
        self.assertIn("GEE40045", back)
        self.assertIn("S6742370", back)
        self.assertIn("https://s-media.nyc.gov/agencies/lpc/arch_reports/123.pdf#page=35", back)
        self.assertNotIn("Ginseng", back)
        self.assertIn("No matching", self.answer("Canton", "New York", 1784))

    def test_period_endpoints_and_no_annual_claim(self):
        for year in (1571, 1700, 1815):
            with self.subTest(year=year):
                out = self.answer("Manila", "Acapulco", year, "--pacific")
                for term in ("Porcelain", "Silk", "1571-1815", "S4AA4C8E", "period",
                             "pacific.json", "data/*.csv"):
                    self.assertIn(term, out)
                self.assertNotIn("Silver", out)
        for year in (1570, 1816):
            self.assertIn("No matching", self.answer("Manila", "Acapulco", year, "--pacific"))
        self.assertIn("Silver", self.answer("Acapulco", "Manila", 1700, "--pacific"))
        self.assertNotIn("Silk", self.answer("Manila", "Acapulco", 1700))

    def test_pacific_return_in_the_separate_extract_is_discoverable(self):
        out = self.answer("Acapulco", "Manila", 1700)
        self.assertIn("No matching", out)
        self.assertIn("--pacific", out)
        self.assertNotIn("GBC1179D", out)
        self.assertNotIn("--pacific", self.answer("Acapulco", "Manila", 1700, "--data", "data"))

    def test_orders_are_plans(self):
        out = self.answer("Bombay", "Canton", 1786)
        self.assertIn("Raw cotton", out)
        self.assertIn("Order", out)
        self.assertIn("planned", out)
        self.assertIn("SD42C671", out)

    def test_whole_stops_in_route_order_and_alternative_destinations(self):
        self.assertIn("Coffee", self.answer("Java", "Amsterdam", 1720))
        self.assertIn("Coffee", self.answer("Batavia", "Middelburg", 1720))
        self.assertIn("No matching", self.answer("Bat", "Amsterdam", 1720))
        self.assertIn("No matching", self.answer("Amsterdam", "Middelburg", 1720))
        self.assertIn("No matching", self.answer("Canton", "York", 1785))
        self.assertIn("No matching", self.answer("Acapulco", "China", 1700))

    def test_search_and_geojson_compose(self):
        result = json.loads(self.answer("New York", "Canton", 1784, "gins", "--geojson"))
        self.assertEqual(result["matched_rows"], 1)
        self.assertEqual(result["features"][0]["properties"]["cargo"][0]["record_id"], "GBE3577B")
        self.assertEqual({r["id"] for r in result["unresolved_ids"]}, {"newyork", "P21CF543"})

    def test_query_accepts_external_tables(self):
        with tempfile.TemporaryDirectory() as folder:
            write_fixture(Path(folder), routes.SAMPLE_PREFIX)
            out = self.answer("Beta", "Alpha", 1784, "--data", folder)
            self.assertIn("Gold", out)
            self.assertIn("https://example.com/sb", out)
            self.assertNotIn("Tea", out)

    def test_incomplete_route_and_bad_values_give_usage(self):
        for args in [("--from", "Manila"), ("--to", "Canton", "--year", "1700"),
                     ("--year", "1784"), ("--from", "", "--to", "London", "--year", "1750"),
                     ("--from", "A", "--to", "B", "--year", "winter"),
                     ("--from", "A", "--to", "B", "--year", "-1")]:
            with self.subTest(args=args):
                result = run_routes(*args)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)
                self.assertIn("usage:", result.stderr)

    def test_data_directory_points_to_inner_sample_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            inner = Path(folder) / "age-of-sail-trade-sample"
            inner.mkdir()
            write_fixture(inner, routes.SAMPLE_PREFIX)
            result = run_routes("--data", folder, "tea")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(str(inner), result.stderr)
            self.assertEqual(run_routes("--data", str(inner), "tea").returncode, 0)

    def test_unfiltered_demo_has_a_real_title(self):
        self.assertNotIn("cargo ''", run_routes("--pacific").stdout)

    def test_malformed_year_is_actionable(self):
        with tempfile.TemporaryDirectory() as folder:
            write_fixture(Path(folder))
            goods = Path(folder) / "goods.csv"
            goods.write_text(goods.read_text().replace("1571,1571", "1571,15XX"))
            result = query("Alpha", "Beta", 1571, "--data", folder)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("GT2", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
