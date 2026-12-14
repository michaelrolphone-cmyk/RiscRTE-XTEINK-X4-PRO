"""Run from this directory with python3 test_verify_x4.py /path/to/kit."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import zipfile

from verify_x4 import FACTORY, SD, validate_feed, verify

KIT = Path(sys.argv.pop(1)) if __name__ == "__main__" and len(sys.argv) > 1 else Path(__file__).parent


@unittest.skipUnless((KIT / FACTORY).exists(), "requires the retained X4 bench kit")
class BenchTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.kit = Path(work.name) / "kit"
        shutil.copytree(KIT, self.kit)
        self.card = self.kit.parent / "card"

    def extract(self):
        verify(self.kit)
        with zipfile.ZipFile(self.kit / SD) as z:
            z.extractall(self.card)

    def test_card_round_trip_preserves_unrelated_file(self):
        self.extract()
        unrelated = self.card / "book.txt"
        unrelated.write_bytes(b"unchanged")
        inventory = verify(self.kit, self.card)
        self.assertEqual(unrelated.read_bytes(), b"unchanged")
        self.assertEqual(sum(v == "identical" for v in inventory["store"].values()), 15)

    def test_corrupt_factory(self):
        with (self.kit / FACTORY).open("r+b") as f:
            f.write(b"X")
        with self.assertRaisesRegex(ValueError, "factory"):
            verify(self.kit)

    def test_mismatched_sd(self):
        (self.kit / SD).write_bytes(b"wrong archive")
        with self.assertRaisesRegex(ValueError, "SD archive"):
            verify(self.kit)

    def test_missing_driver(self):
        self.extract()
        next((self.card / "Drivers/x4pro-gt911").glob("*.elf")).unlink()
        with self.assertRaisesRegex(ValueError, "x4pro-gt911"):
            verify(self.kit, self.card)

    def test_equal_size_corruption(self):
        self.extract()
        with (self.card / "Apps/ble_buttons/ble_buttons.elf").open("r+b") as f:
            f.write(b"X")
        with self.assertRaisesRegex(ValueError, "card content"):
            verify(self.kit, self.card)

    def test_wrong_provider(self):
        table = verify(self.kit)
        feed = json.loads((self.kit / "evidence/native-packages-v1.json").read_bytes())
        feed["apps"][0]["provider_catalog"][0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "store dependency"):
            validate_feed(feed, table["apps"], table["drivers"])

    def test_missing_app(self):
        table = verify(self.kit)
        feed = json.loads((self.kit / "evidence/native-packages-v1.json").read_bytes())
        del table["apps"]["gameboy"]
        with self.assertRaisesRegex(ValueError, "gameboy"):
            validate_feed(feed, table["apps"], table["drivers"])


if __name__ == "__main__":
    if not (KIT / FACTORY).is_file():
        sys.exit("Specify the directory containing the retained X4 bench kit")
    unittest.main(verbosity=2)
