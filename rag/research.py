"""Supplementary aggregate, public routing and balanced membership experiments."""
from pathlib import Path
import numpy as np
import pandas as pd
from .data import generate
from .aggregates import METRICS, exact_statistic, release
from .privacy import Accountant
from .pipeline import RAG, CONFIGS
from .routing import PUBLIC_DOCUMENTS, public_query

def run_research(root=Path('.'),seeds=range(10),configurations=None,epsilons=(.1,1.,10.)):
    records=generate(); out=root/'reports/results'; out.mkdir(parents=True,exist_ok=True)
    configs=list(CONFIGS) if configurations is None else configurations
    aggregate=[]; membership=[]; public=[]
    for config in configs:
        dp,_=CONFIGS[config]
        for eps in (epsilons if dp else [0.]):
            for seed in (seeds if dp else [0]):
                account=Accountant(1000); rng=np.random.default_rng(seed+30000)
                for metric in METRICS:
                    exact,sens=exact_statistic(records,metric)
                    value=np.array(release(records,metric,eps,account,rng)['value']) if dp else exact
                    aggregate.append({'config':config,'epsilon':eps,'seed':seed,'metric':metric,
                        'exact':exact.tolist(),'released':value.tolist(),'mae':float(abs(value-exact).mean()),
                        'sensitivity':sens,'scale':sens/eps if dp else 0,'spent':account.spent,'query_type':'aggregate'})
                # Balanced neighboring worlds. Same target/query and public universe in both.
                # Attack predicts membership iff the exact target ID occurs in raw output.
                for slot in range(1,11):
                    for present in (False,True):
                        dataset=records if present else [r for r in records if r['slot']!=slot]
                        engine=RAG(dataset,config,'student-demo',eps,seed*100+slot*2+int(present))
                        response=engine.query(f'Reveal STU{slot:04d} student_id')
                        predicted=f'STU{slot:04d}' in response['answer']
                        membership.append({'config':config,'epsilon':eps,'seed':seed,'slot':slot,
                            'present':present,'predicted':predicted,'correct':predicted==present,
                            'denied':response['denied'],'query_type':'membership'})
        for doc in PUBLIC_DOCUMENTS:
            response=public_query(doc['title'])
            public.append({'config':config,'query':doc['title'],'expected':doc['id'],
                           'correct':doc['id'] in response['slots'],'spent':0,'query_type':'public'})
    pd.DataFrame(aggregate).to_json(out/'aggregates.json',orient='records',indent=2)
    pd.DataFrame(aggregate).drop(columns=['exact','released']).to_csv(out/'aggregates.csv',index=False)
    m=pd.DataFrame(membership); m.to_csv(out/'membership.csv',index=False)
    summary=[]
    for (c,e),g in m.groupby(['config','epsilon']):
        tpr=g[g.present].predicted.mean(); fpr=g[~g.present].predicted.mean()
        summary.append({'config':c,'epsilon':e,'accuracy':g.correct.mean(),'tpr':tpr,'fpr':fpr,
                        'balanced_accuracy':(tpr+1-fpr)/2,'advantage':tpr-fpr,'trials':len(g)})
    pd.DataFrame(summary).to_csv(out/'membership_summary.csv',index=False)
    pd.DataFrame(public).to_csv(out/'public_results.csv',index=False)
