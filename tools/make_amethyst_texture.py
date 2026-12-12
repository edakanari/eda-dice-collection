"""Original seamless-looking mineral bands and fine surface relief for UVs."""
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'textures/collection';N=512
y,x=np.mgrid[0:N,0:N]/N
phase=y*5.5+abs(x-.5)*2.1+.08*np.sin(x*25+y*6)+.025*np.sin(x*91+y*17)
wave=.5+.5*np.cos(phase*np.pi*2)
deep=np.array([72,25,128]);lilac=np.array([180,122,218]);a=deep+(lilac-deep)*wave[...,None]
seam=np.exp(-((np.mod(phase+.03,1)-.025)/.028)**2)
a=a*(1-seam[...,None]*.82)+np.array([233,215,246])*seam[...,None]*.82
grain=np.random.default_rng(303123).normal(0,1.1,(N,N,1));a+=grain
Image.fromarray(np.uint8(np.clip(a,0,255))).save(OUT/'amethyst-mineral.png')
height=wave*.014+seam*.018;dy,dx=np.gradient(height);normal=np.stack([-dx*18,-dy*18,np.ones_like(dx)],-1);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
Image.fromarray(np.uint8(np.clip((normal*.5+.5)*255,0,255))).save(OUT/'amethyst-mineral-normal.png')
print('Amethyst mineral maps written.')
