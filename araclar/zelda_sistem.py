"""PAL Wii Zelda sistem katmanı. python -B -X utf8 zelda_sistem.py KAYNAK [--check]"""
import sys,struct,re,csv,hashlib,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent.parent

game=lambda id:next(P.glob('*'+id+'*'))
K=game('S72E01')
sys.path[:0]=[str(P/'araclar'),str(K/'araclar'),str(game('RZDP01')/'araclar')]
import brfnt_tr as gfx, home_codec as hc, strap_codec as sc
sys.path.insert(0,str(game('RZDP01')/'araclar'))
import yama_uret as tp
if not __debug__:raise RuntimeError('Python -O kullanmayın')
def font(n,bold=False):
 return ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib' if bold else 'segoeui')+'.ttf',n)
def glyph(raw,chars):
 q=gfx.Font(raw);assert q.fmt==0
 used=set(chars)-set('\n\r');keys=set(map(chr,q.cmap))
 missing=sorted(used-keys)
 slots=sorted((keys-used)-{' ','①','②','\ue042'},key=lambda c:(not c.isascii(),ord(c)))
 assert len(slots)>=len(missing),(used,slots,missing)
 table=dict(zip(missing,slots))
 for ch,key in table.items():
  gid=q.gid(key)
  for size in range(q.baseline+1,12,-1):
   ft=font(size);l,t,r,b=ft.getbbox(ch,anchor='ls')
   if r-l<q.cw and q.baseline+t>=0 and q.baseline+b<=q.ch:break
  else:raise ValueError(ch)
  im=Image.new('L',(q.cw,q.ch));ImageDraw.Draw(im).text((-l,q.baseline),ch,font=ft,anchor='ls',fill=255)
  assert im.getbbox()
  q.matris_yaz(gid,[[round(im.getpixel((x,y))/17) for x in range(q.cw)] for y in range(q.ch)])
  q.metrik_yaz(gid,(0,r-l,min(q.cw,r-l+2)))
 q.f[q.ptr:q.ptr+len(q.tex)]=q.tex
 assert len(q.f)==len(raw) and len({q.gid(table.get(c,c)) for c in used})==len(used)
 return bytes(q.f),str.maketrans(table)
def u8(b,edit):
 out=bytearray(b);root=hc.u32(b,4);n=hc.u32(b,root+8)
 for i in range(1,n):
  t,p,l=struct.unpack_from('>III',b,root+i*12)
  if t>>24:continue
  a=root+12*n+t;name=b[a:b.index(0,a)].decode()
  new=edit(name,b[p:p+l]);assert len(new)==l
  out[p:p+l]=new
 return bytes(out)
def yaz0(b):
 """4 KiB kayan pencere. Geriye başvuru en çok 273 bayt."""
 out=bytearray(b'Yaz0'+struct.pack('>I',len(b))+bytes(8));i=0
 while i<len(b):
  flags=len(out);out.append(0)
  for bit in range(7,-1,-1):
   if i>=len(b):break
   p=b.rfind(b[i:i+3],max(0,i-4096),i+2) if i+3<=len(b) else -1
   if p<0:
    out[flags]|=1<<bit;out.append(b[i]);i+=1
   else:
    n=3
    while n<273 and i+n<len(b) and b[i+n]==b[p+n]:n+=1
    dist=i-p-1
    if n>=18:out.extend((dist>>8,dist&255,n-18))
    else:out.extend((((n-2)<<4)|(dist>>8),dist&255))
    i+=n
 return bytes(out)
def rarc(b,edit):
 raw=tp.yaz0_ac(b);items={e['name']:e['data'] for e in tp.rarc_ayir(raw)[2] if e['idx']!=65535}
 changes={k:edit(k,v) for k,v in items.items()}
 result=yaz0(tp.rarc_yenile(raw,changes))
 assert {e['name']:e['data'] for e in tp.rarc_ayir(tp.yaz0_ac(result))[2] if e['idx']!=65535}==changes
 return result
HOME=['Oyuncu sırasına göre her\r\nWii kumandasında ① ve ②\r\ntuşlarına birlikte basın.','Bağlantı kesiliyor...','Wii Menüsüne dönülsün mü?','Oyun sıfırlansın mı?','\r\n(Kaydedilmeyen veriler silinir.)']
def home(b):
 labels={r['member']:r for r in csv.DictReader((K/'ceviri/home_grafik.csv').open(encoding='utf8')) if r['path'].startswith('hbm/')}
 def edit(n,v):
  nonlocal table
  if v.startswith(b'RFNT'):
   v,table=glyph(v,''.join(HOME))
  if n in labels:
   r=labels.pop(n);assert hc.sha(v)==r['sha']
   return hc.render_procedural(v,r['TR'])
  return v
 table=None
 a=u8(b,edit);assert table and not labels
 def prompts(n,v):
  if not n.endswith('.csv'):return v
  s=v.decode('utf16')
  rows=[r[1] for r in csv.reader(s.splitlines(True),delimiter='\t') if len(r)>1]
  assert len(rows)==4 and rows[0].startswith('Simultaneously')
  for i,en in enumerate(rows):
   tr=HOME[i]+(HOME[4] if i>1 and 'saved' in en else '')
   assert '"'+en+'"' in s
   s=s.replace('"'+en+'"','"'+tr.translate(table)+'"',1)
  return b'\xfe\xff'+s.encode('utf-16be')
 return a,prompts
TP=['Oyun diski okunuyor...','Disk kapagi acik.\nDevam etmek icin disk\nkapagini kapatin.',*['The Legend of Zelda:\nTwilight Princess oyun\ndiskini takin.']*2,'Oyun diski okunamadi.\nAyrintilar icin Wii kullanim\nkilavuzuna bakin.','Bir hata olustu. POWER ile\nkonsolu kapatin ve Wii\nkullanim kilavuzuna bakin.','Wii kumandasinin baglantisi\nkesildi. Yeniden baglamak\nicin kontrol cubuguna\ndokunmadan A tusuna basin.','Wii kumandasinin pili azaldi.\nA ile yeniden baglayin ve\nHOME menusunden kalan pil\nduzeyini kontrol edin.','Oyuna devam etmek icin\nkumandada bir tusa basin.','Wii kumandasina Nunchuk takin.']
C='\x1a\u08ff\0\u0300';D='\x1a\u08ff\0\0'
MP={0:'Diski takın.',1:'Disk hatalı.\nDoğru diski takın.',2:'Disk okunamadı.\nWii kullanım kılavuzuna bakın.',3:'Bir hata oluştu.\n\nEJECT ile diski çıkarın ve\nkonsolu kapatın.\nWii kullanım kılavuzuna bakın.',
30:'Bizi seçtiğiniz için teşekkürler.',31:'Oyuna başlamadan önce\nWii MotionPlus aksesuarını\nnasıl takacağınızı öğrenmek\niçin bu videoyu izleyin.',
37:C+'Wii Remote Plus'+D+' kullanıyorsanız\noynamak için Wii MotionPlus\naksesuarı takmanız gerekmez.',
39:'Wii MotionPlus INSIDE\nişaretini arayın.',40:'Wii kumandası kullanıyorsanız\nönce eğitim videosunu izleyin,\nardından Wii MotionPlus\naksesuarını takın.',41:'Bu video Wii MotionPlus\naksesuarını nasıl takacağınızı\nve diğer ayrıntıları gösterir.',
52:C+'Video süresi: yaklaşık 3 dakika',60:'Oynamak için şu iki kumandadan\nbirini kullanabilirsiniz.',61:'Wii Remote™ Plus',62:'Wii MotionPlus INSIDE\nişaretini arayın.',63:'Wii MotionPlus takılı\nWii kumandası',
100:'Video menüsü',101:'Wii MotionPlus takma',102:'Wii MotionPlus çıkarma',103:'Nunchuk takma',104:'Kontrol sorunu',105:'Oyuna dön',113:'Video menüsüne dönülsün mü?',114:'Tamam',115:'Vazgeç',116:'Oyuna dönülsün mü?',117:'Tamam',118:'Vazgeç',130:'Geri',
140:'Bizi seçtiğiniz için teşekkürler.\nOyuna başlamadan önce\nWii MotionPlus nasıl takılır\nöğrenmek için videoyu izleyin.',141:C+'Video süresi:\nyaklaşık 3 dakika',142:'Bu eğitim videosunu\ndilediğiniz zaman\nyeniden izleyebilirsiniz.',143:C+'Ayrıntılar için oyunun\nkullanım kılavuzuna bakın.',144:'Devam için \ue042 tuşuna basın.',145:'Devam için \ue042 tuşuna basın.'}
def plain(s):return s.replace(C,'').replace(D,'')
def bmg(b,mp=False):
 i=b.index(b'MESGbmg1');k=i+32+hc.u32(b,i+36);end=k+hc.u32(b,k+4)
 count,stride=struct.unpack_from('>HH',b,i+40);assert count==(153 if mp else 11) and b[k:k+4]==b'DAT1'
 out=bytearray(b);data=bytearray(2 if mp else 1)
 for j in range(count):
  pos=i+48+j*stride;start=k+8+hc.u32(b,pos)
  tr=MP.get(j) if mp else (TP[j] if j<10 else None)
  if mp:
   en=b[start:end].decode('utf-16be','ignore').replace(C,'{').replace(D,'}').split('\0')[0]
   if tr is None:assert not re.search('[a-zA-Z]',en),en
   tr=tr if tr is not None else en
   assert en.count('{')==tr.count(C) and en.count('}')==tr.count(D)
   tr=tr.translate(tables[which(j)])
   struct.pack_into('>I',out,pos,len(data));data+=(tr+'\0').encode('utf-16be')
  elif tr:
   room=b.index(0,start)-start;assert len(tr)<=room
   out[start:start+room]=tr.encode().ljust(room,b'\0')
 if mp:
  assert len(data)<=end-k-8
  out[k+8:end]=data.ljust(end-k-8,b'\0')
 return bytes(out)
def which(j):return int(j<30 or j in (99,113,116))
tables={}
def movie(folder,add):
 player=(folder/'player.dol').read_bytes()
 for a in range(2):
  name='font/en/wbf%d_mp.brfnt'%(a+1);raw=(folder/name).read_bytes()
  chars=''.join(plain(s) for j,s in MP.items() if which(j)==a)+('2010/693' if a else '')
  new,tables[a]=glyph(raw,chars)
  add('sys/mpls_movie/'+name,raw,new)
  if a:
   assert player.count(raw)==1
   player=player.replace(raw,new)
 return bmg(player,True)


def typeset(im,box,lines,color,size,bold=False,center=False):
 x,y,r,b=box;dy=(b-y)/len(lines)
 for n in range(size,8,-1):
  f=font(n,bold)
  if all(f.getlength(l)<=r-x and f.getbbox(l)[3]-f.getbbox(l)[1]<=dy-1 for l in lines):break
 else:raise ValueError(lines)
 draw=ImageDraw.Draw(im)
 for i,line in enumerate(lines):
  l,t,u,v=f.getbbox(line)
  draw.text((round(x+((r-x-u+l)/2 if center else 0)-l),round(y+dy*(i+.5)-(t+v)/2)),line,font=f,fill=color)
def cmpr(raw,w,h,regions):
 im=sc.cmpr_decode(raw,w,h);out=bytearray(raw)
 for box,lines,c,n in regions:
  x,y,r,b=box
  im.paste('white',box);typeset(im,(x+3,y+2,r-3,b-2),lines,c,n,n>24)
  for a in range(y//8*8,b,8):
   for j in range(x//8*8,r,8):
    k=(a//8*w+j)*4
    out[k:k+32]=sc.cmpr_encode(im.crop((j,a,j+8,a+8)))
 assert len(out)==len(raw)
 return bytes(out)
def strap(n,v):
 if not n.startswith('strap_'):return v
 w,h=struct.unpack_from('>HH',v,2);assert v[0]==14 and w in (608,832)
 x=(w-608)//2;u=300 if not x else 422
 return v[:32]+cmpr(v[32:],w,h,[
 ((x+36,27,x+580,89),['Hatırlatma','Bilekliği resimdeki gibi sıkıca takın.'],'#00b5e0',27),
 ((u-3,312,u+288,416),['Wii kumandasına bir','aksesuar takarken bilekliği','bağlantı parçasındaki','kancadan geçirin.'],'#686868',21)])
def tiles(w,h,bw,bh):
 for y in range(0,h,bh):
  for x in range(0,w,bw):
   for j in range(y,y+bh):
    for i in range(x,x+bw):yield i,j
def sky(n,v):
 if not n.startswith('ht_example_'):return v
 h,w,k,o=struct.unpack_from('>HHII',v,20)
 if k==14:
  if '01_U' in n:box=(36,3,365,110);lines=['Wii kumandasına bir','aksesuar takarken bilekliği','bağlantı parçasındaki','kancadan geçirin.']
  else:box=(14,2,366,62);lines=['Oynarken çevrenizde yeterli','boş alan bırakın.']
  return v[:o]+cmpr(v[o:],w,h,[(box,lines,'#555555',21)])
 assert k==5
 im=Image.new('L',(w,h));typeset(im,(25,18,600,102),['Bilekliği takıp sıkın.','Wii kumandasını sıkıca tutun ve elinizden bırakmayın.','Wii kumandasının koruyucu kılıfını kullanın.'],255,22,True)
 out=bytearray(v)
 for i,(x,y) in enumerate(tiles(w,h,4,4)):
  if y>=19:
   a=round(31-11*im.getpixel((x,y))/255)
   struct.pack_into('>H',out,o+i*2,32768+a*1057)
 return bytes(out)
def safety(n,v):
 w,h=struct.unpack_from('>HH',v,2);k=v[0];im=Image.new('L',(w,h))
 if k==4:
  typeset(im,(77,46,588,91),['UYARI – SAĞLIK VE GÜVENLİK'],255,30,True,True)
  typeset(im,(28,103,580,249),['SAĞLIĞINIZ VE GÜVENLİĞİNİZ İÇİN','OYUNA BAŞLAMADAN ÖNCE TÜKETİCİ','BİLGİLERİ VE ÖNLEMLER KİTAPÇIĞINI','OKUYUN.'],255,23,True,True)
  typeset(im,(29,262,579,319),['EK KOPYA İÇİN NINTENDO SERVİS MERKEZİNİ','ARAYIN VEYA ŞU ADRESİ ZİYARET EDİN'],255,20,True,True)
  out=bytearray(v)
  for i,(x,y) in enumerate(tiles(w,h,4,4)):
   if y<320 and (x>=74 or y>=90):
    a=im.getpixel((x,y));struct.pack_into('>H',out,32+i*2,(a>>3)*2049+(a>>2)*32)
  return bytes(out)
 label={'choice':'60 Hz modunda oynamak ister misiniz?','inter':'Ekran 50 Hz moduna ayarlandı.','pro':'Ekran 60 Hz moduna ayarlandı.','yes':'Evet','no':'Hayır','pstart':'Devam etmek için bir tuşa basın.'}[n.split('_')[-1][:-4]]
 typeset(im,(1,0,w-1,h),[label],255,24,True,True)
 pix=[im.getpixel((x,y))//17 if x<w else 0 for x,y in tiles(w,h,8,8 if k==0 else 4)]
 data=bytes(a*16+b for a,b in zip(pix[::2],pix[1::2])) if k==0 else bytes(a*16+15 for a in pix)
 assert len(data)+32==len(v)
 return v[:32]+data
def errors(b):
 out=bytearray(b);count=0
 for m in re.finditer(rb'\n{2,}[ -~\n]{45,}',b):
  en=m[0]
  if b'Operations' not in en:continue
  code=re.search(rb'#\d+',en)
  tr='\n\n'+('Hata '+code[0].decode()+'\n' if code else '\n')
  if b'Eject' in en or b'EJECT' in en:tr+='Bir hata olustu.\nEJECT ile diski cikarin ve\nkonsolu kapatin.'
  elif b'no more' in en:tr+='Wii sisteminde bos yer kalmadi.'
  elif b'damaged' in en:tr+='Wii sistem bellegi hasarli.'
  elif b'Could not' in en:tr+='Wii bellegine erisilemiyor.'
  elif b'reading' in en:tr+='Wii belleginde okuma veya\nyazma hatasi.'
  elif b'accessing' in en:tr+='Wii bellegine erisim hatasi.'
  else:raise ValueError(en)
  tr+='\nWii kullanim kilavuzuna bakin.'
  assert len(tr)<=len(en)
  out[m.start():m.end()]=tr.encode().ljust(len(en),b'\0');count+=1
 assert count==(1 if len(b)==4414720 else 17),count
 return bytes(out)
def spans(old,new):
 assert len(old)==len(new)
 pos=last=None
 for i,(a,b) in enumerate(zip(old,new)):
  if a==b:continue
  if pos is None:pos=i
  elif i-last>24 or i-pos>=192:
   yield pos,last+1;pos=i
  last=i
 if pos!=None:yield pos,last+1
def system(id,src,check):
 g=game(id);ri=g/'yama/riivolution';key=id+'_sistem';dest=ri/key
 root=ET.Element('wiidisc',version='1',root='/riivolution')
 ET.SubElement(root,'id',game=id[:4])
 sec=ET.SubElement(ET.SubElement(root,'options'),'section',name=id+' Türkçe sistem')
 opt=ET.SubElement(sec,'option',name='Uyarılar ve görseller',id=key,default='1')
 ET.SubElement(ET.SubElement(opt,'choice',name='Açık'),'patch',id=key)
 patch=ET.SubElement(root,'patch',id=key)
 files={}
 def add(name,old,new):
  assert old!=new,name
  path=name
  if name.endswith('player.dol'):
   changes=list(spans(old,new));groups=[]
   for a,b in changes:
    if groups and a-groups[-1][1]<512:groups[-1]=(groups[-1][0],b)
    else:groups.append((a,b))
   test=bytearray(old)
   for a,b in groups:
    path='video/%08x.bin'%a
    files[path]=new[a:b];test[a:b]=files[path]
    ET.SubElement(patch,'file',disc='/'+name,external=key+'/'+path,offset=hex(a),length=hex(b-a),resize='false')
   assert test==new
  else:
   ET.SubElement(patch,'file',disc='/'+name,external=key+'/'+path)
   files[path]=new
 ss=id=='SOUP01';folder=src/id/'files'
 raw=(src/id/'sys/main.dol').read_bytes()
 new=errors(raw if ss else bmg(raw))
 for a,b in spans(raw,new):
  addr,=[hc.u32(raw,72+j)+a-hc.u32(raw,j) for j in range(28,72,4) if hc.u32(raw,j)<=a and b<=hc.u32(raw,j)+hc.u32(raw,144+j)]
  assert 0x80000000<=addr<0x81800000
  ET.SubElement(patch,'memory',offset=hex(addr),original=raw[a:b].hex(),value=new[a:b].hex())
 name=('EU/HomeButton2/' if ss else 'res/HomeBtn/')+'homeBtn_ENG.arc'
 raw=(folder/name).read_bytes();arc,prompts=home(raw);add(name,raw,arc)
 def process(n,fn):
  raw=(folder/n).read_bytes();add(n,raw,fn(raw))
 if ss:
  for n in ('home.csv','home_nosave.csv'):process('HomeButton2/'+n,lambda v:prompts(n,v))
  process('EU/Layout/strapE.arc',lambda v:u8(v,sky))
  import json
  movies=json.loads((P/'araclar/zelda_moc5.json').read_text('utf8'))
  used={}
  for moviefile,name,offset,length,digest in movies:
   assert re.fullmatch(r'[1-4]-[0-9]{4}\.part',name) and moviefile=='movie'+name[0]+'_en.dat'
   assert offset>=used.get(moviefile,0) and length>0
   used[moviefile]=offset+length
   part=ri/'SOUP01_moc5'/name
   assert part.stat().st_size==length and hashlib.sha256(part.read_bytes()).hexdigest()==digest,part
   ET.SubElement(patch,'file',disc='/sys/mpls_movie/dat/'+moviefile,external='SOUP01_moc5/'+name,offset=hex(offset),length=hex(length),resize='false')
  assert len(used)==4 and {e[1] for e in movies}=={f.name for f in (ri/'SOUP01_moc5').glob('*.part')}
  process('sys/mpls_movie/player.dol',lambda v:errors(movie(folder/'sys/mpls_movie',add)))
 else:
  for n,fn in [('Object/HomeBtn',prompts),('Object/LogoUkWii',strap),('Layout/LogoPalUk',safety)]:process('res/'+n+'.arc',lambda v:rarc(v,fn))
 ET.indent(root);xml=ET.tostring(root,encoding='utf-8',xml_declaration=True)
 assert not {e.get('disc') for e in ET.parse(ri/(id+'.xml')).findall('.//file')}&{e.get('disc') for e in root.findall('.//file')}
 for path,data in [(dest/n,d) for n,d in files.items()]+[(ri/(key+'.xml'),xml)]:
  if not check:
   path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
  assert path.read_bytes()==data,path
 assert set(files)=={f.relative_to(dest).as_posix() for f in dest.rglob('*') if f.is_file()}
 print(id,len(files),'files',sum(map(len,files.values())),'bytes',len(patch.findall('memory')),'memory OK')

SOURCES={
 'RZDP01/files/res/HomeBtn/homeBtn_ENG.arc':'9e792bc11935e79cb94a7d036e00225ac911e33f8c213409d2d2b02e624df6c2',
 'RZDP01/files/res/Layout/LogoPalUk.arc':'09c396c3de22e1b6de37539ebb5e63360a620430a16c5118917c56e52c654fe1',
 'RZDP01/files/res/Object/HomeBtn.arc':'2533e965bc3d119801c177509ad03845ce17fc22e2793e3654e7abd1dc63a22e',
 'RZDP01/files/res/Object/LogoUkWii.arc':'f49ad8ebc01a5604b0618ce5782b7c599c3998aaa70bd0d1479097cf46d3525f',
 'RZDP01/sys/main.dol':'53d32f5b84bfbf16e88cafcfdfd093b0495166b1bab15652dbd9f33b8ff8bde2',
 'SOUP01/files/EU/HomeButton2/homeBtn_ENG.arc':'9e792bc11935e79cb94a7d036e00225ac911e33f8c213409d2d2b02e624df6c2',
 'SOUP01/files/EU/Layout/strapE.arc':'f8da3bbef2a9ca07e7308c1c673cd8bba55c4f1e0b14f232469fe2b2c3bc8a51',
 'SOUP01/files/HomeButton2/home.csv':'670d37a7857c66f677580793bf561a6c42e1fe52c7577847a24d49e648d9a664',
 'SOUP01/files/HomeButton2/home_nosave.csv':'c1add6f75385a4464b272dda1314cc5e3ba8fa7c2a2ecb6f83eac975bd270bf5',
 'SOUP01/files/sys/mpls_movie/font/en/wbf1_mp.brfnt':'c226a46bff5cc41e17d4313676e0e23912e94db66da3a281f823393a4cd9d1b3',
 'SOUP01/files/sys/mpls_movie/font/en/wbf2_mp.brfnt':'8b06f661694dffb692a097bb50b18bf540b0a882ac6a1de3fabc2ba34909a133',
 'SOUP01/files/sys/mpls_movie/player.dol':'58a523c9c3fd3c6e365ddc10e1b218fd6ebdab75d1605db3242ed1bddd18bb8c',
 'SOUP01/sys/main.dol':'717f4119ab2f37288362f4a83489a2ef99a03b48678793183d208e8950094a80',
}

def run(src,check):
 for name,digest in SOURCES.items():
  if hashlib.sha256((src/name).read_bytes()).hexdigest()!=digest:raise ValueError('Farklı kaynak '+name)
 for id in ('SOUP01','RZDP01'):system(id,src,check)
if __name__=='__main__':
 import argparse,tempfile
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('source',type=Path)
 p.add_argument('--wbfs',action='store_true')
 p.add_argument('--check',action='store_true')
 args=p.parse_args()
 if args.wbfs:
  with tempfile.TemporaryDirectory() as tmp:
   for id in ('SOUP01','RZDP01'):
    disc,=args.source.rglob(id+'.wbfs')
    flags=[part for name in SOURCES if name.startswith(id+'/') for part in ['--files','+'+name[6:]]]
    subprocess.run([P/'araclar/wit/wit.exe','extract',disc,'--dest',Path(tmp)/id,'--psel','DATA',*flags],check=True)
   run(Path(tmp),args.check)
 else:run(args.source,args.check)
