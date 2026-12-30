"""Validate the published demo even when no training data has been downloaded."""
from pathlib import Path
import tempfile
import unittest

from verify_public import verify


class PublicEdition(unittest.TestCase):
    def test_portfolio_page(self):
        path = Path(__file__).resolve().parents[2] / "web" / "studio.html"
        self.assertTrue(verify(path))
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "invalid.html"
            bad.write_text(path.read_text(encoding="utf-8").replace(
                'const DB={', 'const DB={"hold":"unexpected",', 1
            ), encoding="utf-8")
            with self.assertRaises(ValueError):
                verify(bad)
