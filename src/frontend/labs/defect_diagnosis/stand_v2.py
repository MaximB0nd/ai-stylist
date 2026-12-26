"""Frozen snapshots for the newly discovered document-boundary defect."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import time
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[4]
PRIVATE = ROOT / '.venv/sofia-pz06v2-private'
OUTPUT = ROOT / 'docs/experiments/frontend-defect-diagnosis-v2/results'
BEFORE = '2b0a1e8d63fb44310c5644e15690d8eb268be494'
PORTS = {'before': 15115, 'after': 15116, 'instrumented': 15117}


def prepare(version, base_image, after_revision):
    target = PRIVATE / version / 'src/frontend'
    target.mkdir(parents=True, exist_ok=True)
    revision = BEFORE if version != 'after' else after_revision
    if revision:
        revision = subprocess.check_output(['git', 'rev-parse', revision + '^{commit}'],
                                           cwd=ROOT, text=True).strip()
        archive = subprocess.check_output(['git', 'archive', '--format=zip', revision, 'src/frontend'], cwd=ROOT)
        with ZipFile(io.BytesIO(archive)) as z:
            z.extractall(PRIVATE / version)
    else:
        shutil.copytree(ROOT / 'src/frontend', target, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('.venv', 'node_modules', '__pycache__'))
    layout = target / 'public/js/pages/layout.js'
    if version != 'after':
        # Preserve the Windows checkout byte format used in the initial browser observation.
        layout.write_bytes(layout.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
    original = layout.read_bytes()
    if version == 'instrumented':
        shutil.copy2(ROOT / 'src/frontend/public/js/pages/privacy_diagnostics.js', layout.with_name('privacy_diagnostics.js'))
        assert layout.read_bytes() == original
    stamp = revision[:12] if revision else BEFORE[:12] + '+dirty'
    if version == 'instrumented': stamp += '+dirty'
    (target / '.source-revision').write_text(stamp, encoding='ascii')
    dockerfile = PRIVATE / f'{version}.Dockerfile'
    dockerfile.write_text(f'FROM {base_image}\nCOPY . /app\n'
                          'CMD ["/app/.venv/bin/python","-m","uvicorn","main:app",'
                          '"--host","0.0.0.0","--port","5091"]\n', encoding='utf-8')
    image = f'stylist-sofia-pz06v2-{version}'
    subprocess.run(['docker', 'build', '-t', image, '-f', str(dockerfile), str(target)], check=True)
    if subprocess.run(['docker', 'container', 'inspect', image], capture_output=True).returncode == 0:
        subprocess.run(['docker', 'rm', '-f', image], check=True)
    subprocess.run(['docker', 'run', '-d', '--name', image, '-p', f'127.0.0.1:{PORTS[version]}:5091',
                    '-e', 'APP_ENV=development', image], check=True)
    for _ in range(40):
        try:
            with urlopen(f'http://127.0.0.1:{PORTS[version]}/privacy', timeout=2) as response:
                if response.status == 200: break
        except OSError:
            pass
        time.sleep(1)
    else:
        raise RuntimeError('Frontend did not start')
    OUTPUT.mkdir(parents=True, exist_ok=True)
    manifest = {'version': version, 'baseline': BEFORE, 'source_revision': revision or 'working-tree',
                'port': PORTS[version], 'image': subprocess.check_output(['docker','image','inspect',image,
                    '--format','{{.Id}}'],text=True).strip(),
                'layout_sha256': hashlib.sha256(layout.read_bytes()).hexdigest(),
                'original_layout_sha256': hashlib.sha256(original).hexdigest(),
                'selection_algorithm_unchanged': version == 'instrumented'}
    (OUTPUT / f'snapshot-{version}.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps(manifest))


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('version', choices=[*PORTS,'all'])
    p.add_argument('--base-image',default='ai-stylist-frontend:latest')
    p.add_argument('--after-revision')
    args=p.parse_args()
    for version in PORTS if args.version=='all' else [args.version]:
        prepare(version,args.base_image,args.after_revision)
