import datetime as dt
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import motion
import motion_calendar as cal

NOW = dt.datetime(2026, 12, 15, 12, tzinfo=dt.timezone.utc)


def node(date="2026-12-14", count=3, restricted=False):
    return {"occurredAt": date + "T10:00:00Z", "commitCount": count, "isRestricted": restricted}


def group(identity="public", visibility="PUBLIC", private=False, nodes=None, more=False):
    return {"repository": {"id": identity, "visibility": visibility, "isPrivate": private},
            "contributions": {"pageInfo": {"hasNextPage": more}, "nodes": nodes if nodes is not None else [node()]}}


def payload(groups, **extra):
    return {"data": {"user": {"login": "demo-user", "contributionsCollection": {
        "commitContributionsByRepository": groups}}}, **extra}


class TestCommitTerrain(unittest.TestCase):
    def test_public_only(self):
        result = cal.parse_response("demo-user", payload([
            group(nodes=[node(count=3), node("2026-12-13", 99, True)]),
            group("other-public", nodes=[node(count=2)]),
            group("secret", "PRIVATE", True, [node(count=12345)]),
            group("internal", "INTERNAL", False, [node(count=99999)]),
            group("inconsistent", "PUBLIC", True, [node(count=88888)]),
        ]), NOW)
        self.assertEqual(result["total"], 5)
        self.assertEqual(result["active_days"], 1)
        self.assertEqual(result["peak"], 5)
        self.assertEqual(result["days"][-2], ("2026-12-14", 5))
        self.assertEqual(len(result["days"]), 84)
        self.assertEqual(result["days"][0][0], "2026-09-23")
        self.assertNotIn("secret", repr(result))

    def test_fail_closed(self):
        for response in (
            payload([group(more=True)]), payload([group(), group()]),
            payload([group(nodes=[node(), node()])]), payload([group(nodes=[node(count=-1)])]),
            payload([group(nodes=[node("2020-01-01")])]),
            payload([group(str(i)) for i in range(100)]),
            payload([], errors=[{"message": "partial"}]),
            {"data": {"user": None}},
        ):
            with self.subTest(response=str(response)[:100]), self.assertRaises(ValueError):
                cal.parse_response("demo-user", response, NOW)
        with self.assertRaises(RuntimeError):
            cal.query_public_commits("demo-user", NOW, None)

    def test_render_modes_and_combined_preview(self):
        s = cal.parse_response("demo-user", cal.fixture("demo-user"), NOW, demo=True)
        base = motion.normalize("demo-user", [], [], NOW, demo=True)
        files = motion.generate(base, s)
        self.assertEqual(len(files), 13)
        self.assertIn("terrain-dark-static.svg", files["preview.html"])
        for theme in motion.PALETTES:
            animated = files["terrain-" + theme + ".svg"]
            static = files["terrain-" + theme + "-static.svg"]
            motion.validate(animated)
            motion.validate(static)
            self.assertEqual(ET.fromstring(animated).tag, motion.SVG_NS + "svg")
            self.assertIn("DEMO", animated)
            self.assertIn("<animate ", animated)
            self.assertNotIn("<animate ", static)
        self.assertEqual(files, motion.generate(base, s))

    def test_zero_is_valid_only_after_success(self):
        s = cal.parse_response("demo-user", payload([]), NOW)
        self.assertEqual(s["total"], 0)
        self.assertNotIn("<animate ", cal.terrain(s, "dark"))


if __name__ == "__main__":
    unittest.main()
