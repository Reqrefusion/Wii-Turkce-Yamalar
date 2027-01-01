"""Durable source-derived OCR/native glyph index; source ONE remains external."""
import os
from pathlib import Path
from knight_codec import B
INDEX_DIR=Path(os.environ.get("RENP8P_INDEX_DIR",str(B/"varliklar/native_index")))
