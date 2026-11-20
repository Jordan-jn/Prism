"""Root conftest.py — adds the project root to sys.path so pytest can import src.*"""
import sys
from pathlib import Path

# Ensure the project root (where src/ lives) is on the path,
# regardless of the working directory pytest is invoked from.
sys.path.insert(0, str(Path(__file__).parent))

# Pre-import all SQLAlchemy models so all mapper relationships resolve immediately
import src.models  # noqa: F401
