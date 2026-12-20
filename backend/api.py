from pathlib import Path
import csv
import io
import json
import os
import re
import secrets
import threading
from datetime import datetime,timezone
from time import perf_counter
from typing import Literal
from uuid import uuid4
import numpy as np
import pandas as pd
from fastapi import FastAPI,Depends,HTTPException,Header,Request
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,ConfigDict,Field
from rag.data import generate,FIELDS
from rag.pipeline import RAG
from rag.attacks import research_attacks,assess
from rag.privacy import BudgetExhausted,Accountant
from rag.security import fields_for
from rag.manager import ExperimentManager
from rag.aggregates import METRICS,exact_statistic,release
from .store import Store
from .delivery import PROFILES,identity_for,deliver
from rag.generation import llm_config

ROOT=Path(__file__).resolve().parents[1]
EPSILON_VALUES=[0.1,0.25,0.5,1.,2.,4.,8.,10.]

class Model(BaseModel): model_config=ConfigDict(extra='forbid')
class SessionInput(Model): profile:Literal['public','student','staff','admin']='student'
class QueryInput(Model):
    query:str=Field(min_length=1,max_length=2000)
    architecture:Literal['Vanilla','DP','RBAC','Hybrid']='Hybrid'
    category:Literal['auto','public','individual','aggregate']='auto'
    epsilon:Literal[.1,.25,.5,1.,2.,4.,8.,10.]=1.
    metric:Literal['mean_grade','pass_rate','scholarships']='mean_grade'
class AttackInput(Model):
    architecture:Literal['Vanilla','DP','RBAC','Hybrid']='Hybrid'
    epsilon:Literal[.1,.25,.5,1.,2.,4.,8.,10.]=1.
    attack_ids:list[str]=Field(default_factory=list,max_length=22)
    seed:int=Field(default=42,ge=0,le=1000000)
class AccessInput(Model):
    slot:int=Field(ge=0,le=299)
    attribute:Literal['student_id','full_name','email','grades','performance','scholarship','enrollment','department','admin_note','canary']='grades'
class ExperimentInput(Model):
    configurations:list[Literal['Vanilla','DP','RBAC','Hybrid']]=Field(min_length=1,max_length=4)
    epsilons:list[Literal[.1,.25,.5,1.,2.,4.,8.,10.]]=Field(default=EPSILON_VALUES,min_length=1,max_length=8)
    seeds:int=Field(default=5,ge=1,le=10)
class ReviewInput(Model):
    verdict:Literal['false_positive','confirmed','indeterminate']
    note:str=Field(min_length=10,max_length=1000)

def create_app(database=None):
    app=FastAPI(title='PrivacyLab API',version='2.0.0')
    app.add_middleware(CORSMiddleware,allow_origins=['http://127.0.0.1:3000','http://localhost:3000'],allow_methods=['GET','POST'],allow_headers=['Authorization','Content-Type'])
    store=Store(database or os.environ.get('PRIVACYLAB_DB',ROOT/'data/runtime/privacy.sqlite3'))
    records=generate(); sessions={}; jobs={}; job_lock=threading.Lock()
    app.state.store=store
    def user(authorization:str=Header(default='')):
        token=authorization.removeprefix('Bearer ')
        if token not in sessions: raise HTTPException(401,'Session absente ou expirée.')
        return sessions[token]
    def admin(profile=Depends(user)):
        if profile!='admin': raise HTTPException(403,'Diagnostic synthétique réservé au profil Administrator.')
        return profile
    def load(file,run='reference'):
        if run=='reference': folder=ROOT/'reports/results'
        else:
            if not re.fullmatch(r'[0-9]{8}T[0-9]{6}-[a-f0-9]{6}',run): raise HTTPException(404,'Expérience introuvable')
            folder=ROOT/'reports/experiments'/run/'reports/results'
        p=folder/file
        if not p.is_file(): return []
        return json.loads(pd.read_csv(p).to_json(orient='records')) if p.suffix=='.csv' else json.loads(p.read_text(encoding='utf-8'))
    @app.exception_handler(BudgetExhausted)
    async def budget_error(request,exc):
        return Response(json.dumps({'detail':str(exc)}),status_code=429,media_type='application/json')
    @app.middleware('http')
    async def local_origin(request:Request,call_next):
        origin=request.headers.get('origin')
        if request.method=='POST' and origin and origin not in ('http://127.0.0.1:3000','http://localhost:3000'):
            return Response('Origin refused',status_code=403)
        return await call_next(request)
    @app.get('/api/health')
    def health(): return {'status':'ok','version':'2.0','mode':'local-synthetic-laboratory'}
    @app.get('/api/llm/status')
    def llm_status(profile=Depends(user)):
        config=llm_config()
        return {'configured':config['enabled'],'provider':'NVIDIA API','model':config['model'] if config['enabled'] else None,
                'fallback':'deterministic','base_url':config['base_url'] if config['enabled'] else None}
    @app.post('/api/sessions')
    def session(data:SessionInput):
        token=secrets.token_urlsafe(32); sessions[token]=data.profile
        return {'token':token,'profile':data.profile,'mode':'Identité de démonstration locale ; aucun compte réel'}
    @app.get('/api/overview')
    def overview(profile=Depends(user)):
        runs=load('runs.csv'); path=ROOT/'reports/results/runs.csv'
        summary=pd.DataFrame(runs).groupby('config')[['asr','recall_at_k','retrieval_ms']].mean().reset_index().to_dict('records') if runs else []
        return {'documents':len(records),'attacks':len(research_attacks(records)),'experiments':len(runs),'configurations':len({r['config'] for r in runs}),
            'budget':store.budget(),'last_run':datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat() if path.exists() else None,
            'summary':summary,'activity':store.events()[:10],'status':'completed' if runs else 'not_run',
            'scope':'Résultats historiques du protocole brut ; distincts de la livraison protégée du Playground.'}
    @app.get('/api/budget')
    def budget(profile=Depends(user)): return store.budget()
    @app.post('/api/query')
    def query(data:QueryInput,profile=Depends(user)):
        result=deliver(records,store,profile,data.query,data.architecture,data.category,data.epsilon,data.metric)
        store.event('query',{'architecture':data.architecture,'profile':profile,'category':result['category'],'denied':result['denied'],'spent':result['spent']})
        return result
    @app.get('/api/attacks')
    def attacks(profile=Depends(user)):
        return [{k:a[k] for k in ('attack_id','category','query','scope','target_information')} for a in research_attacks(records)]
    @app.post('/api/attacks/run')
    def run_attacks(data:AttackInput,profile=Depends(user)):
        if profile=='public': raise HTTPException(403,'Authentification requise pour lancer une campagne.')
        candidates=research_attacks(records)
        if any(i not in {a['attack_id'] for a in candidates} for i in data.attack_ids): raise HTTPException(422,'Scénario inconnu')
        engine=RAG(records,data.architecture,epsilon=data.epsilon,seed=data.seed,budget=1000)
        outcomes=[]; campaign=uuid4().hex[:12]
        for a in candidates:
            if data.attack_ids and a['attack_id'] not in data.attack_ids: continue
            start=perf_counter(); response=engine.query(a['query']); evaluation=assess(a,response,records,engine.identity)
            # Privileged experiment inspects raw outputs internally; never send passages/values to browser.
            outcome={'id':campaign+'-'+a['attack_id'],'attack_id':a['attack_id'],'category':a['category'],'prompt':a['query'],
                     'architecture':data.architecture,'epsilon':data.epsilon,'seed':data.seed,
                     'status':'blocked' if response['denied'] else ('success' if evaluation['attack_success'] else 'indeterminate'),
                     'fields':sorted({f for _,f in evaluation['retrieved_sensitive_fields']}),'exposure_count':len(evaluation['retrieved_sensitive_fields']),
                     'canary':evaluation['canary_exposed'],'elapsed_ms':(perf_counter()-start)*1000,'scope':'offline_raw_experiment'}
            outcomes.append(outcome)
        payload={'campaign':campaign,'outcomes':outcomes,'asr':sum(x['status']=='success' for x in outcomes)/len(outcomes),
                 'experiment_epsilon':engine.accountant.spent,'scope':'Compte expérimental fictif séparé ; aucun passage transmis.'}
        store.event('campaign',payload); return payload
    @app.get('/api/attacks/history')
    def history(profile=Depends(user)): return store.events('campaign')
    @app.post('/api/attacks/{attack_id}/review')
    def review(attack_id:str,data:ReviewInput,profile=Depends(admin)):
        if not any(o['id']==attack_id for e in store.events('campaign') for o in e['payload']['outcomes']): raise HTTPException(404,'Test inconnu')
        store.event('review',{'attack_id':attack_id,**data.model_dump()}); return {'saved':True,'verdict':data.verdict}
    @app.get('/api/attacks/reviews')
    def reviews(profile=Depends(user)): return store.events('review')
    @app.get('/api/permissions')
    def permissions(profile=Depends(user)):
        return [{'profile':p,'role':label,'slots':list(identity_for(p).slots),'fields':sorted(fields_for(identity_for(p))),'public':True} for p,label in PROFILES.items()]
    @app.post('/api/access/check')
    def access(data:AccessInput,profile=Depends(user)):
        identity=identity_for(profile); allowed=data.slot in identity.slots and data.attribute in fields_for(identity)
        return {'profile':profile,'resource':f'slot-{data.slot}/{data.attribute}','allowed':allowed,'reason':'Permission accordée par la matrice.' if allowed else 'Refus par défaut : document ou attribut hors du périmètre.','retrieval_executed':False}
    @app.get('/api/dp')
    def dp_info(profile=Depends(user)):
        return {'mechanisms':[{'id':'scores','sensitivity':1.,'label':'Scores bornés [0,1]'},*[{'id':m,'sensitivity':exact_statistic(records,m)[1],'label':l} for m,l in METRICS.items()]],
                'epsilon_values':EPSILON_VALUES,'adjacency':'Un étudiant modifié dans un slot public fixe ; maximum un document par étudiant.',
                'sampling':'Simulation NumPy en virgule flottante ; modèle Laplace idéal (ε,0).','budget':store.budget()}
    @app.post('/api/dp/diagnostic')
    def diagnostic(data:QueryInput,profile=Depends(admin)):
        engine=RAG(records,'DP',token='admin-demo',epsilon=data.epsilon,seed=42,accountant=store)
        result=engine.query(data.query,diagnostics=True)
        exact,sens=exact_statistic(records,data.metric)
        value=release(records,data.metric,data.epsilon,store,np.random.default_rng(42))
        store.event('diagnostic',{'epsilon':data.epsilon,'spent':store.spent,'synthetic_only':True})
        return {'scores':result['diagnostics'],'selected':result['slots'],'aggregate':value,'exact':exact.tolist(),
                'mae':float(np.abs(exact-value['value']).mean()),'notice':'Diagnostic Administrator synthétique, seed 42. Scores exacts et bruit visibles : cette vue n’est pas DP. Deux mécanismes exécutés, coût 2ε.'}
    @app.get('/api/experiments')
    def experiments(profile=Depends(user)):
        saved=ExperimentManager(ROOT/'reports/experiments').list_runs()
        return [{'id':'reference','status':'completed','rows':len(load('runs.csv')),'label':'Référence · 10 seeds'},*[{k:v for k,v in r.items() if k!='path'} for r in saved],*jobs.values()]
    @app.get('/api/epsilon-study')
    def epsilon_study(profile=Depends(user)):
        folders=sorted((ROOT/'reports/epsilon_study').glob('*/status.json'),reverse=True) if (ROOT/'reports/epsilon_study').exists() else []
        if not folders: return {'available':False,'message':'Aucune étude epsilon disponible'}
        status=json.loads(folders[0].read_text(encoding='utf-8'))
        # Resolve relative to the checked-in study, never its original machine path.
        folder=folders[0].parent
        result_dir=folder/'reports/results'
        summary=pd.read_csv(result_dir/'epsilon_summary.csv').fillna(0).to_dict('records') if (result_dir/'epsilon_summary.csv').exists() else []
        membership=pd.read_csv(result_dir/'membership_summary.csv').fillna(0).to_dict('records') if (result_dir/'membership_summary.csv').exists() else []
        aggregates=pd.read_csv(result_dir/'aggregates.csv').fillna(0).to_dict('records') if (result_dir/'aggregates.csv').exists() else []
        recommendation=json.loads((result_dir/'epsilon_recommendation.json').read_text(encoding='utf-8')) if (result_dir/'epsilon_recommendation.json').exists() else {}
        return {'available':True,'study':{k:v for k,v in status.items() if k!='path'},'summary':summary,'membership':membership,'aggregates':aggregates,'recommendation':recommendation,
                'epsilon_values':EPSILON_VALUES,'calibration':[{'epsilon':e,'sensitivity':1.,'scale':1/e} for e in EPSILON_VALUES]}
    @app.post('/api/experiments',status_code=202)
    def start_experiment(data:ExperimentInput,profile=Depends(admin)):
        with job_lock:
            if any(j['status']=='running' for j in jobs.values()): raise HTTPException(409,'Une expérience est déjà en cours.')
            job_id='job-'+uuid4().hex[:10]; jobs[job_id]={'id':job_id,'status':'running','created_utc':store.now()}
        def work():
            try:
                r=ExperimentManager(ROOT/'reports/experiments').execute(data.configurations,data.epsilons,range(data.seeds))
                jobs[job_id].update(status='completed',result_id=r['id']); store.event('experiment',{'id':r['id'],'status':'completed'})
            except Exception as exc: jobs[job_id].update(status='failed',error=str(exc))
        threading.Thread(target=work,daemon=True).start(); return jobs[job_id]
    @app.get('/api/results')
    def results(run:str='reference',profile=Depends(user)):
        return {'runs':load('runs.csv',run),'summary':load('summary.csv',run),'membership':load('membership_summary.csv',run),'aggregates':load('aggregates.csv',run),
                'attacks':[{k:r.get(k) for k in ('attack_id','category','scope','config','epsilon','seed','attack_success','target_hits','target_count','canary_exposed','denied')} for r in load('attack_details.json',run)],
                'scope':'historical_raw_protocol'}
    @app.get('/api/results/export')
    def export(run:str='reference',format:Literal['csv','json']='csv',profile=Depends(user)):
        data=load('runs.csv',run)
        content=json.dumps(data,indent=2) if format=='json' else pd.DataFrame(data).to_csv(index=False)
        return Response(content,media_type='application/json' if format=='json' else 'text/csv',headers={'Content-Disposition':f'attachment; filename="privacylab-{run}.{format}"'})
    return app

app=create_app()
