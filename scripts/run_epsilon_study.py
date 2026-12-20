import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rag.epsilon_study import run_epsilon_study


status = run_epsilon_study(ROOT, seeds=range(10))
print(json.dumps(status, ensure_ascii=False, indent=2))
