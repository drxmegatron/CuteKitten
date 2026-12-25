"""Offline asset build only; end-user runtime uses standard library."""
from pathlib import Path
import math,random,struct,zlib,json,zipfile,time
from PIL import Image
import numpy as np
R=Path(__file__).resolve().parent.parent
sources=sorted((R/'art').rglob('*.png'))+sorted((R/'head_art').rglob('*.png'))
rng=random.Random(73)
sample=[]
body=[p for p in sources if 'gaze' not in p.parts]
eye=[p for p in sources if 'gaze' in p.parts]
for p in rng.sample(body,180)+rng.sample(eye,160):
 a=np.asarray(Image.open(p).convert('RGBA'))
 rgb=a[a[:,:,3]==255,:3]
 if len(rgb):
  sample.append(rgb[np.linspace(0,len(rgb)-1,min(len(rgb),650),dtype=int)])
  c=rgb.astype('int16')
  warm=rgb[(c[:,0]>c[:,2]+25)&(c[:,0]>100)]
  if len(warm):sample.append(warm[np.linspace(0,len(warm)-1,min(len(warm),160),dtype=int)])
samples=np.concatenate(sample)
sample_img=Image.fromarray(samples.reshape(1,-1,3))
q=sample_img.quantize(colors=255,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
palette=q.getpalette()[:765];palette+=palette[:3]
pal=Image.new('P',(1,1));pal.putpalette(palette)
def smooth(a,b,v):
 t=max(0,min(1,(v-a)/(b-a)));return t*t*(3-2*t)
def transform(rgb,style):
 r,g,b=rgb;ch=b-r
 # Bright cool, relatively muted fur; leave dark pupils, gold, warm ears,
 # and vivid eye colour alone. Preserve neutral white highlights.
 mask=smooth(3,15,ch)*smooth(0,10,b-g)*smooth(65,125,b)
 mask*=1-smooth(.46,.69,ch/max(1,b))
 mask*=1-smooth(245,255,min(rgb))
 if style=='purple':target=(r+ch*.28+3,g-ch*.43-5,b+10)
 elif style=='pink':target=(b+8,g-ch*.48-6,g+ch*.30+2)
 elif style=='blue':target=(r-ch*.46-7,g+ch*.09+2,b+(255-b)*.16)
 else:raise ValueError(style)
 return [round(max(0,min(255,x+(y-x)*mask))) for x,y in zip(rgb,target)]
palettes={style:[a for i in range(0,768,3) for a in transform(palette[i:i+3],style)] for style in ('purple','pink','blue')}
def chunk(tag,b):return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b)&0xffffffff)
sig=b'\x89PNG\r\n\x1a\n'
out=R/'coat_art.zip'
errors=[]
with zipfile.ZipFile(out,'w',zipfile.ZIP_STORED) as z:
 z.writestr('palettes.json',json.dumps(palettes,separators=(',',':')))
 for i,p in enumerate(sources):
  im=Image.open(p).convert('RGBA');a=np.asarray(im)
  if np.any((a[:,:,3]!=0)&(a[:,:,3]!=255)):errors.append(str(p));continue
  w,h=im.size
  idx=np.array(im.convert('RGB').quantize(palette=pal,dither=Image.Dither.NONE))
  idx[idx==255]=0;idx[a[:,:,3]==0]=255
  scan=np.zeros((h,w+1),dtype=np.uint8);scan[:,1:]=idx
  png=sig+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,3,0,0,0))+chunk(b'IDAT',zlib.compress(scan.tobytes(),6))+chunk(b'IEND',b'')
  z.writestr(p.relative_to(R).as_posix(),png)
  if i%4000==0:print(i,'/',len(sources),flush=True)
assert not errors,errors[:20]
print('DONE',len(sources),out.stat().st_size,flush=True)
