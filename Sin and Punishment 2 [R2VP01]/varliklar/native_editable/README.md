# Native editable inputs

15 PNG ROI assets (13 UI labels, 2 lower mip copies) and 7 glyph masks contain only the accepted translated regions, not full original resource atlases. The manifest records source texture/SPRX SHA-256, native pixel geometry, frame, label text, mip ROI, format, filename and initial PNG SHA-256. Font glyph IDs, metrics, source font SHA and native cell geometry are included.

- UI: L files hold the native alpha values (0–110); LA files hold intensity/alpha, RGBA files hold the exact final native pixel channels. Preserve dimensions / modes. All other atlas data comes from the original game and is not included here.
- Font: 30×29 L masks use multiples of 17 to represent a 4-bit native intensity. The six Turkish glyphs and dotted ASCII i are editable; codepoints and native metrics remain fixed.
- By default run `python araclar/yama_uret.py` then `python araclar/dogrula.py`. Edited PNGs are consumed directly; initial SHA values are reference only. If changing a CSV label, update the corresponding manifest row and PNG together; do not change source SHA, frame/ROI, mode or dimensions.
- To deliberately re-render from CSV/source font, use the environment variable R2VP01_RENDER_GENERATED=1 (original render method). Keep the accepted PNG input set updated separately if choosing that workflow.
- 46 story subtitle atlases still rebuild from their existing CSV/renderer. 25 song atlases and source audio/video remain untouched.
- Staged rebuild with the stored assets matched all 56 payloads and XML byte-for-byte. Independent native validation: HATA 0. No device test performed.

RFNT structural repair (31.12.2026): the declared block count is now seven and the appended CMAP terminates with next=0 rather than a self-loop. Exactly four font bytes changed; all seven glyph PNGs and metrics remain identical. `araclar/font_integrity.py` independently checks finite linked CMAP and reconstructed native IA4 atlas. Historical and corrected font hashes and exact offsets are in the manifest.
