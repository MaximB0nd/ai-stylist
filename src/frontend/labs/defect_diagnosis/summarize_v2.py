"""Combine raw protocols without replacing their recorded values."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / 'docs/experiments/frontend-defect-diagnosis-v2/results'


def load(name):
    return json.loads((OUT / name).read_text(encoding='utf-8'))


def main():
    comparison = {name: load(name + '.json') for name in ('before', 'after', 'mobile')}
    comparison['runs'] = load('runs.json')
    diagnostics = {name: load(name + '-diagnostics.json') for name in ('instrumented', 'after')}
    for version in ('before', 'after'):
        data = comparison[version]
        assert data['errors'] == []
        print(version, 'passed', sum(r['passed'] for r in data['cases']), '/', len(data['cases']))
    assert comparison['before']['cases'][0]['expected'] == comparison['after']['cases'][0]['expected']
    for version, data in diagnostics.items():
        assert data['errors'] == []
        records = [r for row in data['cases'] for r in row['records'] if r['stage'] == 'settled']
        assert len(records) == len(data['cases']) == 9
        print(version, 'settled', len(records), 'matched', sum(r['matched'] for r in records))
    for name, data in [('comparison.json', comparison), ('diagnostics.json', diagnostics)]:
        (OUT / name).write_text(json.dumps(data, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
