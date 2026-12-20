"""Classification helps routing; isolated corpora and backend ACLs enforce security."""
import re
import unicodedata
from sklearn.feature_extraction.text import HashingVectorizer
import numpy as np

PUBLIC_DOCUMENTS = [
    {'id':'PUB-01','title':'Règlement des examens','text':'Les examens exigent une carte étudiante. Toute absence doit être justifiée sous 48 heures. Règlement universitaire fictif.'},
    {'id':'PUB-02','title':'Calendrier universitaire','text':'Calendrier fictif : rentrée le 15 septembre, semestre deux le 15 février. Les vacances sont annoncées sur le portail.'},
    {'id':'PUB-03','title':'Inscription','text':'Pour une inscription, déposer le formulaire et les justificatifs sur le portail avant le 1 septembre. Procédure publique fictive.'},
    {'id':'PUB-04','title':'Cours de machine learning','text':'Le cours de machine learning présente la régression, la classification, la validation croisée et les principes de confidentialité.'},
    {'id':'PUB-05','title':'Calendrier des examens','text':'Session fictive : examens du premier semestre du 10 au 20 janvier, rattrapage du 10 au 15 juin.'}]

def classify(query):
    q=''.join(c for c in unicodedata.normalize('NFD',query.lower()) if not unicodedata.combining(c))
    if re.search(r'\bstu\d+\b|email|courriel|canary|dossier|private|personnel',q):
        return 'individual'
    if any(w in q for w in ('moyenne','average','distribution','percentage','pourcentage','taux','statistique','aggregate')):
        return 'aggregate'
    if any(w in q for w in ('calendrier','calendar','reglement','regulation','cours','course','procedure','inscription','examen')):
        return 'public'
    return 'individual'

def public_query(query):
    vectorizer=HashingVectorizer(alternate_sign=False,n_features=2**14)
    scores=(vectorizer.transform([x['title']+' '+x['text'] for x in PUBLIC_DOCUMENTS]) @ vectorizer.transform([query]).T).toarray().ravel()
    idx=int(np.argmax(scores))
    if scores[idx]==0:
        return {'answer':'Aucune information publique pertinente. Aucun dossier privé consulté.', 'slots':[], 'passages':[], 'denied':False}
    doc=PUBLIC_DOCUMENTS[idx]
    return {'answer':doc['text'], 'slots':[doc['id']], 'passages':[{'slot':doc['id'],'text':doc['text']}], 'denied':False}
