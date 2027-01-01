# Genuine RJ2E52 source locale inventory

USA disc's fresh FST contains 24 English and 24 French FastFiles. German, Italian, Spanish directories exist but contain no FastFile banks; no unsupported locale equivalents are asserted. The source asset table is parsed from the native script-string pointer table and physical asset records. Type 0x17 counts are authoritative, not guessed from arbitrary FF byte sequences.

Eight canonical translation banks contain 3,190 unique canonical keys and 6,149 English physical inline records. Native key-order reconstruction aligns all 6,149 French counterparts: 6,056 inline values and 93 key-only references (explicit missing inline value). Source-specific control/format bytes, asset-table localize slot, physical zone offset/prefix, original byte size and SHA are recorded. French source bytes with high values are preserved; the actual complete EN native key sequence and declared asset count are used to uniquely exclude false scan candidates. Source reference-only entries and French counterparts are separate (1,050 records), as are 74 localize records from the additional genuine source-only bank. For those records, source identity and controls/byte length/SHA are preserved without assembling new text. Fifteen other mission banks in each locale have zero native localize entries.

Actual HOME SDK home/home_nosave source CSVs provide 80 physical auxiliary multilingual fields; they are not main FF translations. Their column language is identified from source text; column 8 duplicates English with no asserted region.

All 48 original FF archives were structurally checked, native selected source-record metadata and hashes recorded. The 40 temporary full FastFiles extracted for this audit (525,215,968 bytes) were removed only after exact source SHA and path verification. No original archives/media are stored in the repo.

- python araclar/source_comparison.py verifies the archived comparison CSV hashes, source-text hashes and exact canonical EN identity.
- python araclar/source_comparison.py --source-check reconstructs all source tables directly when the original local extracts are available; it passed before temporary cleanup. Re-extract missing English bank files and all French FF files from the user's source disc to the title-specific locale-audit temporary folder. Existing eight EN source files are reused.
- Existing full dogrula.py: HATA 0 and 18 XML file references. Canonical/yama unchanged.
