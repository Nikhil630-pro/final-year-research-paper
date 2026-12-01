"""Weeks 11-12: presentation deck (.pptx). Content: slides_content.py; drawing: slide_helpers.py."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from slides_content import build  # noqa: E402


if __name__ == "__main__":
    print(build())
