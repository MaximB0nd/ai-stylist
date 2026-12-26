"""Build isolated real frontend snapshots without changing existing lab containers."""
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
PRIVATE = ROOT / '.venv/sofia-pz06-private'
OUTPUT = ROOT / 'docs/experiments/frontend-defect-diagnosis/results'
BEFORE = '422997977b02c4298c2d4a6bdd88e17bf3f32bea'
FIX = 'e0db688fcfd16c8fcf8a808b3279580780b76e62'
PORTS = {'before': 15105, 'after': 15106, 'instrumented': 15107}
IMPORT = 'import { attachPrivacyDiagnostics } from "./privacy_diagnostics.js?v=front34-1";\n'
ATTACH = '\tconst diagnostics = attachPrivacyDiagnostics(anchor, sections);\n\n'
SELECT = '\t\tdiagnostics.select(sectionId);\n'


def prepare(version, base_image):
    target = PRIVATE / version / 'src/frontend'
    target.mkdir(parents=True, exist_ok=True)
    if version == 'after':
        shutil.copytree(ROOT / 'src/frontend', target, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('.venv', 'node_modules', '__pycache__'))
    else:
        archive = subprocess.check_output(['git', 'archive', '--format=zip', BEFORE, 'src/frontend'], cwd=ROOT)
        with ZipFile(io.BytesIO(archive)) as z:
            z.extractall(PRIVATE / version)
    layout = target / 'public/js/pages/layout.js'
    original = layout.read_text(encoding='utf-8')
    if version == 'instrumented':
        changed = IMPORT + original.replace('\tfunction setCurrent(sectionId) {',
                                             ATTACH + '\tfunction setCurrent(sectionId) {', 1)
        needle = '\t\t}\n\t}\n\n\tprivacyAnchorObserver?.disconnect();'
        assert changed.count(needle) == 1
        changed = changed.replace(needle, '\t\t}\n' + SELECT + '\t}\n\n\tprivacyAnchorObserver?.disconnect();', 1)
        # Removing only the three diagnostic additions must reproduce the original.
        assert changed.removeprefix(IMPORT).replace(ATTACH, '', 1).replace(SELECT, '', 1) == original
        layout.write_text(changed, encoding='utf-8')
        shutil.copy2(ROOT / 'src/frontend/public/js/pages/privacy_diagnostics.js', layout.with_name('privacy_diagnostics.js'))
    revision = BEFORE[:12] if version == 'before' else BEFORE[:12] + '+dirty'
    (target / '.source-revision').write_text(revision, encoding='ascii')
    dockerfile = PRIVATE / f'{version}.Dockerfile'
    dockerfile.write_text(f'FROM {base_image}\nCOPY . /app\n'
                          'CMD ["/app/.venv/bin/python","-m","uvicorn","main:app",'
                          '"--host","0.0.0.0","--port","5091"]\n', encoding='utf-8')
    image = f'stylist-sofia-pz06-{version}'
    subprocess.run(['docker', 'build', '-t', image, '-f', str(dockerfile), str(target)], check=True)
    name = image
    if subprocess.run(['docker', 'container', 'inspect', name], capture_output=True).returncode == 0:
        subprocess.run(['docker', 'rm', '-f', name], check=True)
    subprocess.run(['docker', 'run', '-d', '--name', name, '-p', f'127.0.0.1:{PORTS[version]}:5091',
                    '-e', 'APP_ENV=development', image], check=True)
    for _ in range(40):
        try:
            with urlopen(f'http://127.0.0.1:{PORTS[version]}/privacy', timeout=2) as response:
                if response.status == 200:
                    break
        except OSError:
            pass
        time.sleep(1)
    else:
        raise RuntimeError('Frontend did not start')
    OUTPUT.mkdir(parents=True, exist_ok=True)
    manifest = {'version': version, 'before': BEFORE, 'historical_fix': FIX,
                'port': PORTS[version], 'image': subprocess.check_output(['docker', 'image', 'inspect', image,
                    '--format', '{{.Id}}'], text=True).strip(),
                'layout_sha256': hashlib.sha256(layout.read_bytes()).hexdigest(),
                'original_layout_sha256': hashlib.sha256(original.encode()).hexdigest(),
                'historical_algorithm_preserved': version == 'instrumented'}
    (OUTPUT / f'snapshot-{version}.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(json.dumps(manifest))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('version', choices=[*PORTS, 'all'])
    parser.add_argument('--base-image', default='ai-stylist-frontend:latest')
    args = parser.parse_args()
    for version in PORTS if args.version == 'all' else [args.version]:
        prepare(version, args.base_image)
