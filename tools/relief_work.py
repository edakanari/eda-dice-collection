"""Cut and cast details of the approved revision. Coordinate system follows the scored face."""
import numpy as np,math
from organic_shapes import geometry,frame
from refine_playability import rgb
from build_auxiliary import unit
TAU=math.tau
def oval(s,n,p,scale,m,colour='#ffffff',spin=0,seg=12,rings=7,bump=.025):
 s.sphere(n,p,scale,colour,m,segments=seg,rings=rings,bump=bump)
 if spin:
  sn,cs=math.sin(spin),math.cos(spin)
  mat=np.array([[cs,sn,0],[-sn,cs,0],[0,0,1]])
  a=s.parts[n][-1][0];a['POSITION']=(a['POSITION']-p)@mat+p;a['NORMAL']=a['NORMAL']@mat
def bee(s,z):
 black=s.mat('Jet','#110905',.58);gold=s.mat('PollenGold','#ffb422',.34,.16,emit=.13)
 def dot(x,y,w,h,angle=0,dh=0,mat=black,d=1):
  oval(s,'Bee',np.array([x,y,z+dh]),[w,h,d],mat,spin=angle,seg=19,rings=9)
 def pen(pts,rad=.95,mat=black,z0=1.2):
  s.tube('BeeLines',[(x,y,z+z0) for x,y in pts],rad,mat,6)
 for side in (-1,1):
  dot(13*side,6,11.6,4.9,side*.42,.2)
  dot(11.6*side,-.1,8.6,3.2,side*-.17,.22)
  pen([(side*6,4),(side*13,7),(side*20,9)],.57,gold,1.23)
  pen([(side*7,2),(side*12,3),(side*16,6)],.43,gold,1.23)
  pen([(side*1.8,11),(side*3,15),(side*6,17)])
  dot(6*side,17,1.1,1.1)
  for i in range(3):
   pen([(3*side,3-4*i),((8+.5*i)*side,-.8-4*i),((14-1.7*i)*side,-7-4.5*i)],1.13)
 dot(0,-7.1,6.25,10.3,0,.63,black,1.6);dot(0,4.4,6.35,6.7,0,1.2,black,1.6);dot(0,11.6,4.4,3.7,0,1.2)
 for y,w in [(-3.5,5.5),(-8,5.9),(-12.3,4.95)]:
  pen([(-w,y),(-w*.5,y-.9),(0,y-1),(w*.5,y-.9),(w,y)],1.04,gold,2.22)
 pen([(0,-16),(0,-20)],1.28)
def wild(s,z,k):
 jet=s.mat('ShadowTwigs','#12081e',.78)
 def branch(pts,rad):s.tube('Twigs',[(x,y,z+.15) for x,y in pts],rad,jet,6)
 def leaf(x,y,ang,w=3.5,h=1.3):
  oval(s,'Leaves',np.array([x,y,z+.4]),[w,h,.65],jet,spin=ang,seg=8,rings=4)
 if k=='familiar':branch([(-40,-25),(-30,-20),(-19,-18),(-9,-16),(5,-16),(19,-13),(25,-13),(37,-9)],2.55)
 for a in (-1,1):
  y0=-19 if k=='grove' or a==-1 else -13
  branch([(a*39,y0-7),(a*36,y0),(a*34,-10),(a*29,-6),(a*27,1),(a*21,9),(a*20,15)],1.77)
  branch([(a*30,-8),(a*24,-4),(a*17,-2)],.94)
  branch([(a*27,1),(a*28,5),(a*26,10)],1.05)
  branch([(a*21,9),(a*15,14),(a*14,19)],.88)
  for x,y,ang in [(20,17,1.1),(17,13,.1),(16,18,.98),(26,8,1.64),(26,3,.19),(21,-3,.37),(17,-.5,-1.4),(33,-8,1.36),(32,-12,-.53)]:
   leaf(a*x,y,ang*a)
  if k=='grove':
   for x,y,r in [(22,-11,5.8),(32,-16,3.7)]:
    branch([(x*a,-23),((x+1)*a,y-4),(x*a,y)],1.48)
    leaf(a*x,y,.06*a,r,1.65);leaf(a*x,y+1,.06*a,r*.80,2.45)
   branch([(a*38,-24),(a*22,-22),(a*9,-24),(0,-22)],1.6)
   for j in range(7):leaf(a*(10+4*j),s.rng.uniform(-23,-20),a*s.rng.uniform(.6,2.4),2.6,.89)
def blossom(s):
 r=s.r;petal=s.mat('BloomSilk','#ffffff',.68,sheen=False);gold=s.mat('Anthers','#ffad36',.37,.12,emit=.19)
 s.w.doc['materials'][petal]['doubleSided']=True
 # Rounded, notched petals, rose at the throat and pale on the recurved tips.
 def bloom(c,a,rad,j):
  p=r*np.array(c);basis=frame(a);g=s.rng.random()*TAU
  for i in range(5):
   angle=g+TAU*i/5+s.rng.uniform(-.084,.084);sn,cs=math.sin(angle),math.cos(angle)
   mat=basis@np.array([[cs,-sn,0],[sn,cs,0],[0,0,1]])
   pts=[];cols=[];faces=[];tip=np.array(rgb(['#ff98c2','#ffdcef','#fa6a9f','#ffdbd3'][j%4]));inside=np.array(rgb('#9b0032'))
   for l in range(8):
    t=(l+.12)/7.24
    for h in range(7):
     w=(h-3)/3
     u=.62*w*math.sin(math.pi*t**1.28)**.53
     v=t*(1-.12*(1-abs(w))**5*t**4)
     pts.append(p+rad*(mat@np.array([u,v,.15*np.sin(math.pi*t)+.24*t*w*w+.11*t*t])))
     cols.append([*(inside+(tip-inside)*t**1.18),1])
     if h*l:idx=7*l+h;faces.append((idx-8,idx-7,idx,idx-1))
   s.add('DriedBlossoms',geometry(pts,faces,cols),petal)
  oval(s,'PollenCentres',p+basis[:,2]*rad*.11,np.repeat(rad*.15,3),gold,seg=9,rings=5)
  for i in range(7):
   t=i*TAU/7;u=basis@np.array([.27*math.sin(t),.27*math.cos(t),.195])
   oval(s,'PollenCentres',p+rad*u,np.repeat(rad*.061,3),gold,seg=6,rings=3)
 for j in range(10):
  t=j*TAU/10+.39;rd=.49+s.rng.uniform(-.053,.084);x,y=rd*math.cos(t),rd*math.sin(t)
  bloom((x,y,.529+.11*math.cos(t*3)),(x*.66,y*.66,1),r*(.276 if j in [3,5,8] else s.rng.uniform(.147,.22)),j)
 for j in range(7):
  t=j*TAU/7;bloom((.56*math.sin(t),.51*math.cos(t),-.35),(.6*math.sin(t),.6*math.cos(t),-1),r*.205,j)
 for i in range(14):
  t=TAU*s.rng.random();s.petal('LoosePetals',r*np.array([.67*math.cos(t),.67*math.sin(t),s.rng.uniform(-.35,.36)]),[.3,.2,1],r*.17,r*.085,'#ff629b',petal,t*2.6)
def candy(s):
 m=s.mat('CloudTufts','#ffffff',.74,trans=.065,sheen=True)
 # Offset banks at multiple depths, each graded from a shaded base to a bright crown.
 for j,(x,y,z,col) in enumerate([(-.44,.33,.36,'#ff78b5'),(.06,.58,.21,'#9ceaff'),(.49,.28,.35,'#ff96d2'),(.43,-.22,.46,'#75dbff'),(.10,-.49,.50,'#ff77b6'),(-.50,-.35,.30,'#64d4ff'),(-.28,-.03,.59,'#aeeaff'),(.17,.1,.51,'#ffa3cd'),(-.22,.4,-.42,'#88cfff'),(.32,-.28,-.45,'#ff88bd')]):
  for u,v,w,rad in [(-.136,0,0,.137),(.016,.05,0,.186),(.17,-.02,0,.125),(.082,-.077,.02,.144),(-.087,-.104,.025,.135)]:
   pos=np.array([x+u,y+v,z+w])*s.r
   oval(s,'CloudBanks',pos,np.array([1.25,1.1,1.0])*s.r*rad,m,col,seg=12,rings=7,bump=.125)
   a=s.parts['CloudBanks'][-1][0];f=np.clip(((a['POSITION'][:,1]-pos[1])/(s.r*rad)+.03)*.30,0,.32)
   a['COLOR_0'][:,:3]**=2.32
   a['COLOR_0'][:,:3]+=f[:,None]*(1-a['COLOR_0'][:,:3])
   h=(a['POSITION'][:,1]-pos[1])/(s.r*rad)
   a['COLOR_0'][:,:3]*=np.clip(.64+.66*h,.26,1)[:,None]
def decorate(s,k,kind,info,vv,bas,r):
 z=s.r/.926+.39
 if kind=='d20' and k=='honey':bee(s,z)
 if kind=='d20' and k in ['familiar','grove']:wild(s,z,k);silhouettes(s,z,k)
 if kind=='d20' and k=='emberfrost':sun(s,z)
 if k=='terrarium':garden(s)
 if k=='sakura':blossom(s)
 if k=='cotton':candy(s)
 if k in ['malachite','elderwood','ivory','cathedral'] and kind!='d4':relief(s,k,kind,info,vv,bas)
def relief(s,k,kind,info,vv,bas):
 if k=='cathedral':m=s.mat('Ironwork','#120c23',.49,.26);glass=s.mat('RoseGlass','#fe65dc',.24,.21,emit=.49)
 if k=='elderwood':m=s.mat('RaisedGrain','#dc8950',.45,.045);vein=s.mat('Vein','#431d0b',.61)
 if k=='ivory':m=s.mat('BurntUmber','#4d230d',.64,.09)
 if k=='malachite':m=s.mat('FineWire','#f9c45f',.28,.69,emit=.074)
 for index,f in enumerate(info['faces']):
  fb=np.array([f['right'],f['up'],f['normal']]).T
  fc=vv[f['indices']].mean(0);axes=fb.T@bas
  scale={'d20':1,'d10':.97,'d100':.97,'d6':1.18,'d12':1.03,'d8':1.31}[kind]
  def pt(x,y,z=.37):
   return fc@bas+np.array([x*scale,y*scale,z])@axes
  def cord(points,rad,mat=m,z=1.22 if k in ['malachite','elderwood'] else .39):s.tube('DetailWire',[pt(*p,z) for p in points],rad*scale,mat,5)
  def rose(x,y,r,bar):cord([(x+r*math.cos(t),y+r*math.sin(t)) for t in np.linspace(0,TAU,13)],bar)
  if k=='cathedral':
   for a in [-1,1]:
    cord([(a*23,-24),(a*23,-8),(a*22,5),(a*19,13),(a*12,19),(a*5,23),(0,28)],1.95)
    cord([(a*22,3),(a*27,11),(a*29,12)],1.38)
    cord([(a*22,3),(a*30,-2),(a*32,-8),(a*32,-23)],1.35)
    cord([(a*12,-25),(a*12,-17),(a*16,-13),(a*21,-12)],1.21)
    cord([(a*12,-17),(a*6,-13),(0,-12),(0,-25)],1.2)
    cord([(a*34,-23),(a*35,-15),(a*39,-10)],1.14)
   cord([(-34,-23),(-11,-23),(10,-23),(34,-23)],1.58)
   rose(0,35,6.1,1.45)
   cord([(0,30),(0,40)],1.78,glass,.11)
   cord([(-4.2,35),(4.2,35)],1.62,glass,.11)
  elif k=='elderwood':
   for a in [-1,1]:
    cord([(a*39,-24),(a*32,-16),(a*27,-7),(a*24,4),(a*20,15),(a*14,21),(a*7,27),(a*2,37)],1.6,vein)
    for x,y,dx,dy,w in [(33,-17,-14,2,3.6),(27,-8,6,12,3.47),(25,0,-9,13,3.6),(19,14,-14,3,3.9),(11,23,2,11,3.4),(6,29,-4,14,2.6)]:
     d=np.array([dx*a,dy]);perp=unit(np.array([-dy,dx*a]));c=np.array([x*a,y])
     verts=[];pol=[];rgba=[];mid=[]
     for l,t in enumerate(np.linspace(0,1,6)):
      breadth=1.22*w*(.012+math.sin(t*math.pi)**.74);centre=c+t*d+perp*math.sin(t*math.pi)*.90
      mid.append(pt(*centre,1.47+.41*breadth))
      for h in [-1,0,1]:
       verts.append(pt(*(centre+h*breadth*perp),1.05+(.41 if h==0 else .02)*breadth))
       rgba.append([*([1,.91,.76] if h==0 else [.59,.47,.36]),1])
       if l and h!=-1:i=len(verts)-1;pol.append([i-4,i-3,i,i-1])
     s.add('Laurel',geometry(verts,pol,rgba,np.tile(axes[2],(len(verts),1))),m)
     s.tube('DetailWire',mid[::2],.46,vein,4)
  elif k=='ivory':
   a=-1 if index%2 else 1;x,y=a*27,-16
   rose(x,y,5.6,.95);rose(x,y,3,.8)
   for j in range(12):
    ang=j*TAU/12;cord([(x+rad*math.cos(ang),y+rad*math.sin(ang)) for rad in (5.4,8.2 if j%2 else 10)],.83)
   cord([(x-a*6,-21),(x-a*12,-20),(x-a*14,-22),(x-a*20,-20)],.8)
   cord([(x,-10),(a*26,-3),(a*21,2),(a*21,7)],.93)
  elif k=='malachite':
   for a in [-1,1]:
    cord([(a*(39-33*t+1.64*math.sin(9*t)), -23+49*t+1.2*math.sin(7*t)) for t in np.linspace(0,1,16)],.70)
    cord([(a*(16+(9-5.5*t)*math.cos(6.9*t)),-19.6+(6-4.5*t)*math.sin(6.9*t)) for t in np.linspace(0,1,17)],.91)
    cord([(a*(20+4*math.sin(math.pi*t)-9*t),7+16*t) for t in np.linspace(0,1,10)],.65)
def garden(s):
 r=s.r;spot=s.mat('PorcelainSpots','#fff4d2',.48,emit=.49);stem=s.mat('IvoryStem','#ffebb8',.61,emit=.13)
 md=s.mat('MossSprig','#ffffff',.75);hat=s.mat('Cap','#ed0805',.39,emit=.29)
 for x,y,z,sz in [(-.391,-.105,.55,.143),(.080,-.301,.57,.124),(.41,-.257,.37,.096),(-.26,-.155,-.46,.17),(.29,-.211,-.45,.152)]:
  p=np.array([x,y,z])*r;u=r*sz
  s.tube('CurvedMushroomStems',[p+u*np.array([.03,-1.57,0]),p+u*np.array([.12,-1.1,0]),p+u*np.array([0,-.12,0])],u*.246,stem,9)
  oval(s,'MushroomCanopies',p,u*np.array([1,.586,.73]),hat,spin=-.07,seg=16,rings=9,bump=.04)
  for i,(a,b) in enumerate([(-.64,-.03),(-.35,.32),(-.1,-.15),(.1,.43),(.39,.12),(.63,-.08)]):
   for orientation in [-1,1]:
    pos=p+u*np.array([a,b,orientation*.713*math.sqrt(max(.01,1-a*a-b*b/.35))])
    oval(s,'MushroomSpots',pos,np.repeat(.105*u,3),spot,seg=6,rings=4)
 for j in range(124):
  t=s.rng.uniform(0,TAU);rd=.67*math.sqrt(s.rng.random());x=math.cos(t)*rd;z=math.sin(t)*rd
  y=-.464+x*.09+.102*math.sin(7*x+4*z)+s.rng.uniform(-.142,.032)
  if z>0 and x<-.13:y+=.10
  if np.linalg.norm([x,y,z])>.84:continue
  h=s.rng.uniform(.042,.118)
  oval(s,'MossIsland',np.array([x,y,z])*r,r*np.array([h,h*.82,h]),md,s.rng.choice(['#719800','#b3cf1a','#437511','#a2c321','#58730f']),seg=7,rings=5,bump=.21)
 for j in range(33):
  a=s.rng.uniform(0,TAU);p=[.62*math.cos(a),s.rng.uniform(-.44,-.21),.52*math.sin(a)]
  s.petal('FernFronds',np.array(p)*r,[.23,.02,1],s.rng.uniform(.09,.246)*r,.046*r,s.rng.choice(['#94bb28','#387612','#c4bd20']),md,math.pi+s.rng.uniform(-.85,.85))
def silhouettes(s,z,k):
 m=s.mat('Inkwell','#090312',.74)
 def piece(x,y,w,h,angle=0):
  oval(s,'Emblem',np.array([x,y,z+.79]),[w,h,.63],m,spin=angle,seg=14,rings=7)
 def pen(pts,r):s.tube('EmblemLine',[(x,y,z+.9) for x,y in pts],r,m,6)
 def filled(p):
  v=[np.array([x,y,z+1.14]) for x,y in p];s.add('EmblemLine',geometry(v,[list(range(len(v)))],expected=np.tile([0.,0.,1.],(len(v),1))),m)
 if k=='familiar':
  piece(0,-6,7.4,11.6,-.13);piece(3,5,6.95,6.28);piece(-3.7,-11,6.84,5.27);piece(4,-8,2.6,9)
  for x,a in [(-2,-1),(8,1)]:filled([(x-2.55,8),(x+2.55,8),(x+2.1*a,15)])
  pen([(-6,-13),(-12,-15),(-18,-13),(-20,-9),(-18,-6),(-14,-6)],2.3)
  eyes=s.mat('FamiliarGlints','#ffd865',.24,emit=.76)
  for x,a in [(1,-1),(6,1)]:oval(s,'Glints',np.array([x,5,z+1.49]),[.99,.48,.19],eyes,spin=a*.39,seg=8,rings=4)
 else:
  piece(-3,14,4.2,4.57);piece(-.4,18,2.74,2.8);piece(0,6,3.1,5.6,.28)
  filled([(-1.1,5),(3,4),(9,-3),(2,-5),(-6,-3)])
  pen([(0,0),(-2,-6),(-1,-13),(-3,-16)],1.68);pen([(1,-2),(7,-6),(3,-12),(4,-14)],1.58)
  pen([(-1,8),(-7,3),(-13,6),(-14,9)],1.17);pen([(1,9),(4,4),(10,1)],1.08)
  piece(9,13,10.9,3.58,.89);piece(11,6.6,8.25,2.68,.26);piece(10,2.8,6.06,1.76,-.14)
  pen([(-13,5),(-17,15)],.52);piece(-17,15,1.15,1.15)
def sun(s,z):
 ink=s.mat('SolarIron','#100a19',.76)
 def line(coords,r):s.tube('SolarCrown',[(x,y,z+1) for x,y in coords],r,ink,7)
 def p(t,r):return (math.sin(t)*r,math.cos(t)*r)
 for i in range(16):
  t=i*TAU/16;line([p(t,14.7),p(t+.056,17.45),p(t,21.2)],1.47)
 line([p(t,14.78) for t in np.linspace(0,TAU,49)],1.25)
 line([p(t*TAU*2/5,11) for t in range(6)],1.04)
