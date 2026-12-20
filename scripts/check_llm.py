"""Explicit, minimal live provider smoke test. Uses public invented content only."""
from pathlib import Path
import sys
import json
from datetime import datetime, timezone
from time import perf_counter

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from rag.generation import llm_answer, llm_config


def main():
    start=perf_counter()
    result=llm_answer('Quel jour ouvre le laboratoire ?',
                      'Le laboratoire de d\u00e9monstration ouvre lundi.', category='public')
    evidence={'checked_utc':datetime.now(timezone.utc).isoformat(),
              'configured':llm_config()['enabled'],'mode':result['mode'],
              'model':result['model'],'reason':result.get('reason'),
              'elapsed_seconds':round(perf_counter()-start,3),
              'expected_fact_present':'lundi' in result['answer'].lower(),
              'scope':'One live request with invented public context; no private records.',
              'answer':result['answer']}
    path=ROOT/'reports/results/llm_smoke.json'
    path.write_text(json.dumps(evidence,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({k:v for k,v in evidence.items() if k!='answer'},indent=2))
    return 0 if evidence['mode']=='nvidia_llm' and evidence['expected_fact_present'] else 1


if __name__=='__main__': sys.exit(main())
