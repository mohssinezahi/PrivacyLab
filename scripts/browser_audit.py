"""Optional real-browser smoke audit; uses installed Edge, no external service."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright

def main():
    dest=Path('reports/screenshots'); dest.mkdir(parents=True,exist_ok=True)
    checks=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1050},device_scale_factor=1)
        page.goto('http://127.0.0.1:8502',wait_until='networkidle')
        page.get_by_text('Comprendre les risques de confidentialité du RAG',exact=True).wait_for(timeout=30000)
        page.get_by_role('button',name='Démarrer la visite guidée').wait_for(timeout=30000)
        page.screenshot(path=str(dest/'overview.png'),full_page=True)
        labels=['02 · RAG interactif','03 · Attack Lab','04 · Differential Privacy','05 · Contrôle d’accès','06 · Comparaison','07 · Résultats','08 · Méthodologie','09 · Présentation']
        for i,label in enumerate(labels):
            page.get_by_text(label,exact=True).click()
            page.wait_for_timeout(1200)
            errors=page.locator('[data-testid="stException"]').count()
            assert errors==0, label
            checks.append({'page':label,'exceptions':errors})
            if i in (0,3,4,7): page.screenshot(path=str(dest/f'page_{i+2}.png'),full_page=True)
        page.set_viewport_size({'width':390,'height':844})
        page.screenshot(path=str(dest/'mobile.png'),full_page=True)
        browser.close()
    Path('reports/results/browser_audit.json').write_text(json.dumps({'status':'passed','pages':checks},indent=2),encoding='utf-8')
    print('Browser audit passed')

if __name__=='__main__': main()
