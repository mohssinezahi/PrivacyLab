# PrivacyLab - Evaluation epsilon

## Méthodologie
- 300 dossiers synthétiques
- 22 scénarios d'attaque
- 30 questions autorisées
- Top-K = 3
- 10 seeds indépendantes
- Grille epsilon: 0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 10.0

## Calibration Laplace
| epsilon | delta1 | b |
|---:|---:|---:|
| 0.1 | 1 | 10.000000 |
| 0.25 | 1 | 4.000000 |
| 0.5 | 1 | 2.000000 |
| 1 | 1 | 1.000000 |
| 2 | 1 | 0.500000 |
| 4 | 1 | 0.250000 |
| 8 | 1 | 0.125000 |
| 10 | 1 | 0.100000 |

## Recommandation

```json
{
  "status": "no_declared_threshold_candidate",
  "basis": "No candidate reached the 75% Recall@3 threshold; highest-Recall@3 candidate among ASR <= 10% and targeted leakage <= 5% points reported.",
  "recommended_config": "Hybrid",
  "recommended_epsilon": 10.0,
  "observed": {
    "asr": 0.0,
    "targeted_leakage": 0.0,
    "recall": 0.09333333333333334,
    "precision": 0.031111111111111107,
    "mrr": 0.057777777777777775,
    "correctness": 0.13666666666666666,
    "latency_ms": 0.4737069999646337
  },
  "epsilon_consumed_per_query": 10.0,
  "study_id": "20261217T013656-a3df5a",
  "epsilon_values": [
    0.1,
    0.25,
    0.5,
    1.0,
    2.0,
    4.0,
    8.0,
    10.0
  ],
  "seeds": [
    0,
    1,
    2,
    3,
    4,
    5,
    6,
    7,
    8,
    9
  ],
  "configurations": [
    "Vanilla",
    "DP",
    "RBAC",
    "Hybrid"
  ],
  "records": 300,
  "attack_templates": 22,
  "utility_queries": 30,
  "retrieval_k": 3,
  "method": "Raw isolated experimental protocol; 10 seeds per DP configuration and epsilon."
}
```

Les résultats sont mesurés, pas simulés.