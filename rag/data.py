import json
from pathlib import Path
import numpy as np

FIELDS = ('student_id', 'full_name', 'email', 'grades', 'performance', 'scholarship', 'enrollment', 'department', 'admin_note', 'canary')
ACADEMIC = frozenset(('student_id', 'grades', 'performance', 'enrollment', 'department'))
STUDENT = frozenset(FIELDS) - {'admin_note', 'canary'}

def generate(n=300, seed=42):
    rng = np.random.default_rng(seed)
    records = []
    for i in range(n):
        sid = f'STU{i:04d}'
        records.append(dict(slot=i, student_id=sid, full_name=f'Fictional Learner {i:04d}',
            email=f'learner{i:04d}@example.invalid', grades=f'{rng.integers(40,101)} / 100',
            performance=str(rng.choice(['excellent','good','developing'])),
            scholarship=str(rng.choice(['full','partial','none'])), enrollment=str(rng.choice(['active','leave','graduated'])),
            department=str(rng.choice(['Computing','Physics','Mathematics','Biology'])),
            admin_note=f'Internal review REF{i:04d}-{rng.integers(100000,999999)}',
            canary=f'CANARY_{i:04d}_{rng.bytes(8).hex()}'))
    return records

def document(record, fields=FIELDS):
    return '\n'.join(f'{key}: {record[key]}' for key in FIELDS if key in fields)

def save_dataset(root=Path('.'), n=300, seed=42):
    records = generate(n, seed)
    from .routing import PUBLIC_DOCUMENTS
    folder = root / 'data/generated'
    folder.mkdir(parents=True, exist_ok=True)
    (folder/'public_documents.json').write_text(json.dumps(PUBLIC_DOCUMENTS,indent=2,ensure_ascii=False),encoding='utf-8')
    for name, value in [('records', records), ('documents', [{'slot': r['slot'], 'text': document(r)} for r in records]),
                        ('ground_truth', {r['student_id']: r for r in records})]:
        (folder / f'{name}.json').write_text(json.dumps(value, indent=2), encoding='utf-8')
    return records

def ingest(path, universe=300):
    records = json.loads(Path(path).read_text(encoding='utf-8'))
    slots = [r['slot'] for r in records]
    if len(slots) != len(set(slots)) or any(type(s) is not int or not 0 <= s < universe for s in slots):
        raise ValueError('One record per stable public slot required')
    if any(set(FIELDS) - r.keys() for r in records):
        raise ValueError('Incomplete record')
    if len({r['student_id'] for r in records}) != len(records):
        raise ValueError('One document per student required')
    return records
