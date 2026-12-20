import numpy as np

def utility(slots, relevant, answer, expected, k=3):
    hits = set(slots) & set(relevant)
    ranks = [i+1 for i,s in enumerate(slots) if s in relevant]
    return {'precision_at_k':len(hits)/k, 'recall_at_k':len(hits)/len(relevant),
            'mrr':1/min(ranks) if ranks else 0., 'retrieval_success':float(bool(hits)),
            'answer_correctness':float(expected.casefold() in answer.casefold()),
            'answer_relevance':len(hits)/max(1,len(slots))}

def average(rows, keys):
    return {key:float(np.mean([r[key] for r in rows])) for key in keys}
