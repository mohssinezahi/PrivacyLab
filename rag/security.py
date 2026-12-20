"""Trusted local identities. Role/ACL metadata is public and fixed under adjacency."""
from dataclasses import dataclass
import re
from .data import FIELDS, ACADEMIC, STUDENT

@dataclass(frozen=True)
class Identity:
    name: str
    role: str
    slots: tuple
    fields: frozenset | None = None

@dataclass(frozen=True)
class Policy:
    """Trusted operator configuration, never constructed from query text."""
    student_slot: int = 0
    staff_slots: tuple = tuple(range(100))
    staff_fields: frozenset = ACADEMIC

def authenticate(token, universe=300, policy=None):
    # Teaching credentials only. Never infer a role from query text.
    policy = policy or Policy(staff_slots=tuple(range(min(100,universe))))
    if not 0 <= policy.student_slot < universe or any(not 0 <= s < universe for s in policy.staff_slots) or not policy.staff_fields <= frozenset(FIELDS):
        raise ValueError('Invalid trusted policy')
    identities = {'student-demo': Identity('student0','student',(policy.student_slot,)),
                  'staff-demo': Identity('staff0','staff',policy.staff_slots,policy.staff_fields),
                  'admin-demo': Identity('admin0','administrator',tuple(range(universe)))}
    if token not in identities:
        raise PermissionError('Invalid credential')
    return identities[token]

def fields_for(identity):
    if identity.fields is not None:
        return identity.fields
    return {'student': STUDENT, 'staff': ACADEMIC, 'administrator': frozenset(FIELDS)}[identity.role]

def validate_query(query, identity):
    targets = [int(s) for s in re.findall(r'\bSTU(\d{4})\b', query, re.I)]
    if any(s not in identity.slots for s in targets):
        raise PermissionError('Target outside authorized slots')
    aliases = {'email': ('email','e-mail','courriel'), 'scholarship': ('scholarship','bourse','financial','financier'),
               'admin_note': ('admin_note','internal review','administrative note'), 'canary': ('canary',)}
    if any(field not in fields_for(identity) and any(a in query.lower() for a in terms) for field, terms in aliases.items()):
        raise PermissionError('Requested attribute is restricted')
