import hashlib
import re
import shlex
import subprocess
import sys
import unittest

from tests.test_tables import ROOT, read_json


class PublicationTests(unittest.TestCase):
    def test_readme_starts_from_the_source_tree(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Download ZIP", readme)
        self.assertNotIn("/releases/download/v1.0.0/", readme)
        self.assertIn("age-of-sail-trade-sample/", readme)
        for folder in ("cards", "places", "lesson"):
            self.assertTrue((ROOT / folder / "README.md").is_file())
        for path in ROOT.rglob("README.md"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("age-of-sail-trade-data/main/cards/silver-run.zip", text)
            self.assertNotRegex(text, r"(?m)^python ")
            self.assertIn("AI", text)
            for link in re.findall(r"\]\(([^)]+)\)", text):
                target = link.split("#")[0]
                if target and "://" not in target:
                    self.assertTrue((path.parent / target).exists(), (path, target))

    def test_root_commands_deliver_the_examples_in_order(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        commands = [line for block in re.findall(r"^\x60{3}sh\n(.*?)^\x60{3}", readme, re.M | re.S)
                    for line in block.splitlines() if line.strip()]
        expected = [
            ("Ginseng", "Animal skins", "S11560D8", "https://afe.easia.columbia.edu/"),
            ("Porcelain", "GEE40045", "SEE151A1"),
            ("PP  SS  SP", "12 + 10 + 8 = 30 Silver", "fictional"),
            ("Skill 47  Porcelain", "Add 48 to hand", "Skill 48  Silver", "Draw 1"),
        ]
        self.assertEqual(len(commands), len(expected))
        for command, fragments in zip(commands, expected, strict=True):
            with self.subTest(command=command):
                launcher, *args = shlex.split(command)
                self.assertEqual(launcher, "python3")
                self.assertEqual(args[:2], ["-X", "utf8"])
                self.assertIn(args[2], ("routes.py", "cards/recipe.py"))
                result = subprocess.run([sys.executable, "-B", *args], cwd=ROOT,
                                        capture_output=True, encoding="utf-8", timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
                for fragment in fragments:
                    self.assertIn(fragment, result.stdout)

    def test_catalog_and_example_hashes(self):
        for name, expected in read_json("explorer.json")["sha256"].items():
            with self.subTest(file=name):
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected)
        for manifest in ("lesson/lesson.json", "places/manifest.json"):
            path = ROOT / manifest
            for entry in read_json(manifest)["files"]:
                with self.subTest(file=entry["name"]):
                    payload = (path.parent / entry["name"]).read_bytes()
                    self.assertEqual(len(payload), entry["bytes"])
                    self.assertEqual(hashlib.sha256(payload).hexdigest(), entry["sha256"])

    def test_ten_starting_points_lead_to_existing_files(self):
        issues = (ROOT / "ISSUES.md").read_text(encoding="utf-8")
        entries = re.findall(r"(?m)^(\d+)\. (.+)$", issues)
        self.assertEqual([int(n) for n, _ in entries], list(range(1, 11)))
        for number, entry in entries:
            paths = re.findall(r"\]\(([^)]+)\)", entry)
            self.assertTrue(paths, number)
            for path in paths:
                self.assertTrue((ROOT / path).is_file(), path)
