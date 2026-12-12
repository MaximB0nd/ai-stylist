"""Run the predeclared PZ06 series on an isolated real Docker stack."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import time

LAB=Path(__file__).resolve().parent
REPO=LAB.parents[3]
PRIVATE=REPO/'.venv/pz06-private'
RESULTS=REPO/'docs/experiments/backend-performance/raw'


def call(args,env,capture=False):
    result=subprocess.run(args,env=env,check=True,capture_output=capture,text=True)
    return result.stdout if capture else None


def main():
    PRIVATE.mkdir(parents=True,exist_ok=True);RESULTS.mkdir(parents=True,exist_ok=True)
    config=PRIVATE/'runtime.env'
    if not config.exists():
        values=dict(ENVIRONMENT='staging',SECRET_KEY=secrets.token_hex(32),POSTGRES_SERVER='db',POSTGRES_USER='stylist',
                    POSTGRES_PASSWORD=secrets.token_hex(24),POSTGRES_DB='stylist',MINIO_ENDPOINT='minio:9000',
                    MINIO_PUBLIC_ENDPOINT='minio:9000',MINIO_ACCESS_KEY='release-admin',MINIO_SECRET_KEY=secrets.token_hex(24),
                    MINIO_BUCKET='stylist-pz06',MINIO_PRESIGNED_TTL='3600',AI_CORE_URL='http://127.0.0.1:18001',
                    AI_CORE_SERVICE_TOKEN=secrets.token_hex(24),AI_CORE_WEBHOOK_SECRET=secrets.token_hex(24),ADMIN_ENABLED='false')
        config.write_text(''.join(f'{k}={v}\n' for k,v in values.items()));os.chmod(config,0o600)
    env=os.environ.copy()
    env.update(dict(line.split('=',1) for line in config.read_text().splitlines()))
    env.update(PRIVATE_ENV=str(config),PRIVATE_DIR=str(PRIVATE),LAB_DIR=str(LAB),RESULT_DIR=str(RESULTS))
    base=['docker','compose','-p','stylist-pz06','-f',str(LAB/'compose.yaml')]
    def compose(*args,capture=False):return call(base+list(args),env,capture)
    def start(version):
        env['BACKEND_IMAGE']='stylist-backend-release:'+version
        compose('up','-d','--wait','--wait-timeout','120','--force-recreate','backend')
    def measure(label,c):
        compose('run','--rm','--no-deps','-T','client','measure','--label',label,'--concurrency',str(c))
        result=json.loads((RESULTS/(label+'.json')).read_text())
        if result['health']!=200 or not result['integrity'] or result['deadline']:
            raise RuntimeError('Stop condition reached; retain partial measurements')
    start('1.0.1')
    if not (PRIVATE/'fixture.json').exists():compose('run','--rm','--no-deps','-T','client','prepare')
    fixture=json.loads((PRIVATE/'fixture.json').read_text())
    (RESULTS.parent/'input.json').write_text(json.dumps({k:v for k,v in fixture.items() if k not in ('email','password')},indent=2))
    environment={
        'recorded_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
        'docker':call(['docker','version','--format','{{.Server.Version}}'],env,True).strip(),
        'compose':call(['docker','compose','version','--short'],env,True).strip(),
        'backend_limits':{'cpus':2,'memory_mib':512},
        'plan_revision':call(['git','rev-parse','HEAD'],env,True).strip(),
        'images':json.loads(call(['docker','image','inspect','stylist-backend-release:1.0.0-rc2','stylist-backend-release:1.0.1'],env,True)),
    }
    # Keep only image identity and platform, not the complete Docker configuration.
    environment['images']=[{k:x[k] for k in ('Id','RepoTags','Architecture','Os')} for x in environment['images']]
    (RESULTS.parent/'environment.json').write_text(json.dumps(environment,indent=2))
    for round_index in range(3):
        versions=['1.0.0-rc2','1.0.1'] if round_index!=1 else ['1.0.1','1.0.0-rc2']
        for version in versions:
            for c in (1,4):
                start(version)
                measure(f'{version}-c{c}-r{round_index+1}',c)
    start('1.0.1')
    for c in (8,16,32):
        measure(f'stress-c{c}',c)
        result=json.loads((RESULTS/f'stress-c{c}.json').read_text())
        if result['errors']:break
    measure('recovery-c1',1)
    print('All planned series complete; raw request and RSS data saved')


if __name__=='__main__':main()
