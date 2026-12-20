"""Run browser checks with an isolated budget and deterministic generation.

Ports 3000/8000 must be free. Only processes started here are stopped.
"""
from pathlib import Path
import os
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[1]


def main():
    for port in (3000,8000):
        with socket.socket() as sock:
            if sock.connect_ex(('127.0.0.1',port))==0:
                raise RuntimeError(f'Port {port} is already in use; stop the demo before isolated checks.')
    folder=ROOT/'reports/web-audit'
    folder.mkdir(parents=True,exist_ok=True)
    env={**os.environ,'NVIDIA_LLM_ENABLED':'false',
         'PRIVACYLAB_DB':str(folder/f'check-{time.time_ns()}.sqlite3')}
    flags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
    commands=[([sys.executable,'-m','uvicorn','backend.api:app','--host','127.0.0.1','--port','8000'],ROOT,
               'http://127.0.0.1:8000/api/health'),
              (['node',str(ROOT/'frontend/node_modules/next/dist/bin/next'),'start','--hostname','127.0.0.1','--port','3000'],
               ROOT/'frontend','http://127.0.0.1:3000')]
    processes=[]
    with (folder/'services.log').open('w',encoding='utf-8') as log:
        try:
            for command,cwd,url in commands:
                process=subprocess.Popen(command,cwd=cwd,env=env,stdout=log,stderr=log,creationflags=flags)
                processes.append(process)
                for _ in range(60):
                    if process.poll() is not None: raise RuntimeError('Service exited; see services.log')
                    try:
                        with urlopen(url,timeout=1) as r:
                            if r.status==200: break
                    except OSError: pass
                    time.sleep(.5)
                else: raise RuntimeError('Service readiness timed out')
            subprocess.run([sys.executable,'scripts/web_e2e.py'],cwd=ROOT,env=env,check=True)
        finally:
            for process in reversed(processes):
                if process.poll() is None:
                    process.terminate()
                    try: process.wait(timeout=10)
                    except subprocess.TimeoutExpired: process.kill(); process.wait()


if __name__=='__main__': main()
