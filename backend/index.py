import sys
from pathlib import Path

# Ensure the backend directory is importable when mounted by Vercel's Python runtime
_backend_dir = str(Path(__file__).resolve().parent)
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

from app.main import app  # noqa: E402, F401
