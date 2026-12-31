import os
import sys
from pathlib import Path

# Make "import app.main" work no matter where pytest is started from.
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Tests use the in-memory RAG store, never a real Chroma server.
os.environ.pop("CHROMA_HOST", None)
