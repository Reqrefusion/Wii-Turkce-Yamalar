# Native source-locale comparison

899 canonical English NLOC hash keys, aligned by native 32-bit hash key (not positional guessing) across ten original tables. The 8,990 rows preserve exact UTF-16BE source text, native record index, UTF-16 pool offset, source text SHA, original brace marker sequence, control characters and explicit aligned/empty/missing/unaligned status. Seven localized source tables accompany canonical English. id.loc is an identifier table and longest.loc is a diagnostic source, not an asserted language translation.

All ten native tables have identical key sets/order; no missing or unmatched keys. 31 aligned empty localized records are retained as explicit empty, including 17 UK-English entries. Marker differences between locales are recorded, not corrected; the canonical English marker sequence remains authoritative for Turkish. No canonical translation or patch changes were made.

Run python araclar/source_comparison.py to re-read local original NLOC files and verify CSV/manifest byte-for-byte. --export creates an initial corpus only and does not overwrite it.
