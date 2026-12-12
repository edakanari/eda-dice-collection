"""Original procedural colour/relief maps and silhouettes, not photo crops."""
from pathlib import Path
import math,random
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'textures/refinements';OUT.mkdir(exist_ok=True)
N=512;y,x=np.mgrid[0:N,0:N]/N
def rgb(h):return np.array([int(h[i:i+2],16) for i in [1,3,5]],float)
def mix(a,b,t):return rgb(a)*(1-t[...,None])+rgb(b)*t[...,None]
def save(k,a):
 im=a if isinstance(a,Image.Image) else Image.fromarray(np.uint8(np.clip(a,0,255)),'RGB');im.save(OUT/(k+'.png'));return im
def noise(seed):
 r=np.random.default_rng(seed);z=np.zeros((N,N))
 for n,w in [(5,.42),(11,.30),(27,.18),(77,.1)]:z+=np.asarray(Image.fromarray(np.uint8(r.random((n,n))*255)).resize((N,N),Image.Resampling.BICUBIC))/255*w
 return z
def stars(im,seed,count=500,colors=None):
 d=ImageDraw.Draw(im);r=random.Random(seed)
 for j in range(count):
  px,py=r.randrange(N),r.randrange(N);rr=r.choice([.5,.7,1,1.3,1.8]);c=r.choice(colors or ['#e8dcff','#a6d6ff','#f0aee8','#b4bbff']);d.ellipse((px-rr,py-rr,px+rr,py+rr),fill=c)
  if j%80==0:d.line((px-4,py,px+4,py),fill=c);d.line((px,py-4,px,py+4),fill=c)
 return im
for k,seed in [('midnight',14),('midnight-cheeky',14),('moon',26),('grove',38),('familiar',51)]:
 z=noise(seed);a=mix('#100b3e' if k.startswith('midnight') else '#472679' if k in ['grove','familiar'] else '#78659f','#7750b8' if k.startswith('midnight') else '#a06cd1' if k in ['grove','familiar'] else '#d3bee8',np.clip(z*1.25-.15,0,1))
 if k.startswith('midnight'):
  ribbon=np.exp(-((y-.42-.18*np.sin(x*5))/.20)**2);a=a*(1-ribbon[...,None]*.38)+mix('#213cb4','#d641b0',z)*ribbon[...,None]*.38
 save(k,stars(Image.fromarray(np.uint8(a)),seed,650 if k.startswith('midnight') else 300))
for k in ['midnight','midnight-cheeky']:
 z=noise(14);ribbon=np.exp(-((y-.42-.18*np.sin(x*5))/.20)**2);a=mix('#030d32','#142365',np.clip(z*1.25-.15,0,1));a=a*(1-ribbon[...,None]*.18)+mix('#11267b','#8f207d',z)*ribbon[...,None]*.18;save(k,stars(Image.fromarray(np.uint8(a)),14,850))
save('twilight',stars(Image.fromarray(np.uint8(mix('#267e99','#9d56bb',np.clip(x*.8+y*.16+noise(16)*.2,0,1)))),16,850,['#ffffff','#d5f7ff','#f4c5ff']))
im=Image.fromarray(np.uint8(mix('#9a5105','#f7c63c',np.clip(noise(7)*1.6-.2,0,1))));d=ImageDraw.Draw(im);r=random.Random(7)
for j in range(260):
 px,py=r.randrange(N),r.randrange(N);w=r.uniform(1,7);d.polygon([(px-w,py),(px,py-w*1.4),(px+w,py),(px+w*.5,py+w)],fill=r.choice(['#ffeab1','#c98614','#f7d75e','#e7a425']))
save('honey',im)
rad=np.sqrt((x-.5)**2+(y-.5)**2);save('tide',stars(Image.fromarray(np.uint8(mix('#32a8b2','#ecb7c6',np.clip(rad*1.7+noise(9)*.13,0,1)))),9,500,['#ffe9b3','#edcf96','#ffffff']))
save('sakura',mix('#efe0eb','#ef9fbf',np.clip(noise(10)*.9,0,1)));save('cotton',mix('#a9deec','#e7acd8',np.clip(noise(17)*1.7-.25,0,1)))
a=mix('#1542b9','#e82c21',np.clip((x-.43)*5,0,1))*(.70+noise(13)[...,None]*.64);save('emberfrost',stars(Image.fromarray(np.uint8(np.clip(a,0,255))),13,430))
palette=np.array([[169,239,248],[255,190,219],[197,170,246],[255,229,146],[159,214,252],[203,175,245]],float);phase=np.mod(x*.8+y*.63+noise(14)*.35,1)*5;i=np.floor(phase).astype(int);t=phase-i;save('opal',(palette[i]*(1-t[...,None])+palette[np.minimum(i+1,5)]*t[...,None])*.8+np.array([246,244,250])*.2)
for k,seed in [('aurora',2),('icefoil',15)]:
 im=Image.new('RGB',(N,N),'#c5e8ee' if k=='icefoil' else '#5498b2');d=ImageDraw.Draw(im);r=random.Random(seed)
 for j in range(240 if k=='icefoil' else 85):
  px,py=r.randrange(N),r.randrange(N);w=r.uniform(4,18 if k=='icefoil' else 50);d.polygon([(px-w,py-w*.7),(px+w,py),(px+w*.15,py+w)],fill=r.choice(['#e9efff','#d8baf3','#ef90c3','#9fd7ee','#d8fafb'] if k=='icefoil' else ['#03acd0','#713abe','#d922ab','#f4bd47','#3287d6','#8d5eda']))
 save(k,stars(im,seed,190,['#ffffff','#e9f8ff']))
grain=np.random.default_rng(26).normal(0,1,(N,N));save('fracture',mix('#b2bfc9','#e4e7e9',np.clip(.50+grain*.045+np.sin(y*2600)*.08+noise(26)*.1,0,1)))
phase=np.sqrt((x-.17)**2+(y-.64)**2)*120+np.sin(x*10+y*13)*3;save('malachite',mix('#053e2d','#3b976c',(.5+.5*np.sin(phase))*.78+noise(30)*.1))
grain=(x+.022*np.sin(y*11)+.025*np.sin(y*5))*210+np.sin(y*19)*2;save('elderwood',mix('#351d14','#9b6036',np.clip(.40+.19*np.sin(grain)+.10*np.sin(grain*2.8)+noise(31)*.20,0,1)))
im=Image.fromarray(np.uint8(mix('#d3b88d','#f0ddad',np.clip(noise(32)*.95,0,1))));d=ImageDraw.Draw(im);r=random.Random(32)
for j in range(13):
 px=r.randrange(N);pts=[]
 for py in range(-20,N+30,22):px+=r.randrange(-12,13);pts.append((px,py))
 d.line(pts,fill='#a78c68',width=1)
save('ivory',im);save('terrarium',mix('#15442b','#7ca858',noise(36)))
def bolts(seed,color,base):
 im=Image.new('RGB',(N,N),base);d=ImageDraw.Draw(im);r=random.Random(seed)
 for j in range(9):
  px,py=r.randrange(N),r.randrange(N);pts=[(px,py)]
  for q in range(6):px+=r.randrange(-50,51);py+=r.randrange(15,60);pts.append((px,py))
  d.line(pts,fill=color,width=2)
  for q in [2,4]:xx,yy=pts[q];d.line([(xx,yy),(xx+r.randrange(-40,41),yy+25),(xx+r.randrange(-65,66),yy+45)],fill=color,width=1)
 return im
im=bolts(37,'#d7f3ff','#1d2158');save('stormglass',Image.blend(im,im.filter(ImageFilter.GaussianBlur(4)),.25));save('stormglass-emission',bolts(37,'#8cceff','#000000'))
im=bolts(38,'#ff811e','#17131c');d=ImageDraw.Draw(im);r=random.Random(38)
for j in range(6):
 px,py=r.randrange(N),r.randrange(N);pts=[(px,py)]
 for q in range(8):px+=r.randrange(-45,46);py+=r.randrange(-45,46);pts.append((px,py))
 d.line(pts,fill='#dc4c0e',width=3)
save('obsidian',im);a=np.asarray(im).copy();a[a[:,:,0]<100]=0;save('obsidian-emission',a);save('velvet',mix('#210735','#4b1c67',np.clip(.35+noise(39)*.60+np.random.default_rng(39).normal(0,1,(N,N))*.05,0,1)))
for k,amp in [('fracture',.14),('elderwood',.24),('ivory',.09),('obsidian',.20),('velvet',.04)]:
 a=np.asarray(Image.open(OUT/(k+'.png')).convert('L'))/255;dy,dx=np.gradient(a);n=np.stack([-dx*amp*35,-dy*amp*35,np.ones_like(dx)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True);save(k+'-normal',(n*.5+.5)*255)
def icon():return Image.new('RGBA',(N,N))
def poly(d,pts):d.polygon([(x*N,y*N) for x,y in pts],fill='white')
def ellipse(d,b):d.ellipse(tuple(v*N for v in b),fill='white')
def line(d,pts,w=8):d.line([(x*N,y*N) for x,y in pts],fill='white',width=w,joint='curve')
im=icon();d=ImageDraw.Draw(im);ellipse(d,(.44,.16,.58,.30));poly(d,[(.5,.29),(.44,.48),(.34,.61),(.68,.61),(.55,.40)]);line(d,[(.48,.32),(.35,.39),(.28,.31)],13);line(d,[(.55,.35),(.69,.43),(.75,.33)],13);line(d,[(.45,.59),(.43,.76),(.32,.84)],13);line(d,[(.57,.59),(.63,.73),(.75,.76)],12)
for pts in [[(.45,.40),(.14,.13),(.20,.35),(.29,.48)],[(.45,.45),(.20,.45),(.28,.58)],[(.56,.4),(.89,.12),(.82,.39),(.67,.49)],[(.57,.45),(.84,.46),(.72,.60)]]:poly(d,pts)
save('fairy-icon',im)
im=icon();d=ImageDraw.Draw(im);ellipse(d,(.36,.42,.65,.83));ellipse(d,(.37,.26,.65,.53));poly(d,[(.37,.40),(.35,.12),(.47,.27),(.56,.27),(.68,.11),(.65,.42)]);line(d,[(.53,.79),(.68,.83)]+[(.69+math.cos(math.pi*.15+i/39*math.pi*1.65)*.17,.65+math.sin(math.pi*.15+i/39*math.pi*1.65)*.19) for i in range(40)],25)
for sign in [-1,1]:
 for dy in [-.02,.02]:line(d,[(.51+sign*.09,.44),(.51+sign*.24,.43+dy)],4)
save('cat-icon',im)
im=icon();d=ImageDraw.Draw(im);ellipse(d,(.37,.30,.63,.75));ellipse(d,(.40,.17,.60,.37));ellipse(d,(.12,.27,.39,.57));ellipse(d,(.61,.27,.88,.57))
for yy in [.42,.53,.64]:d.line((.38*N,yy*N,.62*N,yy*N),fill=(0,0,0,0),width=13)
for sign in [-1,1]:
 line(d,[(.5+sign*.06,.22),(.5+sign*.14,.09),(.5+sign*.20,.11)],8)
 for yy in [.38,.49,.60]:line(d,[(.5+sign*.11,yy),(.5+sign*.24,yy+.08),(.5+sign*.28,yy+.18)],8)
poly(d,[(.45,.73),(.55,.73),(.5,.86)]);save('bee-icon',im)
print('Authored maps and larger silhouettes ready.')
blossoms=np.asarray(Image.open(ROOT/'textures/collection/sakura.png').convert('RGBA')).copy();c=blossoms[:,:,:3].astype(float);mask=(c[:,:,0]>c[:,:,1]*.95)&(c[:,:,0]>c[:,:,2]*.97)&(c[:,:,1]>150)&(blossoms[:,:,3]>0);c[mask]*=[1,.72,.91];blossoms[:,:,:3]=np.uint8(np.clip(c,0,255));save('pink-blossoms',Image.fromarray(blossoms,'RGBA'))
