import csv,re,io
from pathlib import Path

def payloads(translations,source,codec,brfnt):
    # The old dialogue-only extraction does not contain the UI bank or its IA4 font.
    needed=['event/'+n+'.en.csv' for n in ('message1st','tutorial','ev_bossbattle','ev_tutorialbostan')]
    needed+=['localize/message.en.csv','localize/message.en.brfna']
    missing=[n for n in needed if not (source/n).is_file()]
    if missing:
        import subprocess, tempfile
        wit=Path(__file__).resolve().parents[2]/'araclar/wit/wit.exe'
        game=next(Path('E:/wbfs').glob('*/R22P01.wbfs'),None)
        if game is None:raise FileNotFoundError(f'FlingSmash kaynaklarını çıkarın: {source} {missing}')
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([str(wit),'extract',str(game),'--psel','DATA','--dest',str(Path(tmp)/'src'),
                            *[arg for n in missing for arg in ('--files','+/files/'+n)]],check=True)
            for n in missing:
                blob=(Path(tmp)/'src/files'/n).read_bytes()
                target=source/n
                target.parent.mkdir(exist_ok=True,parents=True)
                with target.open('xb') as stream:stream.write(blob)
    outputs={}
    used=set('çÇöÖşŞüÜğĞıİ')
    for name in ('message','message1st','tutorial','ev_bossbattle','ev_tutorialbostan'):
        filename=name+'.en.csv'
        part='localize' if name=='message' else 'event'
        original=(source/part/filename).read_bytes()
        data=(translations/filename).read_bytes()
        def rows(b):return list(csv.reader(io.StringIO(b.decode('utf8'),newline='')))
        for a,b in zip(rows(original),rows(data),strict=True):
            if a==b and (not a or a[0].startswith('#') or len(a)<2):continue
            if len(a)!=2 or len(b)!=2 or a[0]!=b[0] or bool(a[1])!=bool(b[1]):raise ValueError((name,a,b))
            tag=r'\{\{[^}]+\}\}'
            if re.findall(tag,a[1])!=re.findall(tag,b[1]):raise ValueError((name,a,b))
            used.update(re.sub(tag,'',b[1]))
        outputs[Path('files')/part/filename]=data
    raw=codec.rfna_to_rfnt((source/'localize/message.en.brfna').read_bytes())
    patched,_=brfnt.font_isle(raw,used)
    font=brfnt.Font(patched)
    missing={c for c in used if ord(c) not in font.cmap}
    if missing:raise ValueError(missing)
    assert font.fmt==2
    from flpack import native
    patched=native((source/'localize/message.en.brfna').read_bytes(),patched,codec)
    for rel in ['localize/message','event/message1st','event/tutorial','event/event']:
        outputs[Path('files')/(rel+'.en.brfna')]=patched
    return outputs


