"""Read-only validator: original rows, all string refs, non-target bytes and FST."""
from bdat_codec import *
def verify_text(root,source,outputs):
 mapping=selected(root,source)
 metrics=collections.Counter()
 for f in FILES:
  orig=(source/f).read_bytes();new=outputs.get(f,orig);a=archive(orig,f);b=archive(new,f)
  if f==FILES[0]:
   old=u8(orig);n=u8(new);assert set(old)==set(n)
   # Font integration may update font.pkh; separately verified in font validator.
   for k,(idx,o,l) in old.items():
    ii,oo,ll=n[k];assert idx==ii
    if k not in (STATIC_MEMBER,'/font.pkh'):assert (o,l)==(oo,ll) and orig[o:o+l]==new[oo:oo+ll]
  else:assert len(orig)==len(new)
  aa=list(bundles(a));bb=list(bundles(b));assert len(aa)==len(bb)
  for pack,((po,total,ats),(pn,nt,bts)) in enumerate(zip(aa,bb)):
   assert len(ats)==len(bts)
   if f!=FILES[0]:
    assert (po,total)==(pn,nt)
    assert a[po:po+ats[0][0]]==b[pn:pn+bts[0][0]]
    assert a[po+total:po+align(total,2048)]==b[pn+nt:pn+align(nt,2048)]
   for j,((o,end,t),(O,END,z)) in enumerate(zip(ats,bts)):
    expected=mapping.get((f,pack,j),{})
    assert t.name==z.name and t.cols==z.cols and t.nr==z.nr and t.rows==z.rows and t.rowlen==z.rowlen and t.strings==z.strings
    assert t.flags==z.flags and t.hashes==z.hashes and t.bid==z.bid and t.names==z.names
    # Compare all row/column pointer targets, including unchanged/empty/internal fields.
    expected_slots={slot:(expected.get(p,s),p) for p,s in t.text.items() for slot,*_ in t.refs[p]}
    found_slots={slot:(s,p) for p,s in z.text.items() for slot,*_ in z.refs[p]}
    assert expected_slots.keys()==found_slots.keys()
    for slot,(txt,p) in expected_slots.items():
     val,np=found_slots[slot];assert txt==val,(f,t.name,slot,txt,val)
     if p not in expected or f!=FILES[0]:assert p==np
     if p in expected:
      assert controls(t.text[p])==controls(txt)
      metrics['changed_uses']+=1
     metrics['native_uses']+=1
    # Independently compare decrypted bytes, ignoring only authorized exact field and string changes.
    v=bytearray(z.dec);s=bytearray(t.dec)
    v[22:24]=s[22:24]
    if f==FILES[0]:
     assert v[28:32]==struct.pack('>I',len(v)-t.strings)
     v[28:32]=s[28:32]
     for p,txt in expected.items():
      for slot,*_ in t.refs[p]:
       newp=u32(z.dec,slot);assert newp>=len(s)
       v[slot:slot+4]=s[slot:slot+4]
     assert v[:len(s)]==s
     # Every appended nonzero byte must belong to one approved relocated string.
     tail=bytearray(v[len(s):])
     for slot,(txt,ptr) in found_slots.items():
      if ptr>=len(s):
       raw=txt.encode('utf-8')+b'\0'
       assert v[ptr:ptr+len(raw)]==raw
       tail[ptr-len(s):ptr-len(s)+len(raw)]=bytes(len(raw))
     assert not any(tail)
    else:
     assert (o,end)==(O,END) and len(v)==len(s)
     for p,txt in expected.items():
      cap=len(t.text[p].encode('utf-8'));raw=txt.encode('utf-8')
      assert v[p:p+cap+1]==raw+bytes(cap+1-len(raw));v[p:p+cap+1]=s[p:p+cap+1]
     assert v==s
    assert a[po+o+t.length:po+end]==b[pn+O+z.length:pn+END]
    if not expected:assert t.raw==z.raw
    metrics['tables']+=1
    metrics['changed_unique_refs']+=len(expected)
    metrics['changed_tables']+=bool(expected)
 print('BDAT HATA 0',dict(metrics),'distinct changed translations',len(translations(root,source)))
 return metrics
