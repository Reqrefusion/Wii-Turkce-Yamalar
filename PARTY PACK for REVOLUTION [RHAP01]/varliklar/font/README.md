# Wii Play editable native Turkish glyphs

54 new glyphs in five actual RFNT fonts, 90 P2 PGM planes: two I4 fonts (18 masks), three IA4 fonts (36 glyphs, 72 high/low nibble masks). Native plane values 0..15. `plan.json` contains source/initial output SHA256, actual GIDs, ROI, CWDH metric, existing retained aliases and removed source mappings. Initial mask SHA is provenance, not an editing lock. No source font atlas or media copied.

Use `python -X utf8 araclar/yama_uret.py --font-only` to regenerate five Font/font.carc archives; `python -X utf8 araclar/dogrula.py` to verify. Independent raw decoder verifies native glyph masks and metrics, complete CMAP alias policy, all original atlas nibbles and metrics outside target ROIs, other U8 members. Current compressed archive byte-exact (SHA256 5c177473fb86311eef1fb44d7faa6b1a1f9da5de4c381fa71f1da378523b203f). Existing aliases are not newly introduced and are unused in current TR text.
