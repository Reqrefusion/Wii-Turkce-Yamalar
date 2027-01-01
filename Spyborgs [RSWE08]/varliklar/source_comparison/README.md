# Native LCL source comparison

The actual USA disc FST contains eight top-level .lcl banks, each with 1,696 identical native 32-bit hash keys and the same original order. Six contain genuine text: american, english, french, german, italian and spanish. french_eu and spanish_eu are real source placeholder banks containing 1,696 empty entries each; they are not actual alternative translated text.

The two English sources reproduce all 1,429 canonical unique strings and 3,012 nonempty physical records. All locale rows use native hash identity, never text similarity. 9,036 rows align to at least one existing English canonical key (8,952 populated, 84 missing localized text). 4,532 source-only rows are explicit: 1,136 ordinary empty keys, 4 actual non-empty locale-specific keys, and 3,392 rows of the two all-empty banks. No native keys are unmatched across the eight banks.

Tables retain exact UTF-8 source representation, binary escape raw hex, source control bytes, marker signatures, native record/pool offsets, raw source-text SHA and secondary field values; secondary sound-name pointers have SHA only, no audio assets copied. alias_groups.csv deduplicates shared offset key lists to avoid replicating the huge empty groups. The manifest records each source bank SHA/size/FST and the existing two English WAD member-0 byte-identical LCL proof.

The original two English WADs also contain 80 actual HOME SDK physical fields; these multilingual auxiliary rows are tracked separately by source WAD/member hash/row/column and original text. The duplicated English column is identified as duplication, not assigned an invented region. They are not LCL translations.

Run python araclar/source_comparison.py for read-only source re-extraction/check of exact CSV/JSON bytes; --export creates a fresh corpus only. Existing dogrula.py passes HATA 0. Original archives, canonical translations, and patch/XML were not modified or copied.
