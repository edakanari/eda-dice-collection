"""Face-transitive elongated crystal hulls and exact rotational symmetries."""
import math,json
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1]
BASE=json.loads((ROOT/'tools/alignment.json').read_text())['shapes']
def vertices(kind,crystal=False):
 s=BASE['d10' if kind=='d100' else kind];v=[Vector(p).normalized() for p in s['vertices']]
 if crystal and kind in ['d4','d6','d8','d10','d100']:
  if kind=='d6':axis=Vector((1,1,1)).normalized();factor=1.65
  elif kind in ['d10','d100']:
   counts=[sum(i in f[:-1] for f in s['faces']) for i in range(len(v))];poles=sorted(range(len(v)),key=lambda i:counts[i],reverse=True)[:2];axis=(v[poles[0]]-v[poles[1]]).normalized();factor=1.65
  else:axis=Vector((0,1,0));factor=1.65
  v=[p*.88+axis*p.dot(axis)*(factor-.88) for p in v]
 return v

def normal(v,face):return (v[face[1]]-v[face[0]]).cross(v[face[2]]-v[face[0]]).normalized()
def basis(n,v):
 up=(v-n*v.dot(n)).normalized();right=up.cross(n).normalized()
 return Matrix((right,up,n)).transposed()
def euler_xyz(m):
 y=math.asin(max(-1,min(1,m[0][2])))
 if abs(m[0][2])<.999999:x=math.atan2(-m[1][2],m[2][2]);z=math.atan2(-m[0][1],m[0][0])
 else:y=math.copysign(math.pi/2,m[0][2]);x=math.atan2(m[2][1],m[1][1]);z=0
 return [math.degrees(q) for q in (x,y,z)]

def trapezohedron():
 # Exact dual of a pentagonal antiprism. Unlike a radial projection, this
 # construction keeps every kite coplanar and the entire collider convex.
 n=5;h=.55
 anti=[Vector((math.cos(i*math.tau/n+offset),height,math.sin(i*math.tau/n+offset))) for height,offset in [(h,0),(-h,math.pi/n)] for i in range(n)]
 facets=[list(range(n)),list(range(n,2*n))]
 for i in range(n):facets.extend([[i,n+i,(i+1)%n],[n+i,n+(i+1)%n,(i+1)%n]])
 dual=[]
 for f in facets:
  nn=normal(anti,f);c=sum((anti[i] for i in f),Vector())/len(f)
  if nn.dot(c)<0:nn=-nn
  dual.append(nn/nn.dot(c)*(.55*1.65))
 faces=[]
 for i,p in enumerate(anti):
  incident=[j for j,f in enumerate(facets) if i in f];nn=p.normalized();c=sum((dual[j] for j in incident),Vector())/len(incident);up=(dual[incident[0]]-c).normalized();right=up.cross(nn).normalized()
  incident.sort(key=lambda j:math.atan2((dual[j]-c).dot(up),(dual[j]-c).dot(right)))
  if normal(dual,incident).dot(c)<0:incident.reverse()
  faces.append(incident+[i+1])
 return dual,faces

def shape(kind):
 base=BASE['d8' if kind=='d4' else kind];v=vertices('d8' if kind=='d4' else kind,True);faces=[f[:-1] for f in base['faces']];values=list(base['faceValues']);rot={}
 # DsN custom hulls are top-reading. A crystal D4 therefore uses an elongated
 # octahedral hull with opposite faces repeating 1..4, rather than a bottom-read
 # tetrahedron. Both opposite faces always carry the same visible result.
 if kind=='d10':
  v,newfaces=trapezohedron();base={**base,'faces':newfaces};faces=[f[:-1] for f in newfaces];values=list(range(1,11))
 if kind=='d4':
  values=[0]*len(faces);next_value=1
  for i,f in enumerate(faces):
   if values[i]:continue
   n=normal(v,f);opposite=min(range(len(faces)),key=lambda j:n.dot(normal(v,faces[j])))
   values[i]=values[opposite]=next_value;next_value+=1
 for low in sorted(set(values)):
  for high in sorted(set(values)):
   if low>=high:continue
   source=faces[values.index(high)];target=faces[values.index(low)]
   ns=normal(v,source);nt=normal(v,target);cs=sum((v[i] for i in source),Vector())/len(source);ct=sum((v[i] for i in target),Vector())/len(target)
   source_basis=basis(ns,v[source[0]]-cs)
   found=None
   for ti in target:
    matrix=basis(nt,v[ti]-ct)@source_basis.transposed()
    if max(min((matrix@p-q).length for q in v) for p in v)<1e-5:found=matrix;break
   if found is None:raise RuntimeError('Hull lacks result symmetry: '+kind+' '+str((low,high)))
   rot[f'{low},{high}']=euler_xyz(found)
 return dict(name='eda.crystal.'+kind,type='ConvexPolyhedron',vertices=[list(p) for p in v],faces=base['faces'],skipLastFaceIndex=True,faceValues=values,rotationCombinations=rot)
def write():
 shapes=[shape(k) for k in ['d4','d6','d8','d10']]
 (ROOT/'scripts/crystal-shapes.js').write_text('export const CRYSTAL_SHAPES = '+json.dumps(shapes,indent=2)+';\n')
 (ROOT/'docs/crystal-shapes.json').write_text(json.dumps(shapes,indent=2)+'\n')
 print('Four elongated convex hulls; every result swap is a verified rotational symmetry.',flush=True)
