"""Original procedural artwork, emblems and glitter maps for the collection."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np,math,random
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'textures/collection';OUT.mkdir(parents=True,exist_ok=True)
S=1024
def canvas():
    im=Image.new('RGBA',(S,S));return im,ImageDraw.Draw(im)
def save(im,name):im.resize((512,512),Image.Resampling.LANCZOS).save(OUT/(name+'.png'))
def xy(p):return (p[0]*S,p[1]*S)
def ellipse(d,box,fill):d.ellipse(tuple(v*S for v in box),fill=fill)
def line(d,points,fill,width=3):d.line([xy(p) for p in points],fill=fill,width=width,joint='curve')
def bezier(d,p0,p1,p2,p3,fill,width=3):
    pts=[]
    for i in range(45):
        t=i/44;pts.append(tuple((1-t)**3*p0[k]+3*(1-t)**2*t*p1[k]+3*(1-t)*t*t*p2[k]+t**3*p3[k] for k in (0,1)))
    line(d,pts,fill,width)
white=(255,255,255,255);black=(9,6,18,255)
# Nat-20 symbols are original drawings, never crops of the reference photographs.
im,d=canvas();ellipse(d,(.19,.12,.81,.88),white);d.ellipse((.40*S,.06*S,.95*S,.76*S),fill=(0,0,0,0));save(im,'moon')
im,d=canvas();ellipse(d,(.39,.37,.61,.77),white);ellipse(d,(.42,.25,.58,.42),white)
ellipse(d,(.15,.35,.4,.58),white);ellipse(d,(.6,.35,.85,.58),white)
line(d,[(.47,.29),(.42,.13)],white,18);line(d,[(.53,.29),(.58,.13)],white,18)
ellipse(d,(.39,.1,.45,.16),white);ellipse(d,(.55,.1,.61,.16),white)
for y in [.46,.55,.64]:line(d,[(.4,y),(.6,y)],(0,0,0,0),15)
d.polygon([xy(p) for p in [(.45,.74),(.55,.74),(.5,.86)]],fill=white);save(im,'bee')
im,d=canvas();ellipse(d,(.28,.42,.72,.76),white)
for side in [-1,1]:
    for i in range(3):line(d,[(.5+side*.2,.50+i*.07),(.5+side*.34,.48+i*.10),(.5+side*.42,.43+i*.14)],white,20)
    bezier(d,(.5+side*.17,.45),(.5+side*.34,.36),(.5+side*.38,.2),(.5+side*.25,.14),white,28)
    x=.5+side*.27;ellipse(d,(x-.09,.11,x+.09,.29),white)
    d.polygon([xy(p) for p in [(x,.1),(x+.035,.21),(x+.10,.07)]],fill=(0,0,0,0))
for x in [.43,.57]:line(d,[(x,.47),(x,.35)],white,15);ellipse(d,(x-.025,.32,x+.025,.37),white)
save(im,'crab')
im,d=canvas();cx=cy=.5
for i in range(16):
    a=i*math.tau/16;pts=[]
    for r,da in [(.29,-.10),(.46,.02),(.32,.1)]:pts.append(xy((cx+math.cos(a+da)*r,cy+math.sin(a+da)*r)))
    d.polygon(pts,fill=white)
d.ellipse((.19*S,.19*S,.81*S,.81*S),outline=white,width=27)
pent=[(.5+math.cos(-math.pi/2+i*math.tau/5)*.23,.5+math.sin(-math.pi/2+i*math.tau/5)*.23) for i in range(5)]
line(d,[pent[i] for i in [0,2,4,1,3,0]],white,23);save(im,'sigil')

def branch(d,seed=1):
    rng=random.Random(seed)
    bezier(d,(.02,.91),(.36,.8),(.67,.83),(.98,.47),black,30)
    for i in range(7):
        x=.18+i*.105;y=.88-i*.04
        bezier(d,(x,y),(x-.04,y-.07),(x+.02,y-.2),(x+.02,y-.31),black,9)
        for k in range(3):
            yy=y-.10-k*.065
            d.polygon([xy(p) for p in [(x+.02,yy),(x-.04,yy-.035),(x-.08,yy-.02),(x-.025,yy+.02)]],fill=black)
            d.polygon([xy(p) for p in [(x+.02,yy-.025),(x+.075,yy-.07),(x+.11,yy-.06),(x+.07,yy-.015)]],fill=black)
im,d=canvas();branch(d)
# Sitting cat silhouette, pointed ears, chest and a curved tail.
ellipse(d,(.35,.54,.62,.85),black);ellipse(d,(.36,.39,.57,.60),black)
d.polygon([xy(p) for p in [(.36,.46),(.36,.32),(.435,.40),(.515,.38),(.57,.30),(.57,.49)]],fill=black)
bezier(d,(.55,.8),(.91,.91),(.88,.49),(.72,.63),black,37)
line(d,[(.39,.55),(.28,.53)],black,5);line(d,[(.4,.57),(.27,.58)],black,5)
save(im,'cat')
im,d=canvas();branch(d,2)
# Two different mushrooms and a small winged woodland figure.
for x,y,w,h in [(.2,.81,.2,.22),(.73,.70,.25,.34),(.9,.83,.13,.2)]:
    d.rounded_rectangle((int((x-.025)*S),int((y-h*.55)*S),int((x+.025)*S),int(y*S)),radius=8,fill=black)
    ellipse(d,(x-w/2,y-h,x+w/2,y-h*.55),black)
ellipse(d,(.42,.53,.48,.60),black)
d.polygon([xy(p) for p in [(.45,.59),(.52,.77),(.35,.77)]],fill=black)
line(d,[(.43,.75),(.4,.86)],black,13);line(d,[(.46,.75),(.5,.85)],black,13)
line(d,[(.45,.62),(.36,.58),(.33,.51)],black,13)
for box in [(.30,.54,.43,.67),(.43,.53,.59,.68)]:ellipse(d,box,black)
save(im,'grove')
im,d=canvas();rng=random.Random(44)
for x,y,scale in [(.23,.26,.15),(.76,.65,.19),(.2,.8,.13),(.80,.18,.12),(.48,.48,.09)]:
    bezier(d,(x-.13,y+.25),(x-.04,y+.12),(x-.04,y+.05),(x,y),(137,134,77,230),5)
    for i in range(5):
        a=i*math.tau/5-math.pi/2;px=x+math.cos(a)*scale*.57;py=y+math.sin(a)*scale*.57
        ellipse(d,(px-scale*.47,py-scale*.47,px+scale*.47,py+scale*.47),(255,238,217,250))
        for j in range(4):
            aa=a+(j-1.5)*.18
            line(d,[(x,y),(x+math.cos(aa)*scale*.78,y+math.sin(aa)*scale*.78)],(213,76,111,210),3)
    ellipse(d,(x-scale*.12,y-scale*.12,x+scale*.12,y+scale*.12),(235,154,98,255))
    for side in [-1,1]:
        d.polygon([xy(p) for p in [(x-.07,y+.15),(x-.15,y+.14),(x-.19,y+.04),(x-.1,y+.08)]],fill=(151,167,100,230))
save(im,'sakura')
# Subtle sparkling core map: smooth cloud structure plus very fine reflective grain.
n=512;rng=np.random.default_rng(221202)
cloud=np.zeros((n,n))
for size,w in [(8,.38),(16,.28),(32,.18),(64,.10)]:
    im=Image.fromarray(np.uint8(rng.random((size,size))*255)).resize((n,n),Image.Resampling.BICUBIC)
    cloud+=np.asarray(im)/255*w
grain=rng.random((n,n));p=np.clip(.42+cloud*.55+(grain>.977)*.4,0,1)
rgb=np.uint8(np.stack([p,p,p],-1)*255);Image.fromarray(rgb).save(OUT/'core-cloud.png')
height=(rng.random((n,n))>.965).astype(float)*.04
dy,dx=np.gradient(height);normal=np.stack([-dx*9,-dy*9,np.ones((n,n))],-1);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
Image.fromarray(np.uint8((normal*.5+.5)*255)).save(OUT/'core-normal.png')
print('Collection textures and original emblems generated.')
