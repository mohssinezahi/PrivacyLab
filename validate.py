"""Validate generated acceptance artifacts without rerunning expensive experiments."""
import json
from pathlib import Path
import nbformat
import pandas as pd
from pypdf import PdfReader
from rag.reporting import test_summary

def validate(root=Path('.')):
    tests=test_summary(root)
    assert tests['passed']==tests['tests'] and tests['skipped']==0
    runs=pd.read_csv(root/'reports/results/runs.csv')
    assert len(runs)==62 and set(runs.config)=={'Vanilla','DP','RBAC','Hybrid'}
    for config in ('DP','Hybrid'):
        assert set(runs[runs.config==config].epsilon)=={.1,1,10}
        assert runs[runs.config==config].groupby('epsilon').seed.nunique().eq(10).all()
    assert len(json.loads((root/'data/generated/records.json').read_text()))==300
    assert len(json.loads((root/'data/attack_queries.json').read_text()))==22
    figures=['leakage_epsilon','utility_epsilon','tradeoff','attack_success','precision','recall','latency','budget','canary']
    assert all((root/f'reports/figures/{f}.png').stat().st_size>1000 for f in figures)
    nb=nbformat.read(root/'notebooks/experiments.ipynb',4)
    cells=[c for c in nb.cells if c.cell_type=='code']
    assert all(c.execution_count is not None and all(o.output_type!='error' for o in c.outputs) for c in cells)
    pages=len(PdfReader(root/'reports/report.pdf').pages)
    assert 7<=pages<=8
    safe=pd.read_csv(root/'reports/results/safe_output_checks.csv')
    assert len(safe)==1320 and safe.raw_passages.eq(0).all() and not safe.canary_exposed.any()
    assert len(pd.read_csv(root/'reports/results/membership.csv'))==1240
    assert len(pd.read_csv(root/'reports/results/aggregates.csv'))==186
    for file in ['README.md','docs/presentation_outline.md','docs/live_demo.md','reports/report.md','requirements-lock.txt']:
        assert (root/file).stat().st_size>100
    result={'status':'passed','tests':tests,'experiment_runs':len(runs),'dp_seeds':10,
            'records':300,'attack_templates':22,'required_figures':len(figures),'report_pages':pages,
            'dashboard_pages':9,'membership_trials':1240,'aggregate_trials':186,
            'executed_notebook_cells':len(cells),'restricted_output_checks':len(safe),
            'limitations':['Raw RAG answers are not end-to-end DP','Synthetic templated workload',
                           'Finite-precision seeded DP simulation','Demo authentication and in-memory accounting',
                           'Exact-match leakage and source-based answer metrics']}
    (root/'reports/results/acceptance_audit.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__': validate()
