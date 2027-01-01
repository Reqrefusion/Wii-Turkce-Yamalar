"""Canonical RBBP99 workflow."""
import sys
from metin_yama_uret import main,check_exact
if __name__ == "__main__":
    if '--check' in sys.argv:check_exact()
    else:main()
