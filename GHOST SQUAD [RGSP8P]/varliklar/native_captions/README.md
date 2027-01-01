# Editable GVR caption alpha crops

745 L-mode PNG masks for the 499 accepted translated caption records. Only approved translated line bounding boxes are stored, not complete textures. The format is direct GX IA4, 8×4 tiles, without an indexed palette. Each PNG records the final native 4-bit alpha expanded to 8-bit levels 0,17,...,255. The original intensity bits, record headers, alignment, logical texture region and untouched right-hand symbols still come exclusively from the original source.

The manifest connects each caption to its source native SHA-256, record offset/tag/geometry, original bounding box, translated text hash, line bounds, existing render metrics, PNG filename and initial PNG SHA. Carefully edit in place while preserving dimensions, mode L and native alpha levels; the default producer consumes these masks directly. It preserves original right-side symbol pixels in the two source records that have them.

- Verify the saved crops: python araclar/native_captions.py
- Standard producer: python araclar/yama_uret.py ; full independent verifier: python araclar/dogrula.py
- RGSP8P_CAPTION_MODE=generated selects the previous text/font renderer. For a deliberate CSV revision, regenerate corresponding PNG and synchronize its manifest record.
- Saved masks rebuilt the complete caption bank byte-for-byte: 10,657,216 bytes, SHA-256 68568d1c8e82536c88cbf7575b3ba8b6461e8ae199cd33c9ce7fabb96aec9214.
- Original assets, media and canonical translations were not altered; no whole original atlas or backing media was copied.
