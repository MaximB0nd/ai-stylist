"""Collect fresh real-browser evidence and the frontend regression suites."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import subprocess

ROOT = Path(__file__).resolve().parents[4]
OUTPUT = ROOT / 'docs/experiments/frontend-defect-diagnosis/results'
LAB = ROOT / 'src/frontend/labs/defect_diagnosis'


def invoke(name, command, expected=0, cwd=ROOT):
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    # Normalize trailing log padding only; preserve every recorded value and line.
    log = '\n'.join(line.rstrip() for line in (result.stdout + result.stderr).splitlines()) + '\n'
    (OUTPUT / f'{name}.log').write_text(log, encoding='utf-8')
    print(f'{name}: exit={result.returncode}, expected={expected}', flush=True)
    if result.returncode != expected:
        print((result.stdout + result.stderr)[-3000:], flush=True)
        raise RuntimeError(f'{name} failed')
    return {'name': name, 'command': command, 'actual_exit': result.returncode, 'expected_exit': expected}


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    env = {'started_utc': datetime.now(timezone.utc).isoformat(), 'host': platform.platform(),
           'node': subprocess.check_output(['node', '--version'], text=True).strip(),
           'docker': subprocess.check_output(['docker', 'version', '--format', '{{.Server.Version}}'], text=True).strip(),
           'compose': subprocess.check_output(['docker', 'compose', 'version', '--short'], text=True).strip(),
           'frontend_python': subprocess.check_output(['docker', 'exec', 'stylist-sofia-pz06-after',
               '/app/.venv/bin/python', '--version'], text=True).strip(),
           'playwright_module': Path(os.environ.get('PLAYWRIGHT_MODULE', 'playwright')).name,
           'before': '422997977b02c4298c2d4a6bdd88e17bf3f32bea',
           'historical_fix': 'e0db688fcfd16c8fcf8a808b3279580780b76e62'}
    (OUTPUT / 'environment.json').write_text(json.dumps(env, indent=2), encoding='utf-8')
    runs = []
    for version, diagnostic, expected in [('before', False, 1), ('after', False, 0),
                                           ('instrumented', True, 1), ('after', True, 0)]:
        command = ['node', str(LAB / 'browser.cjs'), version]
        if diagnostic:
            command.append('--diagnostics')
        runs.append(invoke(version + ('-diagnostics' if diagnostic else ''), command, expected))
    runs.append(invoke('trace', ['node', str(LAB / 'trace.cjs')]))
    runs.append(invoke('extra', ['node', str(LAB / 'extra.cjs')]))
    runs.append(invoke('unit-tests', ['node', '--test', '--experimental-test-coverage', 'tests/*.test.js'],
                       cwd=ROOT / 'src/frontend'))
    runs.append(invoke('python-tests', ['docker', 'exec', '-w', '/app', 'stylist-sofia-pz06-after',
                       '/app/.venv/bin/python', '-m', 'unittest', 'discover', '-s', 'tests']))
    (OUTPUT / 'runs.json').write_text(json.dumps(runs, indent=2), encoding='utf-8')
    from summarize import main as summarize
    summarize()
    print('Real protocol collected; before/instrumented exit 1 denotes the reproduced historical defect.', flush=True)


if __name__ == '__main__':
    main()
