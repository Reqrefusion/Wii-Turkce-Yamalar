"""Independent read-only entry point: compare actual Riivolution output with original PAK."""
import argparse
from pathlib import Path
from yama_uret import SOURCE, ROOT, validate

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate already-built RQNPWR patch; never creates output.")
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=ROOT / "yama/riivolution")
    args = parser.parse_args()
    validate(args.source, args.output)
