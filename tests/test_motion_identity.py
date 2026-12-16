import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import motion
from motion_identity import identity

class TestIdentity(unittest.TestCase):
    def test_identity(self):
        for theme in motion.PALETTES:
            animated = identity("axrobert", theme)
            static = identity("axrobert", theme, False)
            motion.validate(animated)
            motion.validate(static)
            self.assertIn("@axrobert", animated)
            self.assertIn("<animate ", animated)
            self.assertNotIn("<animate ", static)
            self.assertEqual(animated, identity("axrobert", theme))
    def test_login(self):
        with self.assertRaises(ValueError):
            identity("<script>", "dark")
