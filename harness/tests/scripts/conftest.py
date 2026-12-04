"""Make standalone analysis scripts importable for focused unit tests.

Usage: Pytest loads this fixture configuration automatically.
"""

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
