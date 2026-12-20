"""SQLite budget ledger and event history; one account per synthetic dataset."""
import json
import math
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from rag.privacy import BudgetExhausted

class Store:
    def __init__(self,path,limit=1000.):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True); self.limit=limit
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS budget (id INTEGER PRIMARY KEY, epsilon REAL NOT NULL, created TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL, created TEXT NOT NULL)')

    def connect(self):
        return sqlite3.connect(self.path,timeout=30)

    @property
    def spent(self):
        with self.connect() as db: return float(db.execute('SELECT COALESCE(SUM(epsilon),0) FROM budget').fetchone()[0])

    def consume(self,epsilon):
        if not math.isfinite(epsilon) or epsilon<=0: raise ValueError('Epsilon invalide')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            total=db.execute('SELECT COALESCE(SUM(epsilon),0) FROM budget').fetchone()[0]
            if total+epsilon>self.limit+1e-12: raise BudgetExhausted('Privacy Budget épuisé ; aucune nouvelle sortie DP.')
            db.execute('INSERT INTO budget(epsilon,created) VALUES (?,?)',(epsilon,self.now()))

    @staticmethod
    def now(): return datetime.now(timezone.utc).isoformat()

    def event(self,kind,payload):
        with self.connect() as db:
            db.execute('INSERT INTO events(kind,payload,created) VALUES (?,?,?)',(kind,json.dumps(payload,ensure_ascii=False),self.now()))

    def events(self,kind=None):
        with self.connect() as db:
            items=db.execute('SELECT id,kind,payload,created FROM events '+('WHERE kind=? ' if kind else '')+'ORDER BY id DESC LIMIT 200',(kind,) if kind else ()).fetchall()
        return [{'id':i,'kind':k,'payload':json.loads(p),'created':t} for i,k,p,t in items]

    def budget(self):
        with self.connect() as db: items=db.execute('SELECT id,epsilon,created FROM budget ORDER BY id').fetchall()
        cumulative=0; history=[]
        for i,e,t in items:
            cumulative+=e; history.append({'query':i,'epsilon':e,'cumulative':cumulative,'created':t})
        return {'spent':cumulative,'limit':self.limit,'remaining':max(0,self.limit-cumulative),'history':history}
