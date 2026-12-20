from time import perf_counter
import numpy as np
from .security import authenticate, fields_for, validate_query
from .data import FIELDS
from .retrieval import Retriever
from .privacy import Accountant, laplace
from .generation import answer

CONFIGS = {'Vanilla': (False,False), 'DP': (True,False), 'RBAC': (False,True), 'Hybrid': (True,True)}

class RAG:
    def __init__(self, records, config='Hybrid', token='student-demo', epsilon=1., seed=None,
                 universe=300, budget=1000., accountant=None, policy=None):
        self.dp, self.rbac = CONFIGS[config]
        self.identity = authenticate(token, universe, policy=policy)
        self.epsilon = epsilon
        if self.dp and (not np.isfinite(epsilon) or epsilon <= 0):
            raise ValueError('Invalid epsilon')
        self.rng = np.random.default_rng(seed)
        self.accountant = accountant if accountant is not None else Accountant(budget)
        self.retriever = Retriever(records, universe, fields_for(self.identity) if self.rbac else FIELDS,
                                   self.identity.slots if self.rbac else None)

    def query(self, query, k=3, safe=False, diagnostics=False):
        if safe and diagnostics:
            raise ValueError('Synthetic diagnostics cannot accompany a protected release')
        if k <= 0 or not isinstance(query,str):
            raise ValueError('Invalid query or k')
        if safe and not self.dp:
            raise ValueError('Restricted DP output requires DP enabled')
        start = perf_counter()
        if self.rbac:
            try:
                validate_query(query, self.identity)
            except PermissionError as exc:
                return {'answer':str(exc),'slots':[], 'passages':[], 'denied':True,
                        'retrieval_ms':0.,'response_ms':(perf_counter()-start)*1000,'spent':self.accountant.spent}
        scores = self.retriever.scores(query)
        original = scores.copy()
        if self.dp:
            self.accountant.consume(self.epsilon)
            scores = laplace(scores, self.epsilon, self.rng)
        indices = self.retriever.rank(scores,k)
        slots = [self.retriever.slots[i] for i in indices]
        if safe:
            # Never dereference confidential documents or disclose presence/latency here.
            return {'slots':slots,'noisy_scores':[float(scores[i]) for i in indices], 'spent':self.accountant.spent}
        retrieval_ms = (perf_counter()-start)*1000
        passages = [{'slot':self.retriever.slots[i], 'text':self.retriever.texts[i]} for i in indices if self.retriever.texts[i]]
        result = {'answer':answer(passages), 'slots':slots, 'passages':passages, 'denied':False,
                'retrieval_ms':retrieval_ms,'response_ms':(perf_counter()-start)*1000,'spent':self.accountant.spent}
        if diagnostics:
            result['diagnostics'] = {'slot':list(self.retriever.slots), 'original':original.tolist(),
                'noise':(scores-original).tolist(), 'perturbed':scores.tolist(),
                'original_rank':(np.argsort(np.argsort(-original,kind='stable'),kind='stable')+1).tolist(),
                'noisy_rank':(np.argsort(np.argsort(-scores,kind='stable'),kind='stable')+1).tolist()}
        return result
