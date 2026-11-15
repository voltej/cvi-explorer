"""Thin wrapper for Feature catalogue page when running via deploy/streamlit_app.py."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = next(p / "app" for p in (HERE.parent, HERE.parent.parent) if (p / "app").is_dir())
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))
runpy.run_path(str(APP / "pages" / "2_Feature_catalog.py"), run_name="__main__")
