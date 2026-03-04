import sys
from pathlib import Path

# Ensure project root is on path so phase1 can be imported (when not using pip install -e .)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
_path = str(PROJECT_ROOT)
if _path not in sys.path:
    sys.path.insert(0, _path)
