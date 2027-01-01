"""One editable source CMS table with explicit renderer family. Preserve legacy row schema for native proofs."""
import csv

def read_menu(root,family):
    assert family in ('extra1','extra3')
    with (root/'ceviri/menu_extra.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)==48 and {r['family'] for r in rows}=={'extra1','extra3'}
    out=[]
    for r in rows:
        if r['family']!=family:continue
        row={k:v for k,v in r.items() if k!='family'}
        if family=='extra3':assert row.pop('style')==''
        out.append(row)
    assert len(out)==(40 if family=='extra1' else 8)
    return out
