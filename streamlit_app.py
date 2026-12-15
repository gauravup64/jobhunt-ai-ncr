"""Streamlit Cloud compatibility entry point for JOBHUNT AI.

The canonical dashboard remains in app.py. This file forwards each Streamlit
script execution to app.py, including reruns triggered by widget interactions.
"""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).with_name("app.py")), run_name="__main__")
