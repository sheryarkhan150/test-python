import csv
import json
from pathlib import Path
import tempfile
import unittest
from clean_csv import clean


class CleanupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'input.csv'
        self.output = self.root / 'result'

    def run_csv(self, text, **kwargs):
        self.source.write_text(text, encoding='utf-8')
        return clean(self.source, self.output, **kwargs)

    def test_reconcile_bad_rows_and_duplicates(self):
        r = self.run_csv('id,name\n001, Ada \n001,Ada\n\n002\n003,Lin\n',
                         trim=True, deduplicate=True)
        self.assertEqual(r['counts']['input_records'], 5)
        self.assertEqual(r['counts']['kept'], 2)
        self.assertEqual(r['counts']['quarantined'], 1)
        self.assertEqual(r['counts']['duplicates'], 1)
        self.assertEqual(r['counts']['blank'], 1)
        self.assertTrue(r['records_reconciled'])

    def test_default_preserves_significant_values_and_duplicates(self):
        self.run_csv('id,amount,date\n001,-12.50,01/02/03\n001,-12.50,01/02/03\n')
        with (self.output/'cleaned.csv').open(newline='') as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[1], ['001', '-12.50', '01/02/03'])
        self.assertEqual(rows[1], rows[2])

    def test_formula_escaping_is_explicit_and_audited(self):
        r = self.run_csv('id,value\n1, =SUM(A1:A2)\n2,@bad\n3,plain\n', spreadsheet_safe=True)
        self.assertEqual(r['counts']['escaped_cells'], 2)
        with (self.output/'cleaned.csv').open(newline='') as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[1][1], "' =SUM(A1:A2)")
        self.assertEqual(rows[2][1], "'@bad")

    def test_multiline_unicode_and_bom(self):
        self.run_csv('\ufeffid,note\n01,"é\nsecond line"\n')
        with (self.output/'cleaned.csv').open(newline='') as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows, [['id','note'], ['01','é\nsecond line']])

    def test_invalid_headers_fail_before_output(self):
        for text in ['', 'id,id\n1,2\n', 'id,\n1,2\n']:
            with self.assertRaises(ValueError):
                self.run_csv(text)
            self.assertFalse(self.output.exists())

    def test_missing_required_values_are_not_invented(self):
        r = self.run_csv('id,name\n1,\n', required=['name'])
        self.assertEqual(r['counts']['missing_required_cells'], 1)
        self.assertEqual(r['counts']['kept'], 1)

    def test_refuse_overwrite_and_missing_column(self):
        self.source.write_text('id\n1\n')
        with self.assertRaises(ValueError):
            clean(self.source, self.output, required=['missing'])
        clean(self.source, self.output)
        before = (self.output/'cleaned.csv').read_bytes()
        with self.assertRaises(ValueError):
            clean(self.source, self.output)
        self.assertEqual(before, (self.output/'cleaned.csv').read_bytes())

    def test_source_unchanged_and_repeatable_hash(self):
        self.source.write_bytes(b'id,name\n01,Ada\n')
        before = self.source.read_bytes()
        a = clean(self.source, self.output)
        b = clean(self.source, self.root/'second')
        self.assertEqual(before, self.source.read_bytes())
        self.assertEqual(a, b)

    def test_malformed_quotes_rejected(self):
        with self.assertRaises(csv.Error):
            self.run_csv('id,note\n1,"unterminated')
        self.assertFalse(self.output.exists())

    def test_semicolon(self):
        r = self.run_csv('id;name\n1;Ada\n', delimiter=';')
        self.assertEqual(r['counts']['kept'], 1)


if __name__ == '__main__':
    unittest.main()
