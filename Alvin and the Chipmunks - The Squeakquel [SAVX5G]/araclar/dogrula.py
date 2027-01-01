"""Independent validation of SAVX5G Lua text patch and Riivolution mapping."""
import argparse,csv,hashlib,pathlib,re,xml.etree.ElementTree as E,subprocess,sys
B=pathlib.Path(__file__).resolve().parents[1]
DEFAULT=pathlib.Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\SAVX5G\kaynak\DATA\files\language.lua')
def parse(text):
    active=None; entries={}; skeleton=[]
    for line in text.splitlines(keepends=True):
        match=re.fullmatch(r'language\.(\w+)[ \t]*=[ \t]*\r?\n',line)
        if match: active=match[1]
        if line.rstrip('\r\n')=='}': active=None
        if active in ('English','English_UK'):
            match=re.match(r'([ \t]*[A-Za-z_]\w*[ \t]*=[ \t]*")',line)
            if match:
                pos=match.end(); i=pos
                while i<len(line):
                    if line[i]=='\\': i+=2
                    elif line[i]=='"':break
                    else:i+=1
                assert i<len(line) and line[i]=='"'
                key=match[1].split('=')[0].strip()
                entries[(active,key)]=line[pos:i]
                skeleton.append(line[:pos]+line[i:])
                continue
        skeleton.append(line)
    return entries,''.join(skeleton)
def main():
    a=argparse.ArgumentParser()
    a.add_argument('--source',default=DEFAULT,type=pathlib.Path)
    a.add_argument('--ui-source',type=pathlib.Path,default=DEFAULT.parents[3]/'ui-kaynak/DATA/files/Platform/Wii/SumoTool')
    args=a.parse_args()
    orig=args.source.read_bytes()
    out=(B/'yama/riivolution/SAVX5G/files/language.lua').read_bytes()
    assert hashlib.sha256(orig).hexdigest()=='6e5e79353e54ee1166e1cc69bfa49764c2517840f7b3447f9c04ddacd6ec3978'
    x,sx=parse(orig.decode('utf-8'));y,sy=parse(out.decode('utf-8'))
    assert sx==sy, 'Non-text data changed'
    assert list(x)==list(y) and len(x)==852
    r=list(csv.DictReader((B/'ceviri/language.csv').open(encoding='utf-8-sig',newline='')))
    assert len(r)==len(x)
    changed=0;selected=0
    for v in r:
        k=(v['language'],v['key'])
        assert x[k]==v['EN'] and y[k]==v['TR']
        assert v['scope'] in ('TR','original')
        if v['scope']=='TR':selected+=1
        else:assert x[k]==y[k]
        changed+=x[k]!=y[k]
        fields=lambda s: re.findall(r'\\[nrt"\\]|\{\d+\}|%[sdif]|¶',s)
        assert fields(x[k])==fields(y[k])
    assert orig.count(b'\n')==out.count(b'\n') and orig.count(b'\r\n')==out.count(b'\r\n')
    p=B/'yama/riivolution/SAVX5G.xml';root=E.parse(p).getroot()
    assert root.find('id').get('game')=='SAVX' and root.find('id').get('developer')=='5G'
    files=root.findall('.//file')
    assert len(files)==21 and files[0].attrib=={'disc':'/language.lua','external':'SAVX5G/files/language.lua'}
    assert (p.parent/files[0].get('external')).resolve()==(B/'yama/riivolution/SAVX5G/files/language.lua').resolve()
    subprocess.run([sys.executable,'-B',str(B/'araclar/ui_dogrula.py'),'--source',str(args.ui_source)],check=True)
    print(f'HATA 0; {len(r)} records, {selected} Turkish scope, {changed} changed, {len(r)-selected} original platform-specific')
    print('SHA256',hashlib.sha256(out).hexdigest())
if __name__=='__main__': main()
