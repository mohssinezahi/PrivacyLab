"""Ideal Laplace score mechanism: replace-one/add-remove in a fixed slot, L1 <= 1.

Public seed replay is experimental only; NumPy floats/PRNG are not a hardened DP release.
Raw record lookup is NOT post-processing of the noisy vector.
"""
from dataclasses import dataclass, field
from threading import Lock
import math
import numpy as np

class BudgetExhausted(RuntimeError):
    pass

@dataclass
class Accountant:
    limit: float = 1000.0
    history: list = field(default_factory=list, init=False)
    _lock: Lock = field(default_factory=Lock, init=False, repr=False)

    def __post_init__(self):
        if not math.isfinite(self.limit) or self.limit < 0:
            raise ValueError('Budget must be finite and nonnegative')

    @property
    def spent(self):
        return math.fsum(self.history)

    def consume(self, epsilon):
        if not math.isfinite(epsilon) or epsilon <= 0:
            raise ValueError('epsilon must be finite and positive')
        with self._lock:
            if self.spent + epsilon > self.limit + 1e-12:
                raise BudgetExhausted('Privacy budget exhausted; release refused')
            self.history.append(float(epsilon))

def laplace(scores, epsilon, rng):
    scores = np.asarray(scores, dtype=float)
    if not np.isfinite(epsilon) or epsilon <= 0 or not np.all(np.isfinite(scores)) or np.any((scores < 0) | (scores > 1)):
        raise ValueError('Finite epsilon > 0 and scores in [0,1] required')
    return scores + rng.laplace(0, 1.0 / epsilon, scores.shape)
