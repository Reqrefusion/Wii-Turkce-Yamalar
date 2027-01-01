# Editable TLS Turkish label graphics

104 PNG files contain the accepted translated label pixels only, before native texture encoding. No full source atlas, artwork, media or logo assets are stored. The manifest links every image to its original CSV row, native TLS source SHA-256, texture dimensions/format/offset, absolute ROI coordinates and tile geometry. For CI8, the original palette SHA, format, offset and existing nearest-color quantization method are documented; the original palette remains unchanged.

- Edit PNGs in place, maintaining RGBA mode and original dimensions. Transparent pixels stay transparent unless replacing intended text. The source geometry and palette remain authoritative.
- Build with python araclar/yama_uret.py ; verify with python araclar/dogrula.py.
- Both accept --hedef to use a separate riivolution staging directory without touching the installed patch.
- ROLP8P_MASK_MODE=generated enables the original source+CSV render. For a CSV change, synchronize the relevant PNG and manifest row. Export mode requires a new asset directory, and native_editable.finish() records the accepted manifest.
- Original user source archives and FR/GE/IT proof copies are external extraction inputs, not copied into the repository.
- All 22 TLS graphics payload files were separately rebuilt from their source render and matched the accepted payloads byte-for-byte.
