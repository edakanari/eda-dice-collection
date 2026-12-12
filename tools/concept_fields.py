"""Continuous object-space pigments, stone, heat and grain sampled on the actual polyhedra."""
import math
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from PIL import Image
from build_auxiliary import unit
from refine_playability import add_texture
from build_organic import colour
rng=np.random.default_rng(62931)
lut=rng.normal(size=(48,48,48)).astype('f')
def sat(x):return np.clip(x,0,1)
def rand(p,scale,seed=0):
 a=np.moveaxis(p*scale+np.array([13.6+seed,16.2+seed*2.712,27.8-seed*.43]),-1,0)
 return map_coordinates(lut,a,order=1,mode='grid-wrap',prefilter=False)
def blend(a,b,t):
 if isinstance(a,str):a=colour(a)
 if isinstance(b,str):b=colour(b)
 return a+(b-a)*sat(t)[...,None]
def gradient(t,*cols):
 rgb=np.stack([colour(c) for c in cols])
 v=sat(t)*(len(cols)-1);i=np.minimum(len(cols)-2,v.astype('i'))
 return blend(rgb[i],rgb[i+1],v-i)
def soft(x):return sat(x)**2*(3-2*sat(x))
def noise(p):
 q=p+.094*np.sin(5*p[...,[2,0,1]]+np.cos(p[...,[1,2,0]]*3))+.036*np.sin(p[...,[1,2,0]]*14)
 return .53*rand(q,3.6)+.28*rand(q,8,1)+.19*rand(q,18,5)+.095*rand(q,37,8)+.065*rand(q,81,9)
def seeds(seed,n):
 g=np.random.default_rng(seed);return cKDTree(unit(g.normal(size=(n,3)))*g.uniform(.78,1.01,(n,1)))
rifts=seeds(6381,31);bone=seeds(123,38);ice=seeds(411,127)
def vor(p,tree):
 d,i=tree.query(p,k=2);return d[...,1]-d[...,0],i[...,0]
def heat(p):
 q=p+.036*np.sin(p[...,[1,2,0]]*11.5)+.012*np.cos(29*p[...,[2,0,1]])+.005*np.sin(58*p)
 f,_=vor(q,rifts)
 return f
def flecks(p,strength=1):
 s=rand(p,95,3);t=rand(p,36,19)
 return strength*(soft((s-1.25)*1.9)+.88*soft((t-1.53)*2))
def field(key,p,loc,face,u,v):
 x,y,z=np.moveaxis(loc,-1,0);a,b,c=np.moveaxis(p,-1,0)
 n=noise(p);fine=rand(p,142,4);hue=rand(p,5.1,7)
 t=.5+n*.7
 d=np.hypot(u*1.1,v);outer=soft((d-.23)*3)
 f=flecks(p)
 bump=np.zeros_like(x)
 if key=='aurora':
  cut,ix=vor(p+.04*np.cos(p*4),ice)
  col=gradient(.51+.26*np.sin(x*6.2-y*4+z*2.3+hue*1.3)+n*.24+.12*np.sin(ix*25.3),'#0d347b','#0fb4f4','#6152cf','#f540a5','#ffe084')
  col=blend(col,'#b4ffff',.43*soft(1-cut*40))
  col*= (.52+.50*outer+.35*n+.2*f)[...,None]
 elif key in ('midnight','midnight-cheeky','moon'):
  a0=.42+y*.24-.13*x+.93*n+.24*np.sin(x*6-y*4+z*2.5)
  col=gradient(a0,*(['#272349','#584786','#9777b8','#e0c8ec'] if key=='moon' else ['#070924','#18156a','#0759bc','#7538bc','#c93dcb'] if key=='midnight' else ['#090726','#1a155a','#452483','#1477c7','#ce2fc3']))
  col*= (.65+.30*outer+.10*fine)[...,None]
  col+=soft((rand(p,86,6)-.71)*3.1)[...,None]*np.array([.76,.75,1.16])*(.64 if key=='moon' else 1.13)
  col+=f[...,None]*blend('#e797ff','#8cecff',hue+.5)*(.68 if key=='moon' else 1.16)
 elif key=='honey':
  col=gradient(.59+.66*n+.18*np.sin(x*11.7+y*7+3*n),'#672003','#c15a03','#ffab11','#ffde56')
  col=blend(col,'#ffe977',.3*(1-outer)+.64*f)
 elif key in ('grove','familiar'):
  col=gradient(.37+.45*n+.11*hue+.52*(1-outer),*(['#201039','#632b95','#c46bf2','#fac7fe'] if key=='grove' else ['#100d2a','#402779','#9262bf','#f5b9eb']))
  col=blend(col,'#eda3fe' if key=='grove' else '#cc88f4',.77*soft(1-np.hypot(x,y)*2.15))
  col+=f[...,None]*np.array([.45,.31,.6])
 elif key=='tide':
  edge=soft((np.sqrt(x*x+y*y)+n*.17-.39)*3.4)
  col=blend(gradient(t,'#00254f','#037883','#2bbed1'),gradient(t,'#ad4c6e','#fa919d','#ffe2bc'),edge)
  col+=f[...,None]*np.array([.83,.65,.41])
 elif key=='sakura':
  col=gradient(.43+n*.72+.18*y,'#8b0e3e','#e04488','#f477a4','#ffcede')
 elif key=='emberfrost':
  tx=.5+x*.96+.10*n+.045*hue
  col=gradient(tx,'#073fc5','#16a4ff','#c2e1ff','#ffd3bd','#ff4d21','#b21109')
  col=blend(col,'#e6d4fb',.22*(1-outer))
  col*=np.maximum(.45,.88+.28*n+.07*fine+.24*f)[...,None]
 elif key=='opal':
  ph=.52*x+.35*y-.29*z+n*.21+hue*.06
  waves=.5+.5*np.cos(math.tau*(ph[...,None]+np.array([.00,.34,.66])))
  col=.43+.56*waves
  col=blend(col,'#fffaf8',.07+.19*soft(.5+1.3*n))
  col+=.055*f[...,None]+.15*(np.maximum(0,np.cos(8*ph+2*n))**12)[...,None]
  col+=.27*soft((hue-.42)*3)[...,None]*np.roll(waves,1,axis=-1);bump=.00055*fine
 elif key=='icefoil':
  col=gradient(t,'#123553','#237eab','#85ccdf','#cdf3fa')
  col=blend(col,'#ed3479',soft((rand(p,14,8)-.75)*2.6))
  col+=f[...,None]*.73+.71*soft((rand(p,111,5)-.83)*2.9)[...,None]
 elif key=='twilight':
  col=blend(gradient(t,'#05346a','#0d9bb5','#4ee5e3'),gradient(t,'#351879','#8037cd','#efa1fc'),soft(.51+.89*x+.24*n+.22*y))
  col+=f[...,None]*.84+.74*soft((rand(p,111,5)-.85)*2.7)[...,None]
 elif key=='cotton':
  col=gradient(.48+.26*np.sin(10*y+3*x+z*7+n*1.5)+.22*np.cos(6*x-3*y+z*8)+.21*n,'#349edd','#7bdbff','#ada1ea','#ff8cc3','#ffe7ed')
 elif key=='fracture':
  g=rand(p,11.1,11)
  col=gradient(.65+.19*n+.17*g+.045*np.sin(a*190+b*35),'#342841','#72769e','#b8bacf','#efe6e1')
  f0,_=vor(p+.019*np.cos(p[...,[2,0,1]]*9),bone)
  col=blend(col,'#210e2d',soft(1-f0/.038)*.98)
  tint=.12+.84*(.50+.50*np.cos((x*9+y*6+z*4)[...,None]+[0,2.1,4.19]))**2
  col=blend(col,tint,soft(1-f0/.025))
  bump=.005*fine+.01*np.sin(a*190+b*36)-.29*soft(1-f0/.037)
 elif key=='cathedral':
  col=gradient(.39+.23*n+.12*hue+.26*np.sin(v*6+u*4.2),'#130d3d','#382372','#9128c4','#ec69ea','#63d6ff')
  col*= (.62+.38*outer)[...,None]
 elif key=='malachite':
  q=p+.055*np.sin(p[...,[1,2,0]]*4+.35*hue[...,None])
  dr=np.linalg.norm((q+[.64,-.11,-.28])*[.81,1,.95],axis=-1)
  phase=dr*34+np.sin(dr*12)+.15*rand(p,9,1)
  band=.36+.16*np.cos(phase)+.08*np.cos(phase*2.06)+.14*np.sin(phase*3)+.22*np.sin(phase*.36)+n*.1
  col=gradient(band,'#021815','#034634','#00634b','#22a074','#9adaa8')
  bump=.024*band+.0015*fine
 elif key=='elderwood':
  dr=np.hypot(.85*(x+.3)+.08*np.sin(3*y),.52*z+.14*np.sin(2.3*y)+.05*n)
  phase=dr*46+.8*np.sin(y*4)+n*.7
  band=.38+.12*np.cos(phase)+.07*np.sin(phase*1.94)+.045*fine+.055*np.cos(3*phase)+.17*n
  col=gradient(band,'#1b0b08','#492113','#793819','#ac6334','#d4965c');bump=.17*band+.012*fine
 elif key=='ivory':
  f0,_=vor(p+.043*np.cos(p[...,[2,0,1]]*8)+.023*n[...,None]+.006*hue[...,None],bone)
  fracture=soft(1-f0/.022)*soft(.55+.68*hue+.28*n)*(.23+.77*outer)
  col=gradient(.65+n*.52+fine*.047,'#a57443','#d8ac71','#efc58e','#fff0cd')
  col=blend(col,'#542415',sat(fracture*1.6));bump=.006*fine-.16*fracture
 elif key=='terrarium':
  col=gradient(.39-.39*y+.6*n+.17*hue,'#08150e','#324717','#81aa23','#c8e776')
  col+=f[...,None]*np.array([.27,.38,.04])
 elif key=='stormglass':
  col=gradient(.32+.55*n+.18*hue,'#030823','#091255','#25379e','#4f4ecb')
  col+=f[...,None]*.17
 elif key=='obsidian':
  diff=heat(p);hot=soft(1-diff/(.028+.012*t));fringe=np.exp(-diff*33)
  crust=gradient(.37+n*.52+fine*.087,'#09090f','#251e23','#4b4042','#614533')
  col=blend(crust,'#fa2602',fringe*.88)
  col=blend(col,'#ffba19',hot*.99)
  bump=.042*fine+.12*n-.52*fringe
 elif key=='velvet':
  col=gradient(.26+.39*n+.135*fine+.16*d,'#1d062c','#310747','#58136d','#8b47b1')
  bump=.032*fine+.016*rand(p,80,11)
 else: raise ValueError(key)
 return sat(col),bump

def atlas(key,kind,info,vertices,radius,basis,cache=None):
 tile=192 if kind=='d20' else 160 if kind in ('d6','d4') else 128
 grid=math.ceil(math.sqrt(len(info['faces'])));size=grid*tile
 frames=[];pimg=cache/(key+'-'+kind+'.npz') if cache else None
 stored=pimg and pimg.exists()
 if not stored:
  body=np.zeros((size,size,3),np.uint8);normals=np.zeros_like(body);normals[:]=[128,128,255]
  u,v=np.meshgrid(np.linspace(-.025,1.025,tile),np.linspace(-.025,1.025,tile))
 for i,face in enumerate(info['faces']):
  poly=vertices[face['indices']];centre=poly.mean(0);right=np.array(face['right']);up=np.array(face['up']);normal=np.array(face['normal'])
  local=np.column_stack([(poly-centre)@right,(poly-centre)@up]);lo=local.min(0);span=local.max(0)-lo
  ix=(i%grid)*tile;iy=(i//grid)*tile;frames.append((centre,normal,right,up,lo,span,ix,iy))
  if stored:continue
  coords=lo+np.stack([u,v],-1)*span
  pts=(centre+coords[...,0,None]*right+coords[...,1,None]*up)/radius
  a,b=coords[...,0]/(.5*span[0]),coords[...,1]/(.5*span[1])
  loc=pts@basis
  col,height=field(key,pts,loc,face,a,b)
  if key=='stormglass':
   x,y,z=np.moveaxis(loc,-1,0)
   wave=.045*rand(pts,6,10)+.042*rand(pts,11,5)+.022*rand(pts,24,6)+.009*rand(pts,49,3)
   fork=np.minimum(abs(x+.25*z+.23*y+wave+.10*np.sin(4.5*y)),abs(.68*y-.7*x+.14*z+.39+wave))
   side=np.minimum(abs(.35*x+.28*y-.5*z+.57+wave),abs(.34*x+.47*y+.65*z-.22+wave))
   lightning=np.minimum(fork,side*1.4)
   fade=.18+.82*soft((np.hypot(a,b)-.23)*3.1)
   col+=np.exp(-lightning[...,None]*25)*np.array([.19,.34,1.6])*fade[...,None]
   col+=soft(1-lightning[...,None]/.018)*np.array([1.35,1.45,1.4])*fade[...,None]
  body[iy:iy+tile,ix:ix+tile]=np.uint8(sat(col)*255+.5)
  dy,dx=np.gradient(height);nm=unit(np.stack([-dx*5,-dy*5,np.ones_like(dx)],axis=-1))
  normals[iy:iy+tile,ix:ix+tile]=np.uint8((nm*.5+.5)*255+.5)
 if stored:
  with np.load(pimg) as a:body=a['body'];normals=a['normals']
 elif pimg:np.savez(pimg,body=body,normals=normals)
 return body,normals,frames,size,tile
