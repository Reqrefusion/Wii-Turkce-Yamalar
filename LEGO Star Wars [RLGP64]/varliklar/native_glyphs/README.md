# Editable C8 Turkish glyph crops

Six P-mode indexed PNG glyph masks preserve exact native palette indices, including native transparent index 3. Each PNG carries the original 256-color RGB palette and alpha table. The original FNT uses 512×512 C8 tiled pixels (8×4 tiles) and RGB5A3 palette. The manifest records source FNT SHA, original palette SHA, native original/new glyph metrics and codepoint remapping, donor cell hashes and initial PNG SHA.

Edit PNG indices in place without changing mode, dimensions or palette/alpha. The default producer consumes the saved PNGs; RLGP64_GLYPH_MODE=generated selects the original donor renderer. Native mapping and padding remain source-defined.

Run python araclar/native_glyphs.py to independently verify source/patched C8 crop and palette equality and donor hashes. The existing full dogrula.py includes that check. The saved-mask staged FNT matched existing SHA-256 b7e340faca99bb8a17787c325882312a15cf934c4a675edfe1c03155e32d2982 and all 10 existing FST targets validated HATA 0. No source atlas, source locale archive or canonical/yama modifications.
