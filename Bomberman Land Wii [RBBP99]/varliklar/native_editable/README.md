# Native editable Turkish graphics

153 PNG files: 61 final RGBA8 UI rectangles, 64 RGBA CI8 pre-quantization label tiles, 27 unique HOME I4 labels (copies recorded), and 1 title RGBA8 label. No complete DIG, artwork atlas or source PNG cache is included.

manifest.json contains original texture or TPL SHA-256, game archive/group/item, native texture number, original CSV row, region geometry, and initial editable PNG SHA-256. CI8 additionally lists original palette SHA, palette type, allowed original palette indices and colors, and paste origin. Existing renderer uses these editable PNGs by default. The original palette is recalculated from the source; PNGs are quantized only into the permitted indices.

- Maintain existing PNG dimensions, mode, and placement. For RGBA8, keep transparent pixel RGB values where possible.
- HOME I4 grayscale is quantized to four bits. Title PNG is RGBA8. When changing an approved label's text, synchronize its CSV and manifest row.
- Build: python araclar/yama_uret.py --kismi
- Verify: python araclar/dogrula.py --kismi
- Explicitly regenerate from CSV and source using RBBP99_RENDER_GENERATED=1 (existing Windows font render path). The native_editable.py exporter will not overwrite an existing accepted manifest.
- Build inputs come from the user's original disc extraction. All 387 unresolved puzzle mappings remain untouched; no media/source archives copied.
