from pathlib import Path
import zipfile,subprocess,sys
def compile_encoder(src,d):
 import hashlib
 if hashlib.sha256(src.read_bytes()).hexdigest()!='5a05b355122314425ca69d464c7d7465790577d5c3819461c7245db46099a564':raise ValueError('MobiclipDecoder ZIP SHA-256')
 if d.exists() and any(d.iterdir()):raise ValueError('Boş derleme dizini gerekli')
 d.mkdir(exist_ok=True)
 for n in zipfile.ZipFile(src).namelist():
  if ('/Codec/Mobiclip/' in n or '/Utils/' in n) and n.endswith('.cs') and 'Decoder.cs' not in n:
   s=zipfile.ZipFile(src).read(n).decode('utf-8-sig')
   if n.endswith('MobiEncoder.cs'):
    lines=s.splitlines()
    assert 'LastBits >' in lines[215] and 'BitWriter b' in lines[500]
    s='\n'.join(lines[:174]+["                    MacroBlocks[y/16][x/16].UseInterPrediction=true; MacroBlocks[y/16][x/16].InterPredictionConfig=new Analyzer.PBlock(16,16,new Analyzer.InterPredict2x2Result[]{new Analyzer.InterPredict2x2Result()}){Division=Analyzer.PBlock.DivisionType.None};"]+lines[175:215]+lines[257:467]+lines[500:])
   if n.endswith('Analyzer.cs'):s=s.replace('i < 5; i++)//It gives','i < 1; i++)//It gives').replace('int S = 6;','int S = 2;')
   (d/Path(n).name).write_text(s,'utf8')
 (d/'Test.cs').write_text("""using System;using System.Drawing;using System.Drawing.Imaging;using System.IO;using LibMobiclip.Codec.Mobiclip.Encoder;
class Test {static void Main(string[] args){
 var enc=new MobiEncoder(int.Parse(args[0]),640,464,80000);
 using(var input=new BinaryReader(Console.OpenStandardInput()))
 using(var output=new BinaryWriter(Console.OpenStandardOutput()))
 using(var f=new Bitmap(640,464)){
 while(true){
 var raw=input.ReadBytes(640*464*4);if(raw.Length==0)break;
 var bits=f.LockBits(new Rectangle(0,0,640,464),ImageLockMode.WriteOnly,PixelFormat.Format32bppArgb);
 System.Runtime.InteropServices.Marshal.Copy(raw,0,bits.Scan0,raw.Length);f.UnlockBits(bits);
 var b=enc.EncodeFrame(f);output.Write(b.Length);output.Write(b);output.Flush();
 }}}}""")
 subprocess.run([r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe','/nologo','/unsafe','/optimize','/warn:0','/out:'+str(d/'codec.exe'),*[str(x) for x in d.glob('*.cs')]],check=True)
if __name__=='__main__':compile_encoder(Path(sys.argv[1]),Path(sys.argv[2]))


