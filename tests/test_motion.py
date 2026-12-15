import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import motion

NOW = dt.datetime(2026, 12, 15, 12, tzinfo=dt.timezone.utc)
LOGIN = "demo-user"


def repo(name, **kw):
    return dict(name=name, owner={"login": LOGIN}, private=False, visibility="public",
                fork=False, archived=False, pushed_at="2026-12-14T12:00:00Z",
                stargazers_count=0, **{}) | kw


def event(identifier="1", **kw):
    return dict(id=identifier, public=True, actor={"login": LOGIN},
                repo={"name": LOGIN + "/alpha"}, type="PushEvent",
                created_at="2026-12-14T12:00:00Z") | kw


class TestMotion(unittest.TestCase):
    def test_public_only_dedup_and_forks(self):
        repos = [repo("alpha"), repo("alpha"), repo("forked", fork=True),
                 repo("hidden", private=True), repo("internal", visibility="internal"),
                 repo("foreign", owner={"login": "other"}), repo("old", archived=True),
                 repo(LOGIN)]
        events = [event(), event(), event("2", public=False),
                  event("3", repo={"name": LOGIN + "/hidden"}),
                  event("4", actor={"login": "other"}), event("5", created_at="2026-10-01T00:00:00Z"),
                  event("6", created_at="2026-12-15T13:00:00Z"),
                  event("7", type="IssuesEvent"), event("8", type="WatchEvent")]
        s = motion.normalize(LOGIN, repos, events, NOW)
        self.assertEqual((s["public"], s["originals"], s["forks"]), (4, 3, 1))
        self.assertEqual([p["name"] for p in s["projects"]], ["alpha"])
        self.assertEqual(s["event_count"], 2)
        self.assertEqual(s["push_count"], 1)
        self.assertEqual(len(s["days"]), 30)
        self.assertEqual(s["days"][-2][1], 2)

    def test_malformed_rows_and_zero(self):
        s = motion.normalize(LOGIN, [None, {}, repo("alpha", fork="false"), repo("<script>")],
                             [None, {}, event("x", type=[]), event("y", repo=None)], NOW)
        self.assertEqual(s["public"], 0)
        self.assertEqual(s["event_count"], 0)
        self.assertIn("No eligible public projects", motion.atlas(s, "dark"))
        self.assertNotIn("<animate ", motion.activity(s, "light"))

    def test_real_motion_static_and_xml(self):
        s = motion.normalize(LOGIN, [repo("alpha")], [event()], NOW)
        files = motion.generate(s)
        self.assertEqual(len(files), 9)
        for name, content in files.items():
            if name.endswith(".svg"):
                root = ET.fromstring(content)
                self.assertEqual(root.tag, motion.SVG_NS + "svg")
                motion.validate(content)
                self.assertNotIn("<script", content)
                self.assertIn("@" + LOGIN, content)
                self.assertEqual("<animate " in content, not name.endswith("-static.svg"))
        self.assertIn("prefers-reduced-motion", files["preview.html"])
        self.assertEqual(files, motion.generate(s))
        self.assertIn("DEMO", motion.atlas(dict(s, demo=True), "dark"))

    def test_only_public_endpoints_and_pagination(self):
        seen = []
        def reader(path, page, token):
            seen.append((path, page))
            return [repo(str(i)) for i in range(100)] if path.endswith("/repos") and page == 1 else []
        motion.collect(LOGIN, reader=reader)
        self.assertEqual(seen, [("/users/demo-user/repos", 1), ("/users/demo-user/repos", 2),
                                ("/users/demo-user/events/public", 1)])
        with self.assertRaises(ValueError):
            motion.collect("../evil", reader=reader)
        with self.assertRaises(ValueError):
            motion.request_page("/user/repos", 1)
        with self.assertRaises(RuntimeError):
            motion.collect(LOGIN, reader=lambda *args: [{}] * 100)

    def test_feed_cap_and_safe_publish(self):
        s = motion.normalize(LOGIN, [], [{}] * 300, NOW)
        self.assertTrue(s["limited"])
        self.assertIn("300-event API cap", motion.activity(s, "dark"))
        files = motion.generate(s)
        with tempfile.TemporaryDirectory() as tmp:
            motion.publish(files, tmp)
            self.assertEqual(set(p.name for p in Path(tmp).iterdir()), set(files))
        with self.assertRaises(ValueError):
            motion.validate('<svg xmlns="http://www.w3.org/2000/svg"><script/></svg>')


if __name__ == "__main__":
    unittest.main()
