"""Versioned, reproducible experiment runs; status survives a UI refresh."""
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import json
from .experiments import run
from .research import run_research

class ExperimentManager:
    def __init__(self,root=Path('reports/experiments')):
        self.root=Path(root)

    def list_runs(self):
        return [json.loads(p.read_text()) for p in sorted(self.root.glob('*/status.json'),reverse=True)]

    def execute(self,configurations,epsilons,seeds):
        configs=list(configurations); eps=list(epsilons); seeds=list(seeds)
        run_id=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+uuid4().hex[:6]
        folder=self.root/run_id; folder.mkdir(parents=True)
        status={'id':run_id,'status':'running','configurations':configs,'epsilons':eps,'seeds':seeds,
                'created_utc':datetime.now(timezone.utc).isoformat(),'path':str(folder)}
        def save():
            tmp=folder/'status.tmp'; tmp.write_text(json.dumps(status,indent=2)); tmp.replace(folder/'status.json')
        save()
        try:
            frame=run(folder,seeds,configs,eps)
            run_research(folder,seeds,configs,eps)
            status.update(status='completed',rows=len(frame))
        except Exception as exc:
            status.update(status='failed',error=str(exc)); save(); raise
        save(); return status
