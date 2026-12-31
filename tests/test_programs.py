import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from cards import recipe
from places import check_joins
from test_routes import write_fixture

ROOT = Path(__file__).resolve().parents[1]
CARDS = ROOT / "cards"
DATA = ROOT / "data"


def run(program, *args):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", ROOT / program, *args],
                          capture_output=True, encoding="utf-8", cwd=ROOT)


class RecipeTests(unittest.TestCase):
    def test_all_loads_conserve_stock_and_match_payouts(self):
        data = json.loads((CARDS / "cargo.json").read_bytes())
        plans = list(recipe.variants(data))
        self.assertEqual(len(plans), 7)
        self.assertEqual(len({tuple(loads) for _, loads, _ in plans}), 7)
        for total, loads, payouts in plans:
            self.assertEqual([len(hold) for hold in loads], [2, 2, 2])
            self.assertEqual(sorted("".join(loads)), list("PPPSSS"))
            self.assertEqual(sum(payouts), total)
        self.assertEqual(max(plans), (30, ["PP", "SS", "SP"], [12, 10, 8]))
        data["fictional"]["stock"]["Silk"] += 1
        with self.assertRaisesRegex(ValueError, "stock"):
            list(recipe.variants(data))

    def test_puzzle_and_fiction_label(self):
        result = run("cards/recipe.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("fictional", result.stdout)
        self.assertIn("Maximum 30  / Target 30", result.stdout)
        self.assertIn("SP  SP  SP    8 + 7 + 8 = 23 Silver", result.stdout)

    def test_silver_id_and_exchange_direction(self):
        notes = run("cards/recipe.py", "--notes", "--first-id", "301").stdout
        self.assertEqual(notes.count("Add 303 to hand"), 2)
        self.assertEqual(notes.count("Draw 1"), 1)
        self.assertEqual(notes.count("Remove this"), 3)
        custom = run("cards/recipe.py", "--pair", "GBC1179D", "G3A656BA", "--first-id", "47")
        self.assertEqual(custom.returncode, 0, custom.stderr)
        self.assertIn("Skill 47  Silver\n<Card Actions>\nAdd 48 to hand", custom.stdout)
        self.assertIn("Skill 48  Porcelain\n<Card Actions>\nDraw 1", custom.stdout)

    def test_extract_and_csv_have_different_pair_counts(self):
        pairs = run("cards/recipe.py", "--pairs")
        self.assertIn("2 candidate exchanges", pairs.stdout)
        self.assertIn("1571–1815   G3A656BA + GBC1179D", pairs.stdout)
        self.assertEqual(pairs.stdout.count("https://www.metmuseum.org/"), 4)
        external = run("cards/recipe.py", "--goods", DATA / "goods.csv", "--pairs")
        self.assertIn("0 candidate exchanges", external.stdout)

    def test_pair_requires_reverse_distinct_stops_goods_and_overlapping_dates(self):
        a = ("1", "Silk", ("P1", "P2"), 1600, 1700)
        b = ("2", "Silver", ("P2", "P1"), 1700, 1750)
        self.assertEqual(list(recipe.matches([a, b])), [(a, b, 1700, 1700)])
        for bad in [("2", "Silk", *b[2:]), (*b[:3], 1701, 1750), (*b[:2], *a[2:]),
                    (*b[:2], ("P2",), *b[3:])]:
            self.assertFalse(list(recipe.matches([a, bad])))
        loop = ("P1", "P1")
        self.assertFalse(list(recipe.matches([(*a[:2], loop, *a[3:]), (*b[:2], loop, *b[3:])])))

    def test_invalid_inputs_are_usage_errors(self):
        for args in [("--first-id", "0"), ("--pair", "x", "y"), ("--pairs", "--notes"),
                     ("--goods", DATA / "goods.csv"), ("--goods", DATA / "ships.csv", "--pairs")]:
            with self.subTest(args=args):
                self.assertEqual(run("cards/recipe.py", *args).returncode, 2)

    def test_missing_source_in_pair_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "goods.csv"
            path.write_text("good,record_id,snapshot_ids,year_from,year_to,route,source_url\n"
                            "Silk,G1,P1 P2,1700,1700,A > B,\n"
                            "Silver,G2,P2 P1,1700,1700,B > A,https://example.org\n")
            result = run("cards/recipe.py", "--goods", path, "--pairs")
            self.assertEqual(result.returncode, 2)
            self.assertIn("row 2", result.stderr)

    def test_downloads_contain_the_tested_recipe_and_default_notes(self):
        with zipfile.ZipFile(CARDS / "silver-run.zip") as bundle:
            for name in ("recipe.py", "cargo.json"):
                self.assertEqual(bundle.read(name), (CARDS / name).read_bytes())
            notes = bundle.read("skill-notes.txt").decode()
            self.assertIn(run("cards/recipe.py", "--notes").stdout.strip(), notes)
            self.assertIn("python3 -X utf8 recipe.py", notes)


class JoinTests(unittest.TestCase):
    @staticmethod
    def fixture(root, prefix=""):
        write_fixture(root, prefix)
        goods = root / (prefix + "goods.csv")
        goods.write_text(goods.read_text().replace("nowhere alpha", "alpha nowhere"))
        return goods

    def test_summary_and_csv_agree_with_canton_example(self):
        result = run("places/check_joins.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        for line in ["Cargo records 12", "Explicit snapshot references 22", "Resolved by ID 12",
                     "Unresolved 10", "City and date candidates 19", "Additional candidates 7",
                     "Linked IDs missed by the date rule 0"]:
            self.assertIn(line, result.stdout.splitlines())
        report = run("places/check_joins.py", "--csv")
        self.assertEqual(report.returncode, 0, report.stderr)
        rows = list(csv.DictReader(io.StringIO(report.stdout)))
        self.assertEqual(rows, check_joins.compare(DATA))
        row = next(r for r in rows if r["cargo_record"] == "GBE3577B" and r["port_id"] == "canton")
        self.assertEqual((row["snapshot_id"], row["extra_candidates"]), ("PF561461", "PDD96D37"))

    def test_bad_rows_report_input_errors_without_tracebacks(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for change in ["mismatched", "duplicate", "reversed", "unpaired", "short", "mixed"]:
                with self.subTest(change=change):
                    goods = self.fixture(root)
                    text = goods.read_text()
                    if change == "mismatched":
                        text = text.replace("PA1 PB1", "PB1 PA1")
                    elif change == "duplicate":
                        text = text.replace("GT2", "GT1")
                    elif change == "reversed":
                        text = text.replace("1571,1571", "1572,1571")
                    elif change == "unpaired":
                        text = text.replace("PA1 PB1", "PA1")
                    elif change == "short":
                        text = text.replace(",PA1 PB1", "")
                    else:
                        write_fixture(root, "age-of-sail-trade-sample-")
                    goods.write_text(text)
                    result = run("places/check_joins.py", "--data", folder)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)

    def test_archive_preserves_explicit_ids_outside_dates(self):
        with tempfile.TemporaryDirectory() as folder:
            self.fixture(Path(folder), "age-of-sail-trade-1400-1850-")
            records = check_joins.compare(Path(folder))
            record = next(r for r in records if r["cargo_record"] == "GT0")
            self.assertEqual(record["status"], "linked")
            self.assertEqual(record["candidates_by_city_and_dates"], "")
