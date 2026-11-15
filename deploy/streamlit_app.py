"""Thin entrypoint for Streamlit Cloud / HF Spaces (main file = deploy/streamlit_app.py)."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = next(p / "app" for p in (HERE, HERE.parent) if (p / "app").is_dir())
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))
runpy.run_path(str(APP / "streamlit_app.py"), run_name="__main__")
