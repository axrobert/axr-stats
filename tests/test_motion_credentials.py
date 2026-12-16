from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import motion_credentials as cred

class TestCredentials(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(cred.validate_catalog(),9)
        self.assertEqual(len(cred.CATALOG),3)
        items=[i for g in cred.CATALOG for i in g["items"]]
        self.assertEqual(len({i["issuer"] for i in items}),4)
        for i in items:
            self.assertIn(i["url"],cred.markdown())
            self.assertIn(i["url"],cred.webpage())
        self.assertEqual(cred.webpage().count("<a href="),9)
    def test_reject_invalid(self):
        with self.assertRaises(ValueError):
            cred.validate_catalog(cred.CATALOG+cred.CATALOG)
        with self.assertRaises(ValueError):
            cred.validate_catalog([{"title":"test","items":[{"title":"x","issuer":"Udemy","url":"https://www.udemy.com.evil.example/certificate/UC-X/"}]}])
