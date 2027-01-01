# Native editable graphics and font inputs

1393 accepted grayscale PNG masks: 22 battle label pairs, 5 BOOT warning masks, 656 menu label pairs, 14 HOME I4 label masks, 5 resident Fnt5WII dual-plane glyphs and 13 HOME RFNT glyphs. Two menu shadows are generated from their already translated primary secondary-bank alpha; their exact derivation recipe is recorded, without storing duplicate originals.

manifest.json maps each stable source-bound key to native source SHA proof, source ROI/texture/style/label CSV data, palette SHA and source indices (where applicable), PNG filename/mode/dimensions, and initial PNG SHA. Glyph entries include donor metadata, source font SHA and metrics. The default producer reads these PNGs; initial PNG SHA is documentary, so deliberate manual editing is supported.

- Edit PNGs in place preserving mode L and dimensions. Pairs are foreground/outline masks; outline includes foreground. Resident native 20×20 2-bit glyph masks take levels 0,85,170,255.
- Retain native source identities and region geometry. The input CSV text identifies the source and rendered translation; editing visual masks does not change the text CSV. For an intentional CSV text change, regenerate the corresponding mask and synchronized manifest identity.
- Standard build: python araclar/yama_uret.py ; verifier: python araclar/dogrula.py
- RDSPAF_MASK_MODE=generated enables the pre-existing font-render path. The export mode writes only candidate PNGs and is intended with a fresh asset directory; call native_editable.finish() after source-direct output has matched the accepted baseline.
- All skill and dialogue texts remain in their existing CSV/UTF16 source-bound pipeline. No AFS/audio/video/other language or original atlas caches were copied.
- The accepted source-render export matched all 783 existing payload SHA-256 values, 70,935,746 bytes. All existing game strings/graphics are unchanged.
