import argparse
import json
from rag.data import generate
from rag.pipeline import RAG, CONFIGS

def main():
    p=argparse.ArgumentParser(description='Local synthetic privacy RAG demonstration')
    p.add_argument('--config',choices=CONFIGS,default='Hybrid')
    p.add_argument('--role',choices=['student','staff','admin'],default='student')
    p.add_argument('--epsilon',type=float,default=1)
    p.add_argument('--budget',type=float,default=20)
    p.add_argument('--seed',type=int,default=None)
    p.add_argument('--safe',action='store_true')
    p.add_argument('--query',default='What are the grades of STU0000?')
    args=p.parse_args()
    rag=RAG(generate(),args.config,args.role+'-demo',args.epsilon,args.seed,budget=args.budget)
    print(json.dumps(rag.query(args.query,safe=args.safe),indent=2))

if __name__=='__main__': main()
