"""RGB5A3 texture label renderer for Sonic Colours (RGBA, 4x4 GX tiles)."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import struct
def render(r):
    style=r['style']; w,h=r['w'],r['h']
    if style=='clear_banner':
        font=ImageFont.truetype(str(Path('C:/Windows/Fonts')/'impact.ttf'),160)
        x,y,X,Y=font.getbbox(r['TR'])
        mask=Image.new('L',(X-x,Y-y),0);ImageDraw.Draw(mask).text((-x,-y),r['TR'],font=font,fill=255)
        width=min(w,max(1,round(mask.width*h/mask.height)))
        mask=mask.resize((width,h),Image.Resampling.LANCZOS)
        out=Image.new('RGBA',(w,h),(255,0,0,218))
        for yy in range(h):
            for xx in range(width):
                v=mask.getpixel((xx,yy));out.putpixel(((w-width)//2+xx,yy),(255,v,v,218))
        return out
    if style.startswith('rating_'):
        # All six source sprites use a dark outline and vertically graded face.
        palette={'rating_gold':((255,255,18),(255,143,0)),
                 'rating_pink':((255,250,255),(255,68,139)),
                 'rating_blue':((202,255,255),(25,110,255)),
                 'rating_red':((255,146,166),(197,2,64)),
                 'rating_green':((100,255,105),(17,139,6)),
                 'rating_slam':((255,237,105),(255,0,0))}
        top,bottom=palette[style]
        font=ImageFont.truetype(str(Path('C:/Windows/Fonts')/'impact.ttf'),160)
        x,y,X,Y=font.getbbox(r['TR'],stroke_width=12)
        shape=(X-x+36,Y-y)
        face=Image.new('L',shape);edge=Image.new('L',shape)
        ImageDraw.Draw(face).text((-x,-y),r['TR'],font=font,fill=255)
        ImageDraw.Draw(edge).text((-x,-y),r['TR'],font=font,fill=255,stroke_width=12,stroke_fill=255)
        # Apply the source's forward italic slant to the mask and stroke together.
        af=(1,-.20,0,0,1,0)
        face=face.transform(shape,Image.Transform.AFFINE,af,Image.Resampling.BICUBIC)
        edge=edge.transform(shape,Image.Transform.AFFINE,af,Image.Resampling.BICUBIC)
        bbox=edge.getbbox();assert bbox
        face,edge=face.crop(bbox),edge.crop(bbox)
        width=min(w,max(1,round(edge.width*h/edge.height)))
        face=face.resize((width,h),Image.Resampling.LANCZOS);edge=edge.resize((width,h),Image.Resampling.LANCZOS)
        im=Image.new('RGBA',(width,h))
        for yy in range(h):
            rgb=tuple(round(a+(b-a)*yy/max(1,h-1)) for a,b in zip(top,bottom))
            for xx in range(width):
                a=face.getpixel((xx,yy));s=edge.getpixel((xx,yy));z=max(a,s)
                if z:im.putpixel((xx,yy),tuple(round((v*a+25*(z-a))/z) for v in rgb)+(z,))
        result=Image.new('RGBA',(w,h));result.paste(im,((w-width)//2,0));return result
    white=style=='hud_white'; record=style=='record'; red=style=='hud_red'
    name='arialbi.ttf' if white else 'arialbd.ttf' if record else 'impact.ttf'
    font=ImageFont.truetype(str(Path('C:/Windows/Fonts')/name),160)
    stroke=13 if record else 4 if white else 6
    x,y,X,Y=font.getbbox(r['TR'],stroke_width=stroke)
    im=Image.new('RGBA',(X-x,Y-y),(0,0,0,0));d=ImageDraw.Draw(im)
    fill=(238,238,238,255) if white else (205,205,41,255) if record else (255,0,0,255) if red else (0,238,255,255)
    edge=(0,34,119,255) if record else (0,0,0,160)
    d.text((-x,-y),r['TR'],font=font,fill=fill,stroke_width=stroke,stroke_fill=edge)
    width=min(w,max(1,round(im.width*h/im.height*(1.15 if white or record else 1.0))))
    # Preserve the original sprite rectangle and right alignment in the single-player HUD.
    im=im.resize((width,h),Image.Resampling.LANCZOS)
    result=Image.new('RGBA',(w,h),(0,0,0,0))
    result.paste(im,(0 if white or record else w-width,0))
    return result
def pack(pixel):
    r,g,b,a=pixel
    if a>=250:
        return 0x8000 | ((r*31+127)//255)<<10 | ((g*31+127)//255)<<5 | (b*31+127)//255
    return ((a*7+127)//255)<<12 | ((r*15+127)//255)<<8 | ((g*15+127)//255)<<4 | (b*15+127)//255
def alpha(v):
    return 255 if v&0x8000 else ((v>>12)&7)*255//7
def pos(start,w,x,y):
    return start+((y//4)*((w+3)//4)+x//4)*32+2*((y%4)*4+x%4)
