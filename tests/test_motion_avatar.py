import datetime as dt
import io
import json
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import motion
import motion_avatar as avatar
import motion_calendar as cal

from PIL import Image


def png(size=(32, 32), rgba=(34, 115, 212, 255)):
    f = io.BytesIO()
    Image.new("RGBA", size, rgba).save(f, "PNG")
    return f.getvalue()


class AvatarTests(unittest.TestCase):
    def test_sample_and_bounds(self):
        dots = avatar.sample_avatar(png())
        self.assertEqual(avatar.GRID, 48)
        self.assertEqual(len(dots), 1672)
        self.assertLessEqual(len(dots), avatar.GRID**2)
        self.assertTrue(all(p[2:] == ("#2273d4", 255) for p in dots))
        for data in (b"not an image", png((1025, 1)), png(rgba=(0,0,0,0)), b"x"*(avatar.MAX_AVATAR_BYTES+1)):
            with self.assertRaises(ValueError):
                avatar.sample_avatar(data)

    def test_fixed_hosts_and_no_token_leak(self):
        seen = []
        def read(req, limit):
            seen.append((req.full_url, req.get_header("Authorization"), limit))
            if len(seen) == 1:
                return json.dumps({"login":"axrobert","id":24195153,"avatar_url":"https://invalid.example/ignored"}).encode()
            return png()
        self.assertTrue(avatar.public_avatar("axrobert", "test-token", read))
        self.assertEqual(seen[0], ("https://api.github.com/users/axrobert", "Bearer test-token", 200_000))
        self.assertEqual(seen[1], ("https://avatars.githubusercontent.com/u/24195153?s=160&v=4", None, avatar.MAX_AVATAR_BYTES))
        with self.assertRaises(ValueError):
            avatar.public_avatar("../invalid", reader=read)
        with self.assertRaises(ValueError):
            avatar.public_avatar("axrobert", reader=lambda *_: b'{"login":"someone-else","id":1}')

    def test_static_equivalence_motion_and_size(self):
        s = {"login":"axrobert","demo":False}
        dots = avatar.fixture_pixels()
        for theme in motion.PALETTES:
            for compact in (False, True):
                static = avatar.render(s, dots, theme, False, compact)
                animated = avatar.render(s, dots, theme, True, compact)
                motion.validate(static)
                motion.validate(animated)
                self.assertLess(len(animated.encode("utf-8")), 250_000)
                self.assertNotIn("<animate", static)
                self.assertIn("<animateTransform", animated)
                self.assertLessEqual(animated.count("<animateTransform"), 36)
                root = ET.fromstring(animated)
                for track in root.iter(motion.SVG_NS + "animateTransform"):
                    values = track.attrib["values"].split(";")
                    self.assertEqual(values[0], values[-1])
                    self.assertEqual(values[2:4], ["0 0", "0 0"])
                    self.assertEqual(track.attrib["dur"], "12s")
                    self.assertEqual(track.attrib["repeatCount"], "indefinite")
                    times = list(map(float, track.attrib["keyTimes"].split(";")))
                    self.assertEqual(times, sorted(set(times)))
                    self.assertEqual(len(values), len(times))
                    self.assertEqual(len(track.attrib["keySplines"].split(";")), len(times)-1)
                self.assertEqual(animated.count("<circle "), len(dots))
                self.assertEqual(animated, avatar.render(s, dots, theme, True, compact))
                def final(svg):
                    root = ET.fromstring(svg)
                    return [n.attrib for n in root.findall(".//{http://www.w3.org/2000/svg}g[@id='portrait-final']//{http://www.w3.org/2000/svg}circle")]
                self.assertEqual(sorted(map(str, final(static))), sorted(map(str, final(animated))))
                self.assertEqual(len(final(static)), len(dots))
        with self.assertRaises(ValueError):
            avatar.render(s, [(0,0,"url(https://example.com)",255)], "dark")

    def test_dense_semitransparent_avatar_stays_under_cap(self):
        dots = tuple((x, y, f"#{(i*7919)%0x1000000:06x}", 128)
                     for i, (x, y, _, _) in enumerate(avatar.fixture_pixels()))
        self.assertEqual(len(dots), 1672)
        s = {"login": "axrobert", "demo": False}
        for theme in motion.PALETTES:
            for compact in (False, True):
                svg = avatar.render(s, dots, theme, True, compact)
                self.assertLess(len(svg.encode("utf-8")), 250_000)
                motion.validate(svg)

    def test_full_generation(self):
        now = dt.datetime(2026,12,15,12,tzinfo=dt.timezone.utc)
        s = motion.normalize("demo-user", [], [], now, demo=True)
        c = cal.parse_response("demo-user", cal.fixture("demo-user"), now, demo=True)
        out = motion.generate(s, c, True, True, avatar.fixture_pixels())
        self.assertEqual(len(out), 33)
        self.assertIn("avatar-compact-dark-static.svg", out["preview.html"])
        self.assertIn("DEMO SAMPLE", out["avatar-dark.svg"])
        self.assertIn("Illustrative fixture.", out["avatar-dark.svg"])

    def test_shapes(self):
        for shape, count in (("circle",1672),("square",2304)):
            dots = avatar.sample_avatar(png(),shape)
            self.assertEqual(len(dots),count)
        rounded = avatar.sample_avatar(png(),"rounded")
        self.assertTrue(1672 < len(rounded) < 2304)
        for shape in avatar.SHAPES:
            dots = avatar.fixture_pixels(shape)
            dots = tuple((x,y,f"#{i:06x}",128) for i,(x,y,_,_) in enumerate(dots))
            for theme in motion.PALETTES:
                for compact in (False,True):
                    for animated in (False,True):
                        svg=avatar.render({"login":"axrobert","demo":False},dots,theme,animated,compact,shape)
                        motion.validate(svg)
                        self.assertLess(len(svg.encode()),250000)
                        self.assertEqual(svg.count("<circle "),len(dots))
        with self.assertRaises(ValueError):
            avatar.sample_avatar(png(),"invalid")
