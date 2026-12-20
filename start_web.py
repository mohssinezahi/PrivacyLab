"""Start the local Next.js and FastAPI services without visible helper windows."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parent

def healthy(url,expected):
    try:
        with urlopen(url,timeout=2) as r: return expected in r.read().decode('utf-8')
    except Exception: return False

def launch():
    os.chdir(ROOT)
    flags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
    reports=ROOT/'reports'; reports.mkdir(exist_ok=True)
    services=[('api',[sys.executable,'-m','uvicorn','backend.api:app','--host','127.0.0.1','--port','8000'],ROOT,'http://127.0.0.1:8000/api/health','local-synthetic-laboratory'),
              ('web',[shutil.which('node') or 'node',str(ROOT/'frontend/node_modules/next/dist/bin/next'),'start','--hostname','127.0.0.1','--port','3000'],ROOT/'frontend','http://127.0.0.1:3000','PrivacyLab')]
    for name,command,cwd,url,expected in services:
        if not healthy(url,expected):
            with (reports/f'{name}.stdout.log').open('a',encoding='utf-8') as stdout,(reports/f'{name}.stderr.log').open('a',encoding='utf-8') as stderr:
                process=subprocess.Popen(command,cwd=cwd,stdout=stdout,stderr=stderr,creationflags=flags)
            for _ in range(40):
                if healthy(url,expected): break
                if process.poll() is not None: raise RuntimeError(f'{name}: démarrage échoué ; consulter reports/{name}.stderr.log')
                time.sleep(.5)
            else: raise RuntimeError(f'{name}: service indisponible après démarrage')
        print(f'{name}: opérationnel',flush=True)
    print('PrivacyLab: http://127.0.0.1:3000',flush=True)

if __name__=='__main__': launch()
