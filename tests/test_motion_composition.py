import datetime as dt
import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import motion
import motion_calendar as cal

class TestComposition(unittest.TestCase):
    def test_combined(self):
        now = dt.datetime(2026, 12, 15, 12, tzinfo=dt.timezone.utc)
        s = motion.normalize("demo-user", [], [], now, demo=True)
        c = cal.parse_response("demo-user", cal.fixture("demo-user"), now, demo=True)
        files = motion.generate(s, c, True, True)
        self.assertEqual(len(files), 25)
        self.assertIn('width="100%"', files["preview.html"])
        self.assertIn("composition-dark-static.svg", files["preview.html"])
        self.assertIn("composition-compact-dark-static.svg", files["preview.html"])
        for theme in motion.PALETTES:
            for suffix in ("", "-static"):
                svg = files[f"composition-{theme}{suffix}.svg"]
                motion.validate(svg)
                self.assertIn("PUBLIC DEVELOPMENT", svg)
                self.assertIn("DEMO", svg)
                self.assertEqual("<animate " in svg, suffix == "")
                compact = files[f"composition-compact-{theme}{suffix}.svg"]
                motion.validate(compact)
                self.assertIn('viewBox="0 0 360 454"', compact)
                self.assertEqual("<animate " in compact, suffix == "")
        with self.assertRaises(ValueError):
            motion.generate(s, composition_enabled=True)
