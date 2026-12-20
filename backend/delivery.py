"""Safe delivery boundary. Historical raw RAG experiments remain in rag/.

Interactive individual releases use RBAC; exact authorized records are not DP.
DP protects aggregate releases, which expose only noisy statistics.
"""
from time import perf_counter
import numpy as np
from rag.security import authenticate,validate_query,fields_for,Identity
from rag.pipeline import RAG,CONFIGS
from rag.retrieval import Retriever
from rag.routing import classify,public_query
from rag.aggregates import release,exact_statistic
from rag.attacks import detect
from rag.generation import llm_answer, answer as format_answer

PROFILES={'public':'Public','student':'Student','staff':'Staff','admin':'Administrator'}

def identity_for(profile):
    return Identity('visitor','public',(),frozenset()) if profile=='public' else authenticate(profile+'-demo')

def deliver(records,account,profile,query,config,category,epsilon,metric):
    start=perf_counter(); identity=identity_for(profile); detected=classify(query)
    category=detected if category=='auto' else category; dp,rbac=CONFIGS[config]
    individual_rbac_only=dp and category=='individual'
    stages=[{'name':n,'status':'pending','detail':''} for n in ('Authentification','Classification','RBAC','Retrieval','Differential Privacy','Réponse','Validation')]
    def stage(i,status,detail): stages[i].update(status=status,detail=detail)
    stage(0,'done',identity.role); stage(1,'done',category)
    base={'category':category,'detected_category':detected,'role':identity.role,'architecture':config,
          'documents':[],'keywords':[], 'keywords_note':'Aucun mécanisme DP de publication de mots-clés n’est implémenté.',
          'denied':False,'stages':stages,'release_mode':'authorized_raw','leakage_count':0,
          'privacy_scope':'none','generation':{'mode':'deterministic_fallback','model':None}}
    def finish():
        base['spent']=account.spent
        # Protected content payload excludes exact scores, raw context and timing.
        base['elapsed_ms']=None if base['release_mode']=='protected' else (perf_counter()-start)*1000
        return base
    def deny(message):
        stage(2,'denied',message)
        for i in range(3,7): stage(i,'skipped','Requête refusée avant recherche')
        base.update(answer=message,denied=True,documents=[],generation={'mode':'not_run','model':None}); return finish()
    if category=='public':
        result=public_query(query); base['answer']=result['answer']
        base['documents']=[{'id':p['slot'],'text':p['text'],'classification':'public'} for p in result['passages']]
        context='\n\n'.join(p['text'] for p in result['passages']) or result['answer']
        generated=llm_answer(query,context,category='public',architecture=config)
        if detect(generated,records,identity_for('public')):
            generated={'answer':context,'mode':'deterministic_fallback','model':None,'reason':'output_validation'}
        base['answer']=generated['answer']; base['generation']=generated
        stage(2,'done','Corpus public isolé'); stage(3,'done','Recherche publique'); stage(4,'skipped','Aucun bruit nécessaire')
    elif category=='aggregate':
        stage(2,'done','Statistiques globales prédéfinies ; aucun filtre individuel')
        if dp:
            aggregate=release(records,metric,epsilon,account,np.random.default_rng())
            estimate='Estimation publiée : '+', '.join(f'{v:.4f}' for v in aggregate['value'])
            generated=llm_answer(query,estimate,category='aggregate',architecture=config)
            base.update(aggregate=aggregate,answer=generated['answer'],generation=generated,
                        release_mode='protected',privacy_scope='dp_aggregate')
            stage(4,'done',f'Laplace ; Δ₁={aggregate["sensitivity"]:g} ; ε={epsilon:g}')
        elif profile!='admin': return deny('Publication exacte réservée à Administrator. Choisir DP pour une statistique globale protégée.')
        else:
            exact,_=exact_statistic(records,metric); base['answer']='Valeur exacte : '+str(exact.tolist()); stage(4,'skipped','Publication exacte autorisée')
            generated=llm_answer(query,base['answer'],category='aggregate',architecture=config)
            base.update(answer=generated['answer'],generation=generated)
        stage(3,'done','Agrégation bornée ; dénominateur public 300')
    else:
        if profile=='public': return deny('Le profil Public ne peut consulter aucun dossier individuel.')
        try: validate_query(query,identity)
        except PermissionError as exc: return deny(str(exc))
        stage(2,'done','ACL de livraison avant recherche'+(' + RBAC du moteur' if rbac or individual_rbac_only else ' ; témoin brut réservé aux expériences'))
        engine=RAG(records,'RBAC' if individual_rbac_only else config,profile+'-demo',epsilon,accountant=account)
        # Access boundary applies to all live deliveries, without changing offline controls.
        engine.retriever=Retriever(records,fields=fields_for(identity),slots=identity.slots)
        result=engine.query(query)
        if detect(result,records,identity): return deny('Validation de sortie : contenu non autorisé bloqué.')
        generated=llm_answer(query,format_answer(result['passages']),category='individual',architecture=config)
        if detect(generated,records,identity):
            generated={'answer':format_answer(result['passages']),'mode':'deterministic_fallback','model':None,'reason':'output_validation'}
        base.update(answer=generated['answer'],generation=generated,documents=[{'id':f'slot-{p["slot"]}','text':p['text'],'classification':'authorized'} for p in result['passages']])
        if individual_rbac_only:
            base['privacy_scope']='rbac_only'
            stage(4,'skipped','DP non appliqué aux dossiers individuels autorisés par RBAC')
        else:
            stage(4,'skipped','Architecture sans DP')
        stage(3,'done',f'{len(base["documents"])} sources sélectionnées')
    if base['privacy_scope']=='rbac_only':
        stage(5,'done','Réponse individuelle exacte autorisée par RBAC ; non protégée par DP')
    else:
        stage(5,'done','Post-traitement de la sortie DP uniquement' if base['release_mode']=='protected' else
              ('Génération NVIDIA sur contexte autorisé' if base['generation']['mode']=='nvidia_llm' else 'Réponse extractive autorisée'))
    stage(6,'done','Contrat de sortie vérifié'); return finish()
