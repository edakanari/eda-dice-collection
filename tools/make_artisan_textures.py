"""Original deterministic surface artwork; no reference photos are redistributed."""
from pathlib import Path
import json,math,random,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'textures/artisan';OUT.mkdir(parents=True,exist_ok=True)
N=256;y,x=np.mgrid[0:N,0:N]/N
rng=np.random.default_rng(62010)
def rgb(h):return np.array([int(h[i:i+2],16) for i in (1,3,5)],float)
def save(name,a):Image.fromarray(np.uint8(np.clip(a,0,255)),'RGB').save(OUT/(name+'.png'))
def mix(a,b,t):return rgb(a)[None,None,:]*(1-t[...,None])+rgb(b)[None,None,:]*t[...,None]
noise=rng.normal(0,1,(N,N));cloud=(np.sin(x*18+np.sin(y*12))+np.cos(y*19-x*6)+np.sin((x+y)*27))/6+.5
selected=sys.argv[sys.argv.index('--styles')+1].split(',') if '--styles' in sys.argv else None
for s in json.loads((ROOT/'tools/styles.json').read_text()):
 if s['family']!='artisan' or (selected and s['key'] not in selected):continue
 k=s['key'];d=s['design'];t=cloud.copy()
 if d=='malachite':t=.5+.5*np.sin(np.sqrt((x-.27)**2+(y-.6)**2)*92+np.sin(x*17+y*11)*1.7)
 elif d=='wood':t=np.clip(.48+.23*np.sin((x+np.sin(y*6)*.025)*150+np.sin(y*17)*2)+.12*np.sin(x*480+y*15)+noise*.04,0,1)
 elif d=='bone':t=np.clip(.2+noise*.04+np.sin(x*65+np.sin(y*8)*6)*.04,0,1)
 elif d=='quartz':t=np.clip(cloud*.65+noise*.02,0,1)
 elif d=='steel':t=np.clip(.35+np.sin(y*1100)*.07+noise*.025,0,1)
 elif d=='velvet':t=np.clip(.32+noise*.026,0,1)
 elif d=='cloud':t=np.clip(cloud*.7+.12,0,1)
 elif d=='astral':t=np.clip(cloud*.9,0,1)
 a=mix(s['bodyA'],s['bodyB'],t)
 im=Image.fromarray(np.uint8(a));draw=ImageDraw.Draw(im)
 r=random.Random(k)
 if d in ['quartz','bone']:
  for j in range(12 if d=='quartz' else 5):
   pts=[];xx=r.randrange(N)
   for yy in range(-15,N+15,15):xx+=r.randrange(-12,13);pts.append((xx,yy))
   draw.line(pts,fill=(255,226,238) if d=='quartz' else (163,144,113),width=1)
 if d=='porcelain':
  for j in range(13):
   xx,yy=r.randrange(N),r.randrange(N);ink=(39,82,137) if k=='willow' else (207,191,150)
   draw.arc((xx-18,yy-40,xx+24,yy+50),70,235,fill=ink,width=2)
   for q in range(4):
    cx=xx+int(math.sin(q*1.5)*16);cy=yy+q*7
    draw.ellipse((cx-7,cy-2,cx+5,cy+4),fill=ink)
   for q in range(5):
    dx=int(math.cos(q*math.tau/5)*6);dy=int(math.sin(q*math.tau/5)*6)
    draw.ellipse((xx+dx-3,yy+dy-3,xx+dx+3,yy+dy+3),fill=(221,232,237) if k=='nocturne' else ink)
 if d=='astral':
  for j in range(120):
   xx,yy=r.randrange(N),r.randrange(N);rr=r.choice([.5,.5,1,1.5]);draw.ellipse((xx-rr,yy-rr,xx+rr,yy+rr),fill=r.choice([(255,221,193),(194,220,255),(222,184,239)]))
 if d=='opal':
  # Broad coloured pearl flashes survive renderers that omit glTF thin film.
  palette=np.array([[255,203,104],[255,153,173],[201,145,248],[116,180,255],[86,229,231],[255,222,145]],float)
  phase=np.mod(.04+x*1.05+y*.63+np.sin(y*7-x*4)*.085,1)*5
  low=np.floor(phase).astype(int);frac=phase-low
  a=palette[low]*(1-frac[...,None])+palette[np.minimum(low+1,5)]*frac[...,None]
  milk=.12+.05*np.sin(x*9+y*6)
  a=a*(1-milk[...,None])+np.array([243,246,249])*milk[...,None]
  im=Image.fromarray(np.uint8(np.clip(a,0,255)),'RGB')
  ink_phase=np.mod(x*.72+y*.28,1)*5;low=np.floor(ink_phase).astype(int);frac=ink_phase-low
  ink=palette[low]*(1-frac[...,None])+palette[np.minimum(low+1,5)]*frac[...,None]
  save('opal-ink',ink*.92+np.array([20,20,20]))
 im.save(OUT/(k+'.png'))
 if d=='lava':
  centers=rng.random((15,2));dist=np.sort(np.stack([(x-c[0])**2+(y-c[1])**2 for c in centers]),axis=0)
  seam=np.exp(-np.maximum(dist[1]-dist[0],0)*650);a=mix('#120e16','#ff6a1a',seam)
  save(k,a);save(k+'-emission',np.stack((seam*255,seam**2*90,seam**4*12),axis=-1))
print('Original artisan surface maps ready.')
