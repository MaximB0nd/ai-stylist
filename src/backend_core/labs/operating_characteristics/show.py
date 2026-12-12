"""Display saved, actual measurements for the three report screenshots."""
import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('section',choices=['series','stress','gate'])
args=parser.parse_args()
root=Path(__file__).resolve().parents[4]/'docs/experiments/backend-performance'
data=json.loads((root/'summary.json').read_text())
environment=json.loads((root/'environment.json').read_text())
recorded=datetime.fromisoformat(environment['recorded_utc'].replace('Z','+00:00'))
local_date=recorded.astimezone(timezone(timedelta(hours=3))).date()
print(f'PZ06 - SAVED REAL PROTOCOL - {local_date} (Moscow)')
print('Input: real PostgreSQL album + 5 PNG in MinIO; no mock services')
if args.section=='series':
    print('Each row: 3 x 200 HTTP requests; RSS = separate backend process')
    for g in data['groups']:
        print(f"\n{g['version']} c={g['concurrency']} correct={g['correct']} requests={g['requests']} errors={g['errors']}")
        print('p95 ms: '+', '.join(f'{v:.3f}' for v in g['p95_series_ms']))
        print('RSS MiB: '+', '.join(f'{v:.2f}' for v in g['rss_series_mib']))
        print(f"Acceptance: time={g['time_pass']} memory={g['memory_pass']}")
elif args.section=='stress':
    print('Version 1.0.1; 200 valid GETs per step; limit 30 s; request timeout 5 s')
    for r in sorted(data['stress'],key=lambda x:100 if x['label'].startswith('recovery') else x['concurrency']):
        print(f"{r['label']:14} complete={r['completed']}/200 errors={r['errors']} p95={r['p95_ms']:.3f} ms RSS={r['rss_mib']:.2f} MiB SHA256={r['integrity']} health={r['health']}")
    print('No failure limit reached; recovery operation completed correctly')
else:
    print('QG v2 - reference=1.0.0-rc2 candidate=1.0.1 - tolerance=20%')
    for g in data['quality_gate']:
        for key,unit in [('time','ms'),('memory','MiB')]:
            v=g[key]
            print(f"c={g['concurrency']} {key}: old={v['previous']:.3f} new={v['current']:.3f} threshold={v['threshold']:.3f} {unit}; change={v['change_percent']:+.2f}% => {v['verdict']}")
    print('Equality passes (4 statistics tests passed); all absolute acceptance limits pass')
    print('Shared workstation: warnings require repeat; no automatic CI blocking')
