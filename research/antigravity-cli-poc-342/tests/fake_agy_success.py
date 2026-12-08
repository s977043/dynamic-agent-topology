"""CLI demo entry for the offline runner: runs fake_agy.py with the success scenario."""
import runpy
import sys
from pathlib import Path

FAKE = Path(__file__).resolve().with_name("fake_agy.py")
sys.argv = [str(FAKE), "success"] + sys.argv[1:]
runpy.run_path(str(FAKE), run_name="__main__")
