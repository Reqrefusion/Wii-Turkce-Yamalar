"""Durable source-derived OCR/native glyph indexes; source ONZ remains external."""
import os
from pathlib import Path
from sonic_one import B
INDEX_DIR=Path(os.environ.get("RSVP8P_INDEX_DIR",str(B/"varliklar/native_index")))
