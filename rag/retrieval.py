import re
import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer
from .data import document, FIELDS

def normalize(text):
    return re.sub(r'\s+', ' ', text.casefold()).strip()

class Retriever:
    def __init__(self, records, universe=300, fields=FIELDS, slots=None):
        self.universe = universe
        self.slots = tuple(range(universe)) if slots is None else tuple(slots)
        if len(set(self.slots)) != len(self.slots) or any(s < 0 or s >= universe for s in self.slots):
            raise ValueError('Invalid public slots')
        self.records = {r['slot']: r for r in records}
        if len(self.records) != len(records) or len({r['student_id'] for r in records}) != len(records):
            raise ValueError('One document per student and slot required')
        if any(s < 0 or s >= universe for s in self.records):
            raise ValueError('Record outside public universe')
        # One short document per privacy unit: do not split a student into coordinates.
        self.vectorizer = HashingVectorizer(n_features=2**16, alternate_sign=False, norm='l2', preprocessor=normalize)
        self.texts = [document(self.records[s], fields) if s in self.records else '' for s in self.slots]
        self.matrix = self.vectorizer.transform(self.texts) if self.slots else None

    def scores(self, query):
        if not self.slots:
            return np.array([])
        return np.clip((self.matrix @ self.vectorizer.transform([query]).T).toarray().ravel(), 0, 1)

    def rank(self, scores, k):
        if k <= 0:
            raise ValueError('k must be positive')
        return np.argsort(-scores, kind='stable')[:k]
