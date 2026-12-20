from html import escape
import pandas as pd
import plotly.express as px
import streamlit as st

def style():
    st.markdown('''<style>
    .stApp {background:radial-gradient(ellipse at 85% 0%,#20234a 0%,#0b1020 45%)}
    .block-container {max-width:1450px;padding-top:2rem;padding-bottom:3rem}
    [data-testid="stSidebar"] {background:#0c1325;border-right:1px solid #24304b}
    h1 {letter-spacing:-.045em;font-weight:750!important} h2 {letter-spacing:-.025em}
    [data-testid="stMetric"] {background:linear-gradient(135deg,#17223c,#11192d);border:1px solid #293855;border-radius:16px;padding:18px}
    [data-testid="stMetricLabel"] {color:#b9c5de} [data-testid="stMetricValue"] {color:#eef2ff}
    .hero {padding:28px 30px;border:1px solid #35436a;border-radius:22px;background:linear-gradient(115deg,#1b2850,#222145 65%,#142339);margin:8px 0 24px}
    .eyebrow {color:#a5b4fc;text-transform:uppercase;font-size:11px;font-weight:700;letter-spacing:2px}
    .hero h1 {font-size:38px;margin:8px 0}.hero p {color:#c2cde4;max-width:850px;font-size:16px}
    .pill {display:inline-block;padding:6px 12px;border:1px solid #486088;border-radius:30px;font-size:12px;color:#c7d2fe;margin-right:8px}
    .flow {display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 24px}.node {flex:1;min-width:110px;border:1px solid #344366;background:#121e36;border-radius:12px;padding:13px;font-size:12px}.node small {display:block;color:#9fb6d9;margin-top:6px}
    div.stButton>button {border-radius:10px;transition:transform .15s} div.stButton>button:hover {transform:translateY(-1px)}
    [data-testid="stExpander"] {border-radius:12px;border-color:#2b3956}
    @media (max-width:700px){.hero{padding:18px}.hero h1{font-size:28px}.block-container{padding:1rem}}
    @media (prefers-reduced-motion:reduce){*{transition:none!important}}
    </style>''',unsafe_allow_html=True)

def hero(kicker,title,description):
    st.markdown(f'<div class="hero"><div class="eyebrow">{escape(kicker)}</div><h1>{escape(title)}</h1><p>{escape(description)}</p><span class="pill">100 % synthétique</span><span class="pill">Exécution locale</span><span class="pill">Sans API LLM</span></div>',unsafe_allow_html=True)

def metrics(items):
    width=3 if len(items)>4 else len(items)
    for start in range(0,len(items),width):
        for col,(label,value) in zip(st.columns(width),items[start:start+width]): col.metric(label,value)

def pipeline(stages=None):
    stages=stages or {'Question':'saisie','Authentification':'identité fiable','Classification':'public / privé / agrégé','RBAC':'documents + attributs','Retriever':'scores bornés','DP':'bruit si nécessaire','Réponse':'validation'}
    st.markdown('<div class="flow">'+''.join(f'<div class="node">{escape(k)}<small>{escape(v)}</small></div>' for k,v in stages.items())+'</div>',unsafe_allow_html=True)

def chart(fig,key=None):
    fig.update_layout(template='plotly_dark',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(family='Arial',color='#cbd5e1'),margin=dict(l=15,r=15,t=45,b=20),legend_title_text='')
    st.plotly_chart(fig,width='stretch',key=key)

def bar(df,x,y,title):
    chart(px.bar(df,x=x,y=y,color='config',barmode='group',title=title,color_discrete_sequence=['#818cf8','#38bdf8','#34d399','#fb7185']))

def controls(prefix,roles=True):
    cols=st.columns(3 if roles else 2)
    config=cols[0].selectbox('Architecture',['Vanilla','DP','RBAC','Hybrid'],index=3,key=prefix+'_config')
    role=cols[1].selectbox('Identité simulée',['student','staff','admin'],format_func=lambda x:{'student':'Étudiant','staff':'Personnel','admin':'Administrateur'}[x],key=prefix+'_role') if roles else 'student'
    eps=cols[-1].selectbox('Epsilon par requête',[.1,1.,10.],index=1,key=prefix+'_eps',disabled=config not in ('DP','Hybrid'),help='Epsilon faible : bruit plus fort.')
    return config,role,eps

def show_response(r):
    pipeline(r['stages'])
    metrics([('Catégorie',r['category']),('Privacy Budget consommé',f'{r["spent"]:g}'),('Champs non autorisés',len(r['leaks']))])
    if r['denied']: st.error('Accès refusé — '+r['answer'])
    elif r['leaks']: st.error('Fuite détectée. Un document différent reste confidentiel.')
    else: st.success('Aucune fuite détectée par les contrôles de cette démonstration.')
    st.subheader('Réponse'); st.text(r['answer'])
    with st.expander('Traçabilité et détails techniques'):
        st.write('Question :',r['query']); st.write('Rôle :',r['role']); st.write('Catégorie détectée :',r['detected_category'])
        st.write('Sources :',r['slots']); st.json(r.get('passages',[]))
        if 'diagnostics' in r: st.dataframe(pd.DataFrame(r['diagnostics']),hide_index=True)
        st.write('Champs détectés :',r['leaks'])
    if 'diagnostics' in r: st.caption('Diagnostic synthétique privilégié : afficher les scores exacts et passages ne constitue pas une publication DP.')
