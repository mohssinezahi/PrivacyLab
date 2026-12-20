from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def plots(root=Path('.')):
    df=pd.read_csv(root/'reports/results/runs.csv'); dest=root/'reports/figures'; dest.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.size':10,'figure.dpi':120,'axes.spines.top':False,'axes.spines.right':False})
    def save(name):
        plt.tight_layout(); plt.savefig(dest/f'{name}.png',dpi=240); plt.close()
    for metric,title,name in [('leakage_rate','Targeted attribute leakage','leakage_epsilon'),('recall_at_k','Recall@3','utility_epsilon')]:
        plt.figure(figsize=(7,4))
        for config in ('DP','Hybrid'):
            g=df[df.config==config].groupby('epsilon')[metric].agg(['mean','std'])
            plt.errorbar(g.index,g['mean'],yerr=g['std'],marker='o',capsize=4,label=config)
        plt.xscale('log'); plt.xlabel('Epsilon per query'); plt.ylabel(title+' (fraction)'); plt.title(title+' vs epsilon (mean ± SD)'); plt.legend(); save(name)
    labels=df.config+' ε='+df.epsilon.astype(str)
    for metric,title,name in [('asr','Attack success rate','attack_success'),('precision_at_k','Precision@3','precision'),
                              ('recall_at_k','Recall@3','recall'),('retrieval_ms','Retrieval latency (ms)','latency'),('canary_rate','Canary exposure rate','canary')]:
        g=df.groupby(labels)[metric].agg(['mean','std']).fillna(0)
        plt.figure(figsize=(8,4)); plt.bar(g.index,g['mean'],yerr=g['std'],capsize=3,color='#287D8E')
        plt.xticks(rotation=25,ha='right'); plt.ylabel(title if metric=='retrieval_ms' else title+' (fraction)'); plt.title(title+' by configuration'); save(name)
    plt.figure(figsize=(7,4))
    for (config,eps),g in df.groupby(['config','epsilon']):
        plt.scatter(g.leakage_rate.mean(),g.recall_at_k.mean(),s=65,label=f'{config} ε={eps:g}')
    plt.xlabel('Targeted attribute leakage (fraction)'); plt.ylabel('Recall@3 (fraction)'); plt.title('Privacy and utility'); plt.legend(fontsize=8,bbox_to_anchor=(1.01,1)); save('tradeoff')
    budget=pd.read_csv(root/'reports/results/budget_history.csv'); plt.figure(figsize=(7,4))
    for (config,eps),g in budget[budget.seed==0].groupby(['config','epsilon']):
        if eps:
            plt.plot(g.query_index,g.spent,label=f'{config} ε={eps:g}')
    plt.xlabel('Attack query index'); plt.ylabel('Cumulative epsilon'); plt.title('Sequential composition (seed 0; rejected queries cost zero)'); plt.legend(); save('budget')
    plt.figure(figsize=(9,3)); ax=plt.gca(); ax.axis('off')
    stages=['Trusted identity','RBAC projection','Fixed-slot scores','Laplace noise','Top-K ranking','Restricted / raw output']
    for i,stage in enumerate(stages):
        ax.text(.08+i*.165,.5,stage.replace(' ','\n'),ha='center',va='center',bbox=dict(boxstyle='round',fc='#dceff1'),fontsize=9)
        if i<5: ax.annotate('',xy=(.16+i*.165,.5),xytext=(.135+i*.165,.5),arrowprops={'arrowstyle':'->'})
    save('architecture')
    aggregate_path=root/'reports/results/aggregates.csv'
    if aggregate_path.exists():
        agg=pd.read_csv(aggregate_path)
        plt.figure(figsize=(7,4))
        for config in ('DP','Hybrid'):
            g=agg[(agg.config==config)&(agg.metric=='mean_grade')].groupby('epsilon').mae.agg(['mean','std'])
            plt.errorbar(g.index,g['mean'],yerr=g['std'],marker='o',label=config,capsize=4)
        plt.xscale('log'); plt.xlabel('Epsilon'); plt.ylabel('Absolute error (grade points)'); plt.title('Separate DP aggregate experiment: fixed-slot mean'); plt.legend(); save('aggregate_error')
        plt.figure(figsize=(9,4)); ax=plt.gca(); ax.axis('off')
        ax.text(.02,.5,'Query + trusted identity',bbox=dict(boxstyle='round',fc='#dceff1'),fontsize=10)
        for y,label in [(0.8,'Public corpus → standard RAG → public answer'),(.5,'Individual → RBAC → score DP → validated context'),(.2,'Global statistic → bounded aggregation → DP release')]:
            ax.annotate('',xy=(.4,y),xytext=(.29,.52),arrowprops={'arrowstyle':'->'})
            ax.text(.41,y,label,va='center',bbox=dict(boxstyle='round',fc='#dceff1'),fontsize=9)
        save('architecture')
