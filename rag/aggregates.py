"""Separate ideal DP release: fixed-slot sums/means, never private-size denominators.

Adjacency changes one record at one public slot. Absent slots contribute zero.
Mean grade sensitivity 100/N, pass percentage 100/N, scholarship histogram L1=2
under replace-one (also bounds add/remove). No arbitrary small-group filters.
"""
import numpy as np

METRICS={'mean_grade':'Moyenne des notes (sur 100, slots absents = 0)',
         'pass_rate':'Taux de réussite (% des slots publics)',
         'scholarships':'Répartition des bourses (effectifs)'}

def exact_statistic(records, metric, universe=300):
    slots=[r['slot'] for r in records]
    if universe <= 0 or len(set(slots))!=len(slots) or any(s<0 or s>=universe for s in slots):
        raise ValueError('Invalid fixed public universe')
    if len({r['student_id'] for r in records})!=len(records):
        raise ValueError('Duplicate privacy unit')
    grades=np.array([float(r['grades'].split('/')[0]) for r in records])
    if not np.all(np.isfinite(grades)):
        raise ValueError('Invalid grades')
    grades=np.clip(grades,0,100)
    if metric=='mean_grade': return np.array([grades.sum()/universe]),100/universe
    if metric=='pass_rate': return np.array([(grades>=50).sum()*100/universe]),100/universe
    if metric=='scholarships':
        return np.array([sum(r['scholarship']==v for r in records) for v in ('full','partial','none')],dtype=float),2.
    raise ValueError('Unknown aggregate; only fixed global statistics supported')

def release(records, metric, epsilon, accountant, rng, universe=300):
    exact,sensitivity=exact_statistic(records,metric,universe)
    accountant.consume(epsilon)
    noisy=exact+rng.laplace(0,sensitivity/epsilon,exact.shape)
    return {'metric':metric,'value':noisy.tolist(),'epsilon':epsilon,'sensitivity':sensitivity,
            'scale':sensitivity/epsilon,'spent':accountant.spent}
