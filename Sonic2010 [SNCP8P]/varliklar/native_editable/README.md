# Editable native UI graphics

242 approved translated PNG labels (including all six RGB5A3 gradient rating labels). Source archives contain 1120 physical label occurrences in 120 CPK archive rows. The source-render export verified each patched archive byte-for-byte against the current CPK overlay. Only cropped, editable translated label inputs are stored, not full atlases.

manifest.json records the CSV row, source texture SHA-256, original texture dimensions/format/offset, ROI, native tile layout, filename and initial PNG SHA. IA4 LA and RGB5A3 RGBA use direct pixel encoding rather than an indexed palette. Existing native quantization and source-preservation logic remain unchanged.

- Edit PNGs while preserving mode (LA/RGBA) and dimensions. Retain coordinates. The default producer consumes the PNGs directly.
- Use python araclar/yama_uret.py and python araclar/dogrula.py. Both accept --hedef for separate staging output.
- SNCP8P_MASK_MODE=generated selects the old CSV/font rendering method. If changing CSV label text, update its manifest row and mask together; the original source SHA and geometry must not change.
- No original or repacked CPK/U8/texture backing, source audio, video, or artwork cache is stored.


01.01.2027 redaction: 242 label inputs now include five source-preserved BOSS IA4 masks (seven physical source regions); 237 translated and five source-preserved labels. Equal EN/TR source-preserved rows must use the exact original native LA pixels; the producer and independent verifier require exact bytes, not a new render. For deliberate future translation, update CSV TR and editable manifest/mask together. `locale_witnesses.csv` stores 55 source texture SHA/geometry/visually transcribed cross-locale labels, without any source texture copies or assumed aligned pixel rectangles.
