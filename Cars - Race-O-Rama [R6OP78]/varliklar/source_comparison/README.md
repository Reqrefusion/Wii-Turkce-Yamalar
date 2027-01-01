# Native source language comparison

The real user disc exposes E.arc (English), F.arc (French), I.arc (Italian), S.arc (Spanish), and C.arc (common key tables). The 15 named /Loc/*.loc files in C.arc define the exact native ordinal/key list; all four matching language BIN files have equal record counts per table. All 2,591 canonical English keys and values (including copied dynamic templates) matched the source. The corpus contains 10,364 aligned records, zero unaligned, and 17 explicit source blanks (5 EN, 4 each FR/IT/ES). The unaligned CSV is retained with its header for future auditing.

Source rows preserve exact original UTF-16LE text or the native raw ASCII X buffer, string byte offset/length/SHA, copied template data, control marker sequence and control character codepoints, native row/metadata offset, dynamic append links and insertion positions, backward references, raw record SHA and un-interpreted trailing u16 key-table value. Locale archive identity, source SHA-256, U8 node/path/offset and exact input-member hashes are documented.

native_inputs contains only the 60 small original locale BIN members and 15 common .loc key tables from the user's local source, no original game archive, atlas, audio or video. The F/I/S whole files were transiently extracted via WIT to obtain these members and then removed; no original disc was modified.

Run python araclar/source_comparison.py to verify the stored native members and regenerate the comparison tables byte-for-byte in memory. --export requires original verified local archive extracts and a fresh asset directory. Full current game verifier also passed HATA 0. Canonical translation and current yama/XML remain unchanged.
