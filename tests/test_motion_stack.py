from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import motion_stack as stack

class TestStack(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(stack.validate_catalog(),24)
        self.assertEqual(len(stack.CATALOG),5)
        self.assertEqual(stack.markdown().count("<img "),24)
        self.assertEqual(stack.webpage().count("<img "),24)
        self.assertIn("não indicam proficiência",stack.webpage())
    def test_reject_external_or_duplicate(self):
        with self.assertRaises(ValueError):
            stack.validate_catalog([{"title":"bad","items":[{"name":"X","url":"https://example.com/x.png"}]}])
        with self.assertRaises(ValueError):
            stack.validate_catalog(stack.CATALOG+stack.CATALOG)
