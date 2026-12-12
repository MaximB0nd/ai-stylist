"""Summarize actual series; acceptance and regression are separate decisions."""
import argparse
import json
from pathlib import Path
import statistics


def regression(previous,current,tolerance=.20):
    threshold=previous*(1+tolerance)
    return {'previous':previous,'current':current,'threshold':threshold,
            'change_percent':(current/previous-1)*100,
            'verdict':'PASS' if current<=threshold else 'WARN'}


def summarize(root):
    raw=sorted((root/'raw').glob('*.json'))
    runs=[json.loads(p.read_text()) for p in raw]
    groups=[]
    for version in ('1.0.0-rc2','1.0.1'):
        for c in (1,4):
            series=[r for r in runs if r['label'].startswith(version+'-c'+str(c)+'-r')]
            if len(series)!=3:raise ValueError('Expected exactly three series per version and mode')
            valid=all(r['completed']==r['attempts'] and not r['errors'] and not r['deadline'] and r['integrity'] and r['health']==200 for r in series)
            time_limit=250 if c==1 else 1000;memory_limit=256 if c==1 else 384
            groups.append(dict(version=version,concurrency=c,p95_series_ms=[r['p95_ms'] for r in series],
                               median_p95_ms=statistics.median(r['p95_ms'] for r in series),
                               rss_series_mib=[r['rss_mib'] for r in series],max_rss_mib=max(r['rss_mib'] for r in series),
                               requests=sum(r['completed'] for r in series),errors=sum(r['errors'] for r in series),
                               time_limit_ms=time_limit,memory_limit_mib=memory_limit,
                               time_pass=valid and all(r['p95_ms']<=time_limit for r in series),
                               memory_pass=valid and all(r['rss_mib']<=memory_limit for r in series),correct=valid,
                               raw_files=[r['label']+'.json' for r in series]))
    gates=[]
    for c in (1,4):
        a,b=[g for g in groups if g['concurrency']==c]
        overlap=max(min(a['p95_series_ms']),min(b['p95_series_ms']))<=min(max(a['p95_series_ms']),max(b['p95_series_ms']))
        gates.append(dict(concurrency=c,time=regression(a['median_p95_ms'],b['median_p95_ms']),
                          memory=regression(a['max_rss_mib'],b['max_rss_mib']),time_ranges_overlap=overlap,
                          action='Trend only on shared workstation; WARN requires comparable repeat, no automatic CI block'))
    stress=[r for r in runs if r['label'].startswith('stress') or r['label'].startswith('recovery')]
    stress=[{k:v for k,v in r.items() if k not in ('requests','memory_samples')} for r in stress]
    result=dict(groups=groups,quality_gate=gates,stress=stress,total_measured_requests=sum(r['completed'] for r in runs),
                total_errors=sum(r['errors'] for r in runs),source_files=[p.name for p in raw])
    (root/'summary.json').write_text(json.dumps(result,indent=2))
    print('VERSION          c   p95 by series (ms)               RSS by series (MiB)       correct')
    for g in groups:
        print(f"{g['version']:16} {g['concurrency']}   {', '.join(f'{v:.3f}' for v in g['p95_series_ms']):34} {', '.join(f'{v:.2f}' for v in g['rss_series_mib']):25} {g['correct']}")
    for r in stress:print('STRESS/RECOVERY',json.dumps(r))
    for g in gates:print('QUALITY GATE V2',json.dumps(g))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results',type=Path)
    args=parser.parse_args();summarize(args.results)
