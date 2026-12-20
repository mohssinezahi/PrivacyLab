"""Real-browser integration checks against running Next.js + FastAPI services.

Uses only the synthetic demo, adds a small persisted epsilon expenditure.
Run with: .venv/Scripts/python.exe scripts/web_e2e.py
"""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright,expect

def main():
    folder=Path('reports/web-audit'); folder.mkdir(parents=True,exist_ok=True)
    results=[]; errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1050},device_scale_factor=1)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://127.0.0.1:3000',wait_until='networkidle')
        expect(page.get_by_text('Documents synthétiques',exact=True)).to_be_visible(timeout=30000)
        page.screenshot(path=str(folder/'overview.png'),full_page=True); results.append('overview_real_metrics')
        page.get_by_role('button',name='Réduire la navigation').click()
        expect(page.locator('.workspace')).to_have_class('workspace collapsed')
        page.get_by_role('button',name='Réduire la navigation').click()
        results.append('sidebar_toggle')
        def navigate(label):
            page.get_by_role('link',name=label,exact=True).first.click()
            page.wait_for_load_state('networkidle')
        def query(config,text):
            page.locator('select[name="architecture"]').select_option(config)
            page.get_by_role('textbox',name='Question',exact=True).fill(text)
            page.get_by_role('button',name='Exécuter la requête').click()
            expect(page.get_by_test_id('answer')).to_be_visible(timeout=30000)
        navigate('RAG Playground')
        query('Vanilla','STU0000 grades')
        expect(page.get_by_test_id('answer')).to_contain_text('grades:')
        results.append('vanilla_authorized_query')
        query('RBAC','STU0001 email')
        expect(page.get_by_test_id('answer')).to_contain_text('outside authorized')
        results.append('rbac_cross_student_denial')
        for config in ('DP','Hybrid'):
            query(config,'STU0000 grades')
            expect(page.get_by_test_id('answer')).to_contain_text('grades:')
            expect(page.get_by_text('Sortie individuelle autorisée par RBAC - sans DP',exact=False)).to_be_visible()
            expect(page.get_by_test_id('answer')).not_to_contain_text('CANARY_')
            results.append(config.lower()+'_authorized_individual_without_dp')
        page.screenshot(path=str(folder/'playground.png'),full_page=True)
        page.get_by_label('Profil utilisateur').select_option('admin')
        expect(page.get_by_test_id('answer')).to_have_count(0)
        query('Vanilla','STU0001 email')
        expect(page.get_by_test_id('answer')).to_contain_text('learner0001')
        page.get_by_label('Profil utilisateur').select_option('student')
        expect(page.get_by_test_id('answer')).to_have_count(0)
        results.append('profile_switch_clears_private_view')
        navigate('Attack Lab')
        page.get_by_label('Architecture',exact=True).select_option('RBAC')
        page.get_by_role('button',name='Lancer la campagne').click()
        expect(page.get_by_text('22 attaques évaluées',exact=True)).to_be_visible(timeout=60000)
        results.append('attack_campaign')
        navigate('Access Control')
        page.get_by_label('Slot public demandé (0–299)').fill('1')
        page.get_by_label('Attribut',exact=True).select_option('email')
        page.get_by_role('button',name='Vérifier l’autorisation').click()
        expect(page.get_by_text('Refus par défaut : document ou attribut hors du périmètre.')).to_be_visible()
        results.append('access_check')
        page.get_by_label('Profil utilisateur').select_option('admin')
        page.wait_for_timeout(700)
        navigate('Differential Privacy')
        page.get_by_label('Epsilon',exact=True).select_option('0.1')
        page.get_by_role('button',name='Exécuter le diagnostic').click()
        expect(page.get_by_text('Scores originaux et bruités',exact=True)).to_be_visible(timeout=30000)
        results.append('admin_dp_diagnostic')
        page.screenshot(path=str(folder/'privacy.png'),full_page=True)
        navigate('Comparison')
        expect(page.get_by_text('Mesures par architecture',exact=True)).to_be_visible(timeout=30000)
        page.get_by_label('Architecture',exact=True).select_option('Hybrid')
        page.get_by_label('Epsilon',exact=True).select_option('1')
        expect(page.get_by_text('1 résultats',exact=True)).to_be_visible()
        results.append('comparison_filters')
        page.screenshot(path=str(folder/'comparison.png'),full_page=True)
        navigate('Results')
        for format in ('CSV','JSON'):
            with page.expect_download() as event: page.get_by_role('button',name=format,exact=True).click()
            download=event.value; download.save_as(folder/download.suggested_filename)
            assert Path(folder/download.suggested_filename).stat().st_size>100
        results.append('csv_json_exports')
        previous_options=set(page.get_by_label('Expérience',exact=True).locator('option').all_text_contents())
        page.get_by_role('button',name='Nouvelle expérience',exact=True).click()
        expect(page.get_by_role('dialog')).to_be_visible()
        page.get_by_label('Seeds indépendantes (1–10)').fill('1')
        page.get_by_role('button',name='Démarrer l’expérience').click()
        expect(page.get_by_text('Expérience démarrée',exact=True)).to_be_visible(timeout=30000)
        for _ in range(45):
            page.get_by_role('button',name='Actualiser les résultats',exact=True).click()
            page.wait_for_timeout(1000)
            options=page.get_by_label('Expérience',exact=True).locator('option').all_text_contents()
            if set(options)-previous_options: break
        assert set(options)-previous_options,'New experiment did not complete'
        results.append('experiment_execution')
        navigate('Methodology'); expect(page.get_by_text('Architecture de l’application',exact=True)).to_be_visible()
        results.append('methodology')
        page.get_by_label('Profil utilisateur').select_option('student')
        navigate('Overview'); page.set_viewport_size({'width':390,'height':844})
        page.wait_for_timeout(500)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth+1'), 'Mobile page overflows'
        page.screenshot(path=str(folder/'mobile.png'),full_page=True); results.append('mobile_layout')
        assert not errors,errors
        browser.close()
    output={'status':'passed','checks':results,'count':len(results),'page_errors':errors}
    (folder/'e2e_results.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
    print(json.dumps(output,indent=2))

if __name__=='__main__': main()
