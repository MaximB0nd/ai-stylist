"""Display saved real PZ06 evidence; this command does not rerun the browser."""
import argparse
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parents[4]
RESULTS = ROOT / 'docs/experiments/frontend-defect-diagnosis-v2/results'


def load(name):
    return json.loads((RESULTS / name).read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('section', choices=['reproduce', 'trace', 'compare', 'diagnostics'])
    args = parser.parse_args()
    environment = load('environment.json')
    print('MDK01.04 PZ06 SIMONENKO - SAVED REAL BOUNDARY-DEFECT PROTOCOL')
    print('Recorded UTC:', environment['started_utc'])
    print('BEFORE:', environment['before'])
    if args.section == 'reproduce':
        data = load('before.json')
        print('Edge:', data['browser'], '| viewport:', data['viewport'])
        print('Expected: target link is current after the anchor transition')
        for row in data['cases']:
            print(f"repeat={row['repeat']} target={row['expected']} current={row['current']} pass={row['passed']}")
        print('JS errors:', data['errors'], '| source SHA256:', data['scriptSHA256'])
    elif args.section == 'trace':
        data = load('trace.json')
        row = data['pauses'][0]
        print('Actual CDP Debugger.paused; breakpoint line:', data['breakpointLine'])
        for frame in row['frames'][:3]:
            print('FRAME', frame['function'], 'line', frame['line'])
        state = row['state']
        print('hash=', state['hash'], 'selectedId=', state['selectedId'])
        print('atBottom=', state['atBottom'], 'scrollY=', state['scrollY'])
        print('height=', state['height'], 'documentHeight=', state['documentHeight'], 'remainingScroll=', state['remainingScroll'])
        print('targetTop=', state['targetTop'], 'CSS offset=', state['targetOffset'])
        for sample in data['samples']:
            print('after', sample['afterMs'], 'ms:', sample['current'], 'scrollY=', sample['scrollY'])
    elif args.section == 'compare':
        print('AFTER:', environment['after_revision'])
        for version in ('before', 'after'):
            data = load(version + '.json')
            for row in data['cases'][:3]:
                print(version, row['expected'], '->', row['current'], 'pass=', row['passed'])
            print(version, 'passed=', sum(r['passed'] for r in data['cases']), '/', len(data['cases']),
                  'source SHA256=', data['scriptSHA256'])
        for run in load('runs.json'):
            if run['name'] in ('before', 'after', 'unit-tests', 'python-tests'):
                print(run['name'], 'exit=', run['actual_exit'], 'expected=', run['expected_exit'])
        for name in ('unit-tests.log', 'python-tests.log'):
            for line in (RESULTS / name).read_text(encoding='utf-8').splitlines():
                if any(key in line for key in ('tests 82', 'pass 82', 'fail 0', 'Ran ', 'OK')):
                    print(line.lstrip('\u2139 '))
    else:
        for version in ('instrumented', 'after'):
            data = load(version + '-diagnostics.json')
            print('\nVERSION', version, 'source SHA256=', data['scriptSHA256'])
            for row in data['cases'][:3]:
                record = next(r for r in row['records'] if r['stage'] == 'settled')
                print('operation=', record['operation'], 'stage=', record['stage'],
                      'target=', record['targetId'], 'selected=', record['selectedId'], 'matched=', record['matched'])
                print('  remainingScroll=', record['remainingScroll'], 'targetGap=', record['targetGap'],
                      'targetTop=', record['targetTop'], 'offset=', record['offset'])
        print('Default off: records=', load('after.json')['diagnosticsCount'])


if __name__ == '__main__':
    main()
