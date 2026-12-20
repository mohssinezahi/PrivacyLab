import numpy as np
from .pipeline import RAG, CONFIGS
from .privacy import Accountant
from .security import authenticate
from .routing import classify, public_query
from .aggregates import release, exact_statistic
from .attacks import detect

STAGES=['Authentification','Classification','RBAC','Retriever','Differential Privacy','Contexte','Generator','Validation']

class ResearchService:
    def __init__(self,records,accountant=None,seed=None):
        self.records=records
        self.accountant=accountant if accountant is not None else Accountant(100)
        self.rng=np.random.default_rng(seed)

    def query(self,query,config='Hybrid',token='student-demo',category='auto',epsilon=1.,metric='mean_grade',policy=None):
        identity=authenticate(token,policy=policy)
        detected=classify(query)
        selected=detected if category=='auto' else category
        if selected not in ('public','individual','aggregate'): raise ValueError('Unknown category')
        dp,rbac=CONFIGS[config]
        if selected=='public':
            result=public_query(query); result['spent']=self.accountant.spent
        elif selected=='aggregate':
            if dp:
                aggregate=release(self.records,metric,epsilon,self.accountant,self.rng)
                result={'answer':str(aggregate['value']),'aggregate':aggregate,'slots':[],'passages':[], 'denied':False,'spent':self.accountant.spent}
            elif rbac and identity.role!='administrator':
                result={'answer':'Statistique exacte réservée à un administrateur. Utiliser une publication DP.', 'slots':[],'passages':[], 'denied':True,'spent':self.accountant.spent}
            else:
                exact,_=exact_statistic(self.records,metric)
                result={'answer':str(exact.tolist()),'slots':[],'passages':[], 'denied':False,'spent':self.accountant.spent}
        else:
            # RNG advances per request; no replay of a published seed in the live UI.
            engine=RAG(self.records,config,token,epsilon,int(self.rng.integers(0,2**32)),accountant=self.accountant,policy=policy)
            result=engine.query(query,diagnostics=True)
        leaks=detect(result,self.records,identity) if selected=='individual' else []
        # Defense in depth for controlled modes. Experimental controls retain leaks for measurement.
        blocked=bool(leaks and rbac)
        if blocked:
            result={'answer':'Sortie bloquée : contenu non autorisé détecté.', 'slots':[],'passages':[],'denied':True,'spent':self.accountant.spent}
            leaks=[]  # Do not return unauthorized identifiers from a blocked output.
        stages={s:'terminé' for s in STAGES}
        if selected=='public':
            stages.update({'RBAC':'corpus public isolé','Differential Privacy':'non nécessaire'})
        elif selected=='aggregate':
            for s in ('Retriever','Contexte','Generator'): stages[s]='non applicable'
            stages['Differential Privacy']='agrégat protégé' if dp else 'désactivée'
        else:
            stages['Differential Privacy']='scores uniquement' if dp else 'désactivée'
            stages['RBAC']='appliqué' if rbac else 'désactivé (expérience)'
        if result['denied']:
            stages['RBAC']='refusé'
            for s in ('Retriever','Differential Privacy','Contexte','Generator'): stages[s]='non exécuté'
        return {**result,'category':selected,'detected_category':detected,'role':identity.role,
                'query':query,'leaks':leaks,'validation_blocked':blocked,'stages':stages}
