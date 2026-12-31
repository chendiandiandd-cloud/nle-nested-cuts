from functools import lru_cache
import io
import json
from PIL import Image, ImageOps, ImageFont,ImageDraw

@lru_cache(maxsize=1)
def timing(assets):
    return json.loads((assets/'plan.json').read_text(encoding='utf8'))


@lru_cache(maxsize=36)
def label(assets,t,w,h,color,rotate):
    font=ImageFont.truetype(str(assets/'font.ttf'),130)
    l,b,r,u=font.getbbox(t)
    a=Image.new('L',(max(1,r-l),max(1,u-b)))
    ImageDraw.Draw(a).text((-l,-b),t,fill=255,font=font)
    a=a.resize((w,h),Image.Resampling.LANCZOS)
    if rotate:a=a.transpose(Image.Transpose.ROTATE_270)
    im=Image.new('RGBA',a.size,color);im.putalpha(a)
    return im
def caption(out,assets,s,x,y,w,h,color='white',rotate=False):
    if not s.strip():return
    ink=label(assets,s,w,h,color,rotate)
    out.paste(ink,(int(x-ink.width/2),int(y-ink.height/2)),ink)

@lru_cache(maxsize=8)
def decor(assets,n):
    return Image.open(assets/('type%d.png'%n)).convert('RGBA').resize((612, 960), Image.Resampling.LANCZOS)

def frame(ip,n):
    return ip.at(n) if hasattr(ip,'at') else ip
def cover(im,w,h,ax=.5,ay=.5,zoom=1):
    u,v=im.size;k=max(w/u,h/v)*zoom
    a,b=w/k,h/k
    x=max(0,min(u-a,u*ax-a/2));y=max(0,min(v-b,v*ay-b/2))
    return im.resize((w,h),Image.Resampling.BICUBIC,(x,y,min(u,x+a),min(v,y+b)))

from PIL import ImageFilter, ImageEnhance
import math
def render(f,images,cfg,assets):
    plan=timing(assets);out=Image.new('RGB',(612,960))
    words=cfg['words'];mono=7<=f<13 or 32<=f<43 or 61<=f<69
    default=words==json.loads((assets/'config.json').read_text(encoding='utf8'))['words']
    def stamp(i):
        art=decor(assets,i);out.paste(art,(0,0),art)
    def txt(j,x,y,w,h,col='white',rot=False):
        caption(out,assets,words[j],x,y,w,h,col,rot)
    for i,(k,n,x,y,w,h,mode,side,focus,zoom) in enumerate(plan['layers'][f]):
        src=frame(images[k],n)
        if not w or not h:continue
        cw,ch=(h,w) if side else (w,h)
        if mode=='spin':
            deg=(f-418)*17;a=math.radians(deg)
            z=abs(math.cos(a))+960/612*abs(math.sin(a))+.095
            im=cover(src,cw,ch,*focus).rotate(deg,Image.Resampling.BICUBIC,expand=True)
            im=ImageOps.fit(im,(cw,ch),bleed=max(0,min(.49,(1-1/z)*.5))).filter(ImageFilter.GaussianBlur(3.4))
        else:
            im=cover(src,cw,ch,*focus,zoom=zoom)
            if mode=='blur':im=im.filter(ImageFilter.GaussianBlur(10))
        if side:im=im.transpose(Image.Transpose.ROTATE_270)
        if mono:im=im.convert('L').convert('RGB')
        out.paste(im,(x,y))
        if i==0:
            if f in (79,81,83,85):out=ImageEnhance.Brightness(out).enhance(.267)
            if mono:
                if default:stamp(1 if 32<=f<43 else 0)
                elif 32<=f<43:
                    txt(13,305,22,382,195,'#9e0c21',True);txt(14,305,937,430,195,'#9e0c21',True)
                else:
                    txt(0,306,525,584,866,'#9e0c21')
                    for j in range(4):txt(j+1,306,339+153*j,[478,304,234,296][j],[130,126,123,108][j])
    if 143<=f<=158:
        src=frame(images[2],30+f-143)
        a,b=plan['track'][f-143];mid=[(x+y)/2 for x,y in zip(a,b)]
        w,h=(512,212) if f<152 else (612,468)
        scale=(219 if f<152 else 375)/(b[0]-a[0])/src.width
        x0=mid[0]*src.width-w/scale/2;y0=mid[1]*src.height-(h/2+33)/scale
        crop=src.transform((w,h),Image.Transform.AFFINE,(1/scale,0,x0,0,1/scale,y0),Image.Resampling.BICUBIC)
        out.paste(crop,(306-w//2,527-h//2))
        if default:stamp(2 if f<152 else 3)
        else:
            if f<152:
                caption(out,assets,'(',16,527,30,151);caption(out,assets,')',596,527,30,151)
            txt(12,115,716,153,35)
    if 290<=f<318 or 327<=f<345:
        if default and f>=294:stamp(4 if f<318 else 5)
        else:
            out=ImageEnhance.Brightness(out).enhance(.69)
            if f<318:
                for j in range(3):
                    if f>=290+j*2:txt(j+5,[285,212,289][j],[503,674,740][j],[65,57,56][j],[37,34,34][j])
            else:
                for j in range(4):txt(8+j,306,397+j*69,[193,52,181,138][j],39)
    return out
