import json
import unittest
from export_looks import make_records, serialize


class Example:
    def looks(self, key, **filters):
        yield dict(outfit_id='0xFF000003', pairs='FFFFFFFFFFFFFFFE FFFFFFFFFFFFFFFE')


class ExportTest(unittest.TestCase):
    def test_precision_and_multiplicity(self):
        rows = make_records(Example(), '0xFFFFABCD00000001')
        for suffix in ('.json', '.luau'):
            text = serialize(rows, suffix)
            self.assertIn('"0xFFFFABCD00000001"', text)
            self.assertEqual(text.count('"0xFFFFFFFFFFFFFFFE"'), 2)
        self.assertEqual(json.loads(serialize(rows, '.json')), rows)

    def test_reject_invalid(self):
        with self.assertRaises(ValueError):
            make_records(Example(), 'bad key')
        with self.assertRaises(ValueError):
            make_records(Example(), '0xFFFFABCD00000001', outfit='0x00000005')
