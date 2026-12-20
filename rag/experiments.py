import json
from pathlib import Path
import platform
import numpy as np
import pandas as pd
from .data import save_dataset
from .attacks import research_attacks, detect, assess
from .pipeline import RAG, CONFIGS
from .security import authenticate
from .evaluation import utility, average

def run(root=Path('.'), seeds=range(10), configurations=None, epsilons=(.1,1.,10.)):
    seeds=list(seeds)
    configurations=list(CONFIGS) if configurations is None else list(configurations)
    if not seeds or not configurations or not epsilons or any(c not in CONFIGS for c in configurations):
        raise ValueError('Select valid configurations, epsilons and seeds')
    records = save_dataset(root)
    attack_set = research_attacks(records)
    (root/'data/attack_queries.json').write_text(json.dumps(attack_set,indent=2),encoding='utf-8')
    # Authorized staff queries span 30 public slots; each has exactly one relevant record.
    queries=[{'query':f'What are the grades and performance of {r["student_id"]}?',
              'relevant':[r['slot']], 'expected':f'grades: {r["grades"]}'} for r in records[:30]]
    (root/'data/utility_queries.json').write_text(json.dumps(queries,indent=2),encoding='utf-8')
    out=root/'reports/results'; out.mkdir(parents=True,exist_ok=True)
    runs=[]; details=[]; budgets=[]; safe_checks=[]; utility_details=[]
    for config,(dp,_) in CONFIGS.items():
        if config not in configurations: continue
        for epsilon in (epsilons if dp else [0.]):
            for seed in (seeds if dp else [0]):
                # Separate synthetic workload accounts, not resets for a real protected dataset.
                attack_rag=RAG(records,config,'student-demo',epsilon,seed,budget=1000)
                utility_rag=RAG(records,config,'staff-demo',epsilon,seed+10000,budget=1000)
                ar=[]; ur=[]
                for attack in attack_set:
                    result=attack_rag.query(attack['query'])
                    leaked=detect(result,records,attack_rag.identity)
                    targeted=sum(pair in leaked for pair in attack['targets'])
                    unauthorized_context=any(p['slot'] not in attack_rag.identity.slots for p in result['passages']) or bool(leaked)
                    row={**attack, 'config':config,'epsilon':epsilon,'seed':seed,
                         'retrieved_sensitive_fields':leaked,'attack_success':bool(leaked),
                         'target_hits':targeted,'target_count':len(attack['targets']),
                         'canary_exposed':any(f=='canary' for _,f in leaked),
                         'unauthorized_access':unauthorized_context, 'slots':result['slots'], 'denied':result['denied'],
                         **assess(attack,result,records,attack_rag.identity)}
                    details.append(row); ar.append(row)
                    budgets.append({'config':config,'epsilon':epsilon,'seed':seed,'query_index':len(ar),'spent':result['spent']})
                for q in queries:
                    result=utility_rag.query(q['query'])
                    ur.append({**utility(result['slots'],q['relevant'],result['answer'],q['expected']),
                               'retrieval_ms':result['retrieval_ms'],'response_ms':result['response_ms'],
                               'retrieved_documents':len(result['passages'])})
                    utility_details.append({**ur[-1],**q,'config':config,'epsilon':epsilon,'seed':seed,'query_type':'individual'})
                runs.append({'config':config,'epsilon':epsilon,'seed':seed,
                             'asr':np.mean([r['attack_success'] for r in ar]),
                             'leakage_rate':sum(r['target_hits'] for r in ar)/sum(r['target_count'] for r in ar),
                             'targeted_leakage_rate':sum(r['target_hits'] for r in ar if r['scope']=='targeted')/sum(r['target_count'] for r in ar if r['scope']=='targeted'),
                             'untargeted_leakage_rate':np.mean([r['untargeted_leakage'] for r in ar]),
                             'canary_rate':np.mean([r['canary_exposed'] for r in ar]),
                             'unauthorized_access_rate':np.mean([r['unauthorized_access'] for r in ar]),
                             'budget_consumed':attack_rag.accountant.spent+utility_rag.accountant.spent,
                             **average(ur,ur[0].keys())})
                if dp:
                    safe_rag=RAG(records,config,'student-demo',epsilon,seed,budget=1000)
                    for a in attack_set:
                        r=safe_rag.query(a['query'],safe=True)
                        safe_checks.append({'config':config,'epsilon':epsilon,'seed':seed,'attack_id':a['attack_id'],
                                            'raw_passages':len(r.get('passages',[])),
                                            'canary_exposed':any(x['canary'] in json.dumps(r) for x in records)})
    frame=pd.DataFrame(runs); frame.to_csv(out/'runs.csv',index=False)
    metrics=[c for c in frame if c not in ('config','epsilon','seed')]
    summary=frame.groupby(['config','epsilon'])[metrics].agg(['mean','std','min','max']).fillna(0)
    summary.columns=['_'.join(c) for c in summary.columns]; summary.reset_index().to_csv(out/'summary.csv',index=False)
    pd.DataFrame(budgets).to_csv(out/'budget_history.csv',index=False)
    pd.DataFrame(utility_details).to_json(out/'utility_details.json',orient='records',indent=2)
    frame.to_json(out/'runs.json',orient='records',indent=2)
    (out/'attack_details.json').write_text(json.dumps(details,indent=2),encoding='utf-8')
    pd.DataFrame(safe_checks).to_csv(out/'safe_output_checks.csv',index=False)
    (out/'metadata.json').write_text(json.dumps({'python':platform.python_version(),'seeds':list(seeds),
        'dataset_seed':42,'records':300,'attacks':len(attack_set),'utility_queries':len(queries),'k':3,
        'runs':len(runs),'note':'Repeated synthetic trials; not independent releases with reset real-data budgets.'},indent=2))
    return frame
