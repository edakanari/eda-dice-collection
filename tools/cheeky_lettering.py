"""Raised statements fitted inside the real face, using the ordinary ink."""
import bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
FONT=bpy.data.fonts.load(str(ROOT/'tools/fonts/DejaVuSansCondensed-Bold.ttf'))
CACHE={}
def glyph(word):
 if word in CACHE:return CACHE[word]
 curve=bpy.data.curves.new('bold-statement','FONT');curve.body=word;curve.font=FONT;curve.size=1;curve.align_x='CENTER';curve.align_y='CENTER';curve.extrude=.013;curve.bevel_depth=.002;curve.bevel_resolution=0;curve.resolution_u=4
 ob=bpy.data.objects.new('bold-statement',curve);bpy.context.collection.objects.link(ob);bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.convert(target='MESH')
 vs=[v.co.copy() for v in ob.data.vertices];faces=[list(p.vertices) for p in ob.data.polygons]
 lo=Vector([min(v[i] for v in vs) for i in range(3)]);hi=Vector([max(v[i] for v in vs) for i in range(3)]);mid=(lo+hi)*.5
 centred=[v-Vector((mid.x,mid.y,lo.z)) for v in vs]
 for v in centred:v.x*=.78
 size=hi-lo;size.x*=.78
 result=(centred,faces,size);CACHE[word]=result;bpy.data.objects.remove(ob,do_unlink=True);return result

def bounds_at_y(poly,y):
 xs=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if abs(a.y-b.y)<1e-8:
   if abs(y-a.y)<1e-6:xs.extend([a.x,b.x])
  elif min(a.y,b.y)-1e-6<=y<=max(a.y,b.y)+1e-6:xs.append(a.x+(b.x-a.x)*(y-a.y)/(b.y-a.y))
 if len(xs)<2:raise RuntimeError('Text row outside triangular face')
 return min(xs),max(xs)

def build_statement(word_mesh,local,xyz,right,up,normal,r,result):
 inset=[p*.93 for p in local]
 lines=[]
 for word,y,height in [(str(result),r*1.10,r*.28),('FUCK',r*.27,r*.55),('ME' if result==1 else 'YOU',-r*.47,r*.64)]:
  vs,faces,size=glyph(word);bottom,top=y-height*.5,y+height*.5
  spans=[bounds_at_y([p*.88 for p in local],yy) for yy in [bottom,top]]
  available=2*min(min(-a,b) for a,b in spans)-r*.055
  scale=min(height/size.y,available/size.x)
  points=[Vector((v.x*scale,y+v.y*scale)) for v in vs]
  for q in points:
   for a,b in zip(inset,inset[1:]+inset[:1]):
    edge=b-a
    if edge.x*(q.y-a.y)-edge.y*(q.x-a.x)<-1e-4:raise RuntimeError('Statement crosses face boundary')
  out=[xyz(Vector((v.x*scale,y+v.y*scale)),1.2+v.z*scale) for v in vs]
  word_mesh.add(out,faces)
  lines.append({'word':word,'height':size.y*scale,'width':size.x*scale,'minX':min(q.x for q in points),'maxX':max(q.x for q in points),'minY':min(q.y for q in points),'maxY':max(q.y for q in points)})
 return {'value':result,'font':'DejaVu Sans Condensed Bold','background':'original-resin','addedPanel':False,'lines':lines}
