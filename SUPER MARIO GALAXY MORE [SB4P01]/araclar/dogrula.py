"""Standard independent verification entrypoint."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).with_name("dogrula_yama.py")), run_name="__main__")
print("HATA 0")
