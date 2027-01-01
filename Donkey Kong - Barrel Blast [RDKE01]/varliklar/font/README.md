# Donkey Kong Barrel Blast native editable FNT glyphs

Six P2 PGM glyph masks, native GX I4 values 0..15; four 16x24 and two 8x24, the full tiled glyph rectangle including horizontal padding. `plan.json` records source and initial output SHA256; six physical donor slot indices/old Greek codepoints, new Turkish codepoints, source/output byte offsets and tile lengths; native metrics and mask hash. Initial hash is provenance, not an editing lock. Original atlas, non-target glyphs and source media not copied. Width metric must retain the current complete tile span.

The normal generator consumes assets; independent verifier reconstructs tiled native output from PGM and verifies all 449 original other raw glyphs and metrics, header and padding, physical slot identities and whole font stream. Current output byte-exact SHA256 f7b1c7cc85f43bf81d537b64724cb6c5d2595e79eebe22a4d6824ae54bec0bbc (110560 bytes).
