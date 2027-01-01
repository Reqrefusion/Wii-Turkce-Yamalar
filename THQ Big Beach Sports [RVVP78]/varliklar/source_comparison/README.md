# Native StringTable source locale comparison

Nine verified FST locale paths: de, en, en-us, es, es-us, fr, fr-us, it, nl. Each native table contains 513 explicit u32 IDs and one implicit structural EXTRA slot. All 514 canonical English keys and values matched the original; all nine source tables have identical key sets/order and 4626 aligned source records, no missing/unmatched or blank source value.

CSV preserves original UTF-8 text exactly, native ID and ordinal, original pool/raw offset/length/SHA, marker sequence, control bytes in hex, leading and trailing whitespace bytes, shared offset IDs, and the un-interpreted corresponding eight-byte native tail slot. All original source tables have the same 4144-byte tail by byte comparison; source table sizes/SHA and FST SHA are in the manifest. Locale marker differences are faithfully recorded, not treated as translation defects. English marker sequence remains canonical for Turkish.

Run python araclar/source_comparison.py to verify original local source records and regenerate the CSV/JSON byte-for-byte in memory. --export requires a fresh corpus. The source-only unaligned table is explicit and currently header-only. No original binary tables, whole font/atlas, archive, audio, or video were copied. Canonical CSV/current yama/XML remain untouched.
