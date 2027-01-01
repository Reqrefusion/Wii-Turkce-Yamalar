"""Render translated raster labels and build only explicitly listed CMPR banks."""
import csv, os, xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
import stpl
import home_menu
import strap_menu
import caution_menu
import menu_icon_labels
import regional_alias

CSV=stpl.ROOT/'ceviri/raster.csv'
FONT=Path(os.environ['WINDIR'])/'Fonts/arialbd.ttf'

def render(text,w,h,box,opaque):
    # Rendering each translated label from scratch keeps original image assets untouched.
    font=ImageFont.truetype(str(FONT),100)
    canvas=Image.new('RGBA',(max(32,int(font.getlength(text))+20),140),(0,0,0,0))
    d=ImageDraw.Draw(canvas)
    x=10
    for n,ch in enumerate(text):
        initial=n==0 or text[n-1]==' '
        d.text((x,8),ch,font=font,fill='white' if initial else '#ffff00',stroke_width=6,stroke_fill='#0808c0' if initial else 'black')
        x+=font.getlength(ch)
    crop=canvas.crop(canvas.getbbox())
    # When Turkish needs extra width, use otherwise empty space around the
    # original label center; for very off-center labels keep the left anchor.
    bh=box[3]-box[1]; cx=(box[0]+box[2])//2
    if abs(cx-w//2)<=w//6:
        half=min(cx,w-cx); box=(cx-half,box[1],cx+half,box[3])
    else:
        box=(box[0],box[1],w,box[3])
    bw=box[2]-box[0]
    # Match the existing label extent, preserving aspect ratio except where needed to fit.
    scale=min(bw/crop.width,bh/crop.height)
    size=(min(bw,max(1,round(crop.width*scale))),min(bh,max(1,round(crop.height*scale))))
    # Original menu labels use compressed horizontal lettering; preserve available height.
    if size[1]<bh*.75:size=(bw,bh)
    crop=crop.resize(size,Image.Resampling.LANCZOS)
    # GX CMPR uses one-bit alpha.
    crop.putalpha(crop.getchannel('A').point(lambda a:255 if a>=96 else 0))
    dst=Image.new('RGBA',(w,h),(0,0,0,255 if opaque else 0))
    dst.alpha_composite(crop,(box[0]+(bw-size[0])//2,box[1]+(bh-size[1])//2))
    return dst

def main(bootstrap_assets=False):
    rows=list(csv.DictReader(CSV.open(encoding='utf-8-sig',newline='')))
    assert len({(r['bank'],r['texture']) for r in rows})==len(rows)
    import raster_assets
    raster_assets.prepare(rows,render,bootstrap_assets)
    banks={r['bank'] for r in rows}
    changed=stpl.produce()
    assert set(changed)==banks,(changed,banks)
    regional_paths=regional_alias.build_aliases(render)
    home=home_menu.build_home(stpl.ROOT,stpl.SOURCE.parent)
    home_paths={'hbm/'+p for p in home['new']}
    strap_paths=strap_menu.build_strap()
    caution_paths=caution_menu.build_caution()
    icon_paths=menu_icon_labels.build_icons()
    xml=ET.Element('wiidisc',{'version':'1'})
    ET.SubElement(xml,'id',{'game':'RMAP','developer':'01'})
    options=ET.SubElement(xml,'options')
    section=ET.SubElement(options,'section',{'name':'Mario Power Tennis'})
    option=ET.SubElement(section,'option',{'name':'Türkçe (menüler, kısmi)','default':'1'})
    choice=ET.SubElement(option,'choice',{'name':'Açık'})
    ET.SubElement(choice,'patch',{'id':'turkce'})
    patch=ET.SubElement(xml,'patch',{'id':'turkce'})
    for n in sorted(banks|regional_paths|home_paths|strap_paths|caution_paths|icon_paths):ET.SubElement(patch,'file',{'disc':'/'+n,'external':'RMAP01/files/'+n})
    ET.indent(xml)
    dest=stpl.ROOT/'yama/riivolution/RMAP01.xml';dest.parent.mkdir(parents=True,exist_ok=True)
    ET.ElementTree(xml).write(dest,encoding='utf-8',xml_declaration=True)
    print('translated',len(rows),'labels',len(banks),'banks; HOME',len(home_paths),'files',home['text'],'fields',home['labels'],'labels')
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--bootstrap-assets',action='store_true');main(parser.parse_args().bootstrap_assets)
