"""Create an allowlisted, credential-checked source release (no runtime state)."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import zipfile

ROOT=Path(__file__).resolve().parents[1]
SKIP={'__pycache__','node_modules','.next','.pytest_cache'}


def release_files():
    selected=set()
    for name in ('backend','frontend','rag','tests','ui','docs','scripts','notebooks','.github','.streamlit'):
        for p in (ROOT/name).rglob('*'):
            if p.is_file() and not (set(p.parts)&SKIP) and p.suffix not in ('.pyc','.tsbuildinfo','.log'):
                selected.add(p)
    for pattern in ('requirements*.txt','*.py','README.md','.env.example','.gitignore','.gitattributes','pytest.ini'):
        selected.update(ROOT.glob(pattern))
    selected.update((ROOT/'data').glob('*.json'))
    selected.update(p for p in (ROOT/'data/generated').rglob('*') if p.is_file())
    for name in ('reports/results','reports/figures'):
        selected.update(p for p in (ROOT/name).glob('*') if p.is_file())
    for name in ('report.pdf','report.md','PrivacyLab_Research_Report.pdf','PrivacyLab_Research_Report.md','research_evidence_manifest.json'):
        selected.add(ROOT/'reports'/name)
    for name in ('epsilon_results.png','aggregate_error.png'):
        selected.add(ROOT/'reports/research-figures'/name)
    for name in ('e2e_results.json','overview.png','playground.png','privacy.png','comparison.png','mobile.png'):
        selected.add(ROOT/'reports/web-audit'/name)
    study=sorted((ROOT/'reports/epsilon_study').glob('*/status.json'))[-1].parent
    selected.update(p for p in study.rglob('*') if p.is_file() and p.suffix not in ('.log','.tmp'))
    return sorted(p for p in selected if p.is_file())


def main():
    files=release_files()
    # Check the actual configured key without logging or storing its value.
    from sys import path
    path.insert(0,str(ROOT))
    from rag.generation import _load_dotenv
    import os
    _load_dotenv()
    secret=os.environ.get('NVIDIA_API_KEY','').encode()
    patterns=[rb'gh[pousr]_[A-Za-z0-9]{30,}',rb'github_pat_[A-Za-z0-9_]{30,}',rb'nvapi-[A-Za-z0-9_-]{25,}',rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----']
    for p in files:
        if p.name=='.env' or p.suffix in ('.sqlite3','.db'):raise RuntimeError('Runtime file in release')
        data=p.read_bytes()
        if (len(secret)>12 and secret in data) or any(re.search(pattern,data) for pattern in patterns):
            raise RuntimeError(f'Potential credential in release file: {p.relative_to(ROOT)}')
    target=ROOT/'dist/PrivacyLab'
    if target.exists():
        raise RuntimeError('Release folder already exists; choose a new destination rather than overwriting it.')
    target.mkdir(parents=True)
    for p in files:
        destination=target/p.relative_to(ROOT)
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(p,destination)
    manifest={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    (target/'release_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    archive=ROOT/'dist/PrivacyLab_verified.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in target.rglob('*'):
            if p.is_file():z.write(p,Path('PrivacyLab')/p.relative_to(target))
    print(json.dumps({'files':len(files),'folder':str(target),'archive':str(archive),'archive_bytes':archive.stat().st_size,'credential_scan':'passed'}))


if __name__=='__main__':main()
