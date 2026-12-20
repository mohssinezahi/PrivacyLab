from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parent)
import streamlit as st
from ui.components import style
from ui.pages import PAGES
from rag.data import generate
from rag.service import ResearchService

st.set_page_config(page_title='PRIVACYLAB · Laboratoire RAG',page_icon='🔐',layout='wide',initial_sidebar_state='expanded')
style()
if 'service' not in st.session_state: st.session_state.service=ResearchService(generate())
with st.sidebar:
    st.markdown('## ◈ PRIVACYLAB')
    st.caption('LABORATOIRE DE RECHERCHE · RAG · DP · RBAC')
    page=st.radio('Explorer le laboratoire',list(PAGES),key='nav',label_visibility='collapsed')
    st.divider()
    account=st.session_state.service.accountant
    st.progress(min(account.spent/account.limit,1),text=f'Privacy Budget : ε {account.spent:g} / {account.limit:g}')
    st.caption('Identités simulées · données fictives. Les expériences sauvegardées utilisent des comptes synthétiques séparés.')
PAGES[page]()
