import datetime as dt
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import motion
import motion_topology as top

def repo(name,**kw):
    return dict(name=name,owner={"login":"demo-user"},private=False,visibility="public",fork=False,archived=False,language="Python")|kw

class TestTopology(unittest.TestCase):
    def test_public_only_and_limits(self):
        now=dt.datetime(2026,12,15,12,tzinfo=dt.timezone.utc)
        rows=[repo("repo-"+str(i),fork=i%3==0,language="Rust" if i%2 else "Python") for i in range(90)]
        rows.append(repo("secret",private=True))
        s=motion.normalize("demo-user",rows,[],now,demo=True)
        self.assertEqual(s["public"],90)
        self.assertEqual(sum(len(rs) for _,rs in top.groups(s)),90)
        for theme in motion.PALETTES:
            for compact in (False,True):
                svg=top.render(s,theme,False,compact)
                motion.validate(svg)
                self.assertEqual(svg.count("<title>repo-"),72)
                self.assertIn("18 additional repos",svg)
                self.assertNotIn("secret",svg)
                self.assertNotIn("<animate",svg)
        self.assertEqual(len(motion.generate(s,topology_enabled=True)),17)
    def test_language(self):
        self.assertEqual(top.language(None),"Not classified")
        self.assertEqual(top.language("<script>"),"Not classified")
        self.assertEqual(top.language("C++"),"C++")
