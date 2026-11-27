#!/usr/bin/env python3
"""Conservative, offline CSV cleanup with row-level audit and reconciliation."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe_cell(value):
    # Quoting a CSV field does not prevent spreadsheet formula execution.
    return "'" + value if value.lstrip().startswith(('=', '+', '-', '@')) else value


def clean(source, output, *, encoding='utf-8-sig', delimiter=',', trim=False,
          deduplicate=False, spreadsheet_safe=False, required=()):
    source, output = Path(source), Path(output)
    if output.exists():
        raise ValueError('Output directory exists; use a new path to preserve previous results.')
    if not source.is_file():
        raise ValueError('Input must be an existing local file.')
    raw = source.read_bytes()
    text = raw.decode(encoding)
    reader = csv.reader(io.StringIO(text, newline=''), delimiter=delimiter, strict=True)
    try:
        header = next(reader)
    except StopIteration:
        raise ValueError('CSV is empty.') from None
    if not header or any(not h.strip() for h in header) or len(set(header)) != len(header):
        raise ValueError('Headers must be nonempty and unique; source needs review.')
    missing = set(required) - set(header)
    if missing:
        raise ValueError('Required columns absent: ' + ', '.join(sorted(missing)))
    rows, audit, quarantine, seen = [], [], [], set()
    counts = dict(input_records=0, kept=0, blank=0, duplicates=0, quarantined=0,
                  trimmed_cells=0, escaped_cells=0, missing_required_cells=0)
    for record, row in enumerate(reader, 2):
        counts['input_records'] += 1
        if not row or all(v == '' for v in row):
            counts['blank'] += 1
            audit.append([record, '', 'blank_record', '', ''])
            continue
        if len(row) != len(header):
            counts['quarantined'] += 1
            quarantine.append({'record': record, 'reason': 'column_count', 'values': row})
            audit.append([record, '', 'quarantined_column_count', str(len(row)), str(len(header))])
            continue
        if trim:
            for col, value in enumerate(row):
                after = value.strip()
                if after != value:
                    counts['trimmed_cells'] += 1
                    audit.append([record, header[col], 'trim', value, after])
                    row[col] = after
        for col in required:
            if not row[header.index(col)].strip():
                counts['missing_required_cells'] += 1
                audit.append([record, col, 'missing_required', '', ''])
        key = tuple(row)
        if deduplicate and key in seen:
            counts['duplicates'] += 1
            audit.append([record, '', 'duplicate_record', '', ''])
            continue
        seen.add(key)
        if spreadsheet_safe:
            for col, value in enumerate(row):
                after = safe_cell(value)
                if after != value:
                    counts['escaped_cells'] += 1
                    audit.append([record, header[col], 'spreadsheet_escape', value, after])
                    row[col] = after
        rows.append(row)
        counts['kept'] += 1
    accounted = counts['kept'] + counts['blank'] + counts['duplicates'] + counts['quarantined']
    if accounted != counts['input_records']:
        raise RuntimeError('Record reconciliation failed.')
    output.mkdir(parents=True)
    def write_csv(name, headings, values):
        with (output / name).open('w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(headings)
            writer.writerows(values)
    # Audit is spreadsheet-safe even when source values are not. JSON quarantine
    # retains originals; it must not be imported into a spreadsheet without review.
    write_csv('cleaned.csv', [safe_cell(h) for h in header] if spreadsheet_safe else header, rows)
    write_csv('audit.csv', ['record', 'column', 'action', 'before', 'after'],
              [[safe_cell(str(v)) for v in row] for row in audit])
    (output / 'quarantine.json').write_text(json.dumps(quarantine, ensure_ascii=False, indent=2)+'\n')
    report = {'input_sha256': hashlib.sha256(raw).hexdigest(),
              'output_sha256': digest(output / 'cleaned.csv'), 'counts': counts,
              'records_reconciled': True, 'options': {'trim': trim, 'deduplicate': deduplicate,
              'spreadsheet_safe': spreadsheet_safe, 'encoding': encoding,
              'delimiter': delimiter, 'required': list(required)},
              'limitations': ['No inferred corrections, fuzzy matches, date or numeric conversion.',
              'Missing required values are flagged, not filled.',
              'Record indexes are logical CSV records, not physical lines.',
              'Audit and quarantine contain source data; keep client results private.']}
    (output / 'report.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--encoding', default='utf-8-sig')
    p.add_argument('--delimiter', default=',')
    p.add_argument('--trim', action='store_true')
    p.add_argument('--deduplicate', action='store_true')
    p.add_argument('--spreadsheet-safe', action='store_true')
    p.add_argument('--required', action='append', default=[])
    a = p.parse_args()
    if len(a.delimiter) != 1:
        p.error('delimiter must be one character')
    try:
        report = clean(a.input, a.out, encoding=a.encoding, delimiter=a.delimiter,
                       trim=a.trim, deduplicate=a.deduplicate,
                       spreadsheet_safe=a.spreadsheet_safe, required=a.required)
    except (ValueError, OSError, UnicodeError, csv.Error) as e:
        p.exit(2, f'Cannot process CSV: {e}\n')
    print(json.dumps(report['counts'], sort_keys=True))


if __name__ == '__main__':
    main()
