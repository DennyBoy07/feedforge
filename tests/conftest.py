"""Make the project root importable so ``import feedforge`` works when
pytest is run from anywhere (pytest only puts the tests/ dir on sys.path
for rootdir-less layouts)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
