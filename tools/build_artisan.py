"""Build the approved 29 new full sets. Blender 4.3; deterministic original art.
Usage: blender -b --factory-startup --python-exit-code 1 --python tools/build_artisan.py -- [--styles key,key] [--types d20]
"""
import bpy,math,json,random,sys,struct
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_models import Builder,text_mesh,DATA,blender_coord,polygon_ring,clip_polygon
from artisan_shapes import vertices as hull_vertices
from cathedral_windows import cathedral_window
ROOT=Path(__file__).resolve().parents[1]
STYLES=[s for s in json.loads((ROOT/'tools/styles.json').read_text()) if s['family']=='artisan']
SHAPES={s['name']:s for s in json.loads((ROOT/'docs/crystal-shapes.json').read_text())}
META=ROOT/'docs/artisan-models.json';stats=json.loads(META.read_text()) if META.exists() else {}
selected=sys.argv[sys.argv.index('--styles')+1].split(',') if '--styles' in sys.argv else None
TYPES=sys.argv[sys.argv.index('--types')+1].split(',') if '--types' in sys.argv else ['d4','d6','d8','d10','d12','d20','d100']
TAU=math.tau

def rgb(h):
 vals=[int(h[i:i+2],16)/255 for i in (1,3,5)]
 return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in vals)
def mat(tag,s,colour=None,metal=0,rough=.3,trans=0,emission=0,texture=None):
 m=bpy.data.materials.new('Eda_'+tag+'__'+s['key']);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*rgb(colour or s['bodyA']),1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 p.inputs['Coat Weight'].default_value=.1 if metal else .22;p.inputs['Coat Roughness'].default_value=.14
 p.inputs['Transmission Weight'].default_value=trans;p.inputs['IOR'].default_value=1.46
 if emission:p.inputs['Emission Color'].default_value=(*rgb(colour or s['ink']),1);p.inputs['Emission Strength'].default_value=emission
 if texture:
  node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(ROOT/'textures/artisan'/texture),check_existing=True)
  m.node_tree.links.new(node.outputs['Color'],p.inputs['Base Color'])
  if s['design']=='lava':
   en=m.node_tree.nodes.new('ShaderNodeTexImage');en.image=bpy.data.images.load(str(ROOT/'textures/artisan'/(s['key']+'-emission.png')),check_existing=True)
   m.node_tree.links.new(en.outputs['Color'],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=1.9
 if s['design']=='opal' and tag=='Opal':p.inputs['Coat Weight'].default_value=.82;p.inputs['Coat Roughness'].default_value=.055
 if s['design']=='velvet' and tag=='Body':p.inputs['Sheen Weight'].default_value=.85;p.inputs['Coat Weight'].default_value=0
 return m

def tube(b,a,c,r,segments=8):
 a,c=Vector(a),Vector(c);n=(c-a).normalized();u=n.cross(Vector((0,1,0)) if abs(n.y)<.9 else Vector((1,0,0))).normalized();v=n.cross(u)
 pts=[p+(u*math.cos(i*TAU/segments)+v*math.sin(i*TAU/segments))*r for p in (a,c) for i in range(segments)]
 faces=[(i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments)]+[tuple(reversed(range(segments))),tuple(range(segments,segments*2))]
 b.add(pts,faces,smooth=True)
def ellipsoid(b,c,scale,segments=10,rings=6):
 c=Vector(c);sx,sy,sz=scale;vs=[]
 for j in range(rings+1):
  th=math.pi*(j+.001)/(rings+.002)
  for i in range(segments):a=i*TAU/segments;vs.append(c+Vector((sx*math.sin(th)*math.cos(a),sy*math.cos(th),sz*math.sin(th)*math.sin(a))))
 fs=[]
 for j in range(rings):
  for i in range(segments):q=j*segments+i;n=j*segments+(i+1)%segments;fs.append((q,n,n+segments,q+segments))
 b.add(vs,fs,smooth=True)
def gear(b,xyz,c,r,teeth=12,z=.5,thick=1.1,inner=.65,toothed=True):
 c=Vector(c);steps=teeth*4;verts=[]
 for height,inside in [(z,False),(z+thick,False),(z,True),(z+thick,True)]:
  for i in range(steps):
   a=i*TAU/steps;rr=r*inner if inside else r*(1 if not toothed or i%4 in (1,2) else .86);verts.append(xyz(c+Vector((math.cos(a),math.sin(a)))*rr,height))
 faces=[]
 for i in range(steps):
  j=(i+1)%steps
  faces.extend([(i,j,j+steps,i+steps),(i+2*steps,i+3*steps,j+3*steps,j+2*steps),(i+steps,j+steps,j+3*steps,i+3*steps),(i,i+2*steps,j+2*steps,j)])
 b.add(verts,faces)
def ring(b,xyz,c,r,width=.8,z=.4,segments=40):gear(b,xyz,c,r,max(4,segments//4),z,.5,max(.1,1-width/r),toothed=False)
def line2(b,xyz,a,c,r=.45,z=.8):tube(b,xyz(Vector(a),z),xyz(Vector(c),z),r,6)
def symbol(b,xyz,r,kind='compass',z=1):
 ring(b,xyz,(0,0),r,.55,z)
 n=8 if kind=='compass' else 5
 points=[Vector((math.sin(i*TAU/n),math.cos(i*TAU/n)))*r*.84 for i in range(n)]
 if kind=='pentagram':
  for i,p in enumerate(points):line2(b,xyz,p,points[(i+2)%n],.5,z)
 else:
  for i,p in enumerate(points):line2(b,xyz,p*.18,p,.6 if i%2==0 else .35,z)

def body_material(s):
 d=s['design'];rough=.16;metal=0;trans=0;texture=s['key']+'.png'
 if d=='opal':trans=.62;rough=.12
 elif d=='runic':trans=.7;rough=.23
 elif d in ['foil','glitter','astral','rose','terrarium','storm']:trans=1;rough=.07
 elif d=='cloud':trans=.48;rough=.2
 elif d in ['gear','fracture','steel']:metal=1;rough=.32 if d!='steel' else .25
 elif d=='wood':rough=.65
 elif d=='bone':rough=.48
 elif d=='porcelain':rough=.14
 elif d=='velvet':rough=.95
 elif d=='luminous':rough=.43
 elif d=='quartz':rough=.23;trans=.12
 return mat('Opal' if d in ['opal','runic'] else 'Glass' if trans>=.9 else 'Body',s,metal=metal,rough=rough,trans=trans,texture=texture)

def build(s,kind):
 print('BUILD',s['key'],kind,flush=True)
 for ob in list(bpy.data.objects):bpy.data.objects.remove(ob,do_unlink=True)
 d=s['design'];base=DATA['d10' if kind=='d100' else kind];radius=base['scale']*100
 custom=s['key']=='runic' and kind in ['d4','d6','d8','d10','d100']
 definition=SHAPES['eda.crystal.'+('d10' if kind=='d100' else kind)] if custom else base
 verts=[Vector(v)*radius for v in definition['vertices']] if custom else [Vector(v).normalized()*radius for v in base['vertices']]
 faces=[f[:-1] for f in definition['faces']];values=definition['faceValues']
 rng=random.Random(s['key']+kind);builders={};materials={};records=[]
 def use(tag,m=None):
  if tag not in builders:builders[tag]=Builder();materials[tag]=m or mat(tag,s)
  return builders[tag]
 body=use('Surface',body_material(s)) if d not in ['hollow','cathedral','mosaic'] else None
 ink=use('Numerals',mat('RainbowInk' if d in ['opal','fracture'] else 'Ink',s,s['ink'],.82 if d not in ['bone','wood','velvet','steel'] else .18,.22,emission=.9 if d=='luminous' else .25 if d=='lava' else 0))
 relief=use('Relief',mat('Accent',s,s['ink'] if d!='porcelain' else '#c8a75a',.9,.27,emission=.65 if d=='luminous' else 0))
 dark=use('Inset',mat('Inset',s,'#1c1927' if d!='hollow' else s['bodyB'],.7,.35)) if d in ['gear','hollow','cathedral','mosaic','fracture'] else None
 if d in ['cathedral','mosaic']:
  palette=['#482365','#258d9b','#253b6c'] if d=='cathedral' else ['#63288c','#2496bc','#9a4eb7','#dd73bb','#60c4d7']
  panes=[use('Pane'+str(i),mat('Pane',s,c,.08,.12,.72)) for i,c in enumerate(palette)]
 inradius3=min((sum((verts[i] for i in f),Vector())/len(f)).length for f in faces);inside=inradius3*.63
 vertex_values={}
 if kind=='d4' and not custom:
  for f,value in zip(faces,values):vertex_values[next(i for i in range(4) if i not in f)]=value
 for fi,(indices,value) in enumerate(zip(faces,values)):
  poly=[verts[i] for i in indices];center=sum(poly,Vector())/len(poly);normal=(poly[1]-poly[0]).cross(poly[2]-poly[0]).normalized()
  up=(max(poly,key=lambda p:(p-center).length)-center).normalized() if kind in ['d10','d100'] else ((poly[-1]+poly[-2])*.5-center).normalized() if kind=='d6' else (poly[-1]-center).normalized()
  right=up.cross(normal).normalized();local=[Vector(((p-center).dot(right),(p-center).dot(up))) for p in poly]
  r=min(abs(a.x*b.y-a.y*b.x)/(b-a).length for a,b in zip(local,local[1:]+local[:1]))
  def xyz(q,z=0):return center+right*q.x+up*q.y+normal*z
  def uv(q):return (.5+q.x/(max(p.length for p in local)*2),.5+q.y/(max(p.length for p in local)*2))
  if body:body.add(poly,[tuple(range(len(poly)))],[uv(q) for q in local])
  if kind=='d4' and not custom:
   for vi in indices:
    direction=(verts[vi]-center).normalized();axis=direction.cross(normal).normalized()
    text_mesh(ink,str(vertex_values[vi]),center+(verts[vi]-center)*.57+normal*(1.9 if d=='cathedral' else .85),axis,direction,normal,23,28)
   label={str(i):vertex_values[i] for i in indices}
  else:
   label='00' if kind=='d100' and value==10 else str(value*10) if kind=='d100' else '0' if kind=='d10' and value==10 else str(value)
   if d=='runic' and kind=='d20' and value==20:symbol(relief,xyz,r*.64,'compass',.9);label='emblem:compass'
   else:
    size=r*(.83 if d in ['gear','hollow','runic'] else 1.03)
    text_mesh(ink,label,center+normal*(1.9 if d in ['gear','hollow','cathedral'] else .85),right,up,normal,size,r*(1.12 if d in ['gear','hollow'] else 1.4))
    if label in ['6','9']:line2(ink,xyz,(-size*.1,-size*.67),(size*.1,-size*.67),.42,1.1)
  if d in ['gear','hollow']:
   polygon_ring(relief,poly,normal,[(.985,.1),(.965,1.2),(.91,1.2),(.895,.1)])
   gear(relief,xyz,(0,0),r*.9,14,.45,1.3,.72)
   for q in local:
    if kind!='d4':gear(relief,xyz,q*.58,r*.23,7,.5,1,.42)
    if d=='hollow':line2(relief,xyz,q*.8,q*.2,.7,.6)
   if d=='gear':
    for j in range(6):
     a=j*TAU/6;p=Vector((math.cos(a),math.sin(a)))*r*.74;ellipsoid(relief,xyz(p,1.8),(.8,.8,.8),6,3)
   if s['key']=='gear-blood':
    red=use('CrimsonEnamel',mat('Enamel',s,'#b31839',.1,.21))
    for j in range(11):q=rng.choice(local)*rng.uniform(.2,.85);ellipsoid(red,xyz(q,1.9),(.9,.35,1.1),6,3)
  if d in ['runic','luminous','porcelain','malachite','bone']:
   if d in ['porcelain','malachite']:polygon_ring(relief,poly,normal,[(.982,.15),(.968,.55),(.953,.55)])
   if d in ['runic','luminous','bone']:
    ring(relief,xyz,(0,0),r*.91,.55,.55)
    for j in range(16):
     a=j*TAU/16;q=Vector((math.sin(a),math.cos(a)))*r*.95;t=Vector((math.cos(a),-math.sin(a)))
     line2(relief,xyz,q-t*r*.035,q+t*r*.035+q.normalized()*r*.075,.27,.65)
    if d=='luminous':
     for q in local:line2(relief,xyz,q*.91,q*.68,.45,.55)
     if s['key']=='spelllight':
      for j in range(len(local)):line2(relief,xyz,local[j]*.78,local[(j+2)%len(local)]*.78,.3,.65)
  if d=='astral':
   for j in range(3):
    c=local[j%len(local)]*.54;ring(relief,xyz,c,r*.1,.45,.45,16)
    for a in [0,math.pi/2]:q=Vector((math.cos(a),math.sin(a)))*r*.08;line2(relief,xyz,c-q,c+q,.3,.5)
  if d=='cathedral':cathedral_window(panes,dark,xyz,local,r,poly,normal,polygon_ring,clip_polygon)
  if d in ['mosaic','fracture']:
   seeds=[Vector((0,0))]+[q*rng.uniform(.38,.72) for q in local]+[Vector((rng.uniform(-r,r),rng.uniform(-r,r))) for j in range(3)]
   for ci,c in enumerate(seeds):
    cell=[q*.96 for q in local]
    for cj,other in enumerate(seeds):
     if cj==ci:continue
     mid=(c+other)*.5;n=other-c;t=Vector((-n.y,n.x)).normalized()*radius*5
     # Counterclockwise half-plane keeping points nearer seed c.
     a,b=mid-t,mid+t
     cell=clip_polygon(cell,[a,b,b-n*radius*5,a-n*radius*5])
     if len(cell)<3:break
    if len(cell)<3:continue
    cc=sum(cell,Vector((0,0)))/len(cell);cell=[cc+(q-cc)*(.945 if d=='cathedral' else .975) for q in cell]
    target=body if d=='fracture' else panes[ci%len(panes)]
    target.add([xyz(q,.45) for q in cell],[tuple(range(len(cell)))],[uv(q) for q in cell])
    for a,b in zip(cell,cell[1:]+cell[:1]):line2(dark,xyz,a,b,.6 if d=='cathedral' else .3,.5)
   polygon_ring(dark,poly,normal,[(.985,0),(.97,.85),(.93,.85)])
   if d=='cathedral':
    ring(dark,xyz,(0,0),r*.74,.9,.7)
    for q in local:line2(dark,xyz,q*.88,q*.28,.8,.7)
   if d=='fracture':
    seam=use('RainbowSeams',mat('RainbowInk',s,'#8bd3ed',1,.2))
    for a,b in zip(local,local[1:]+local[:1]):line2(seam,xyz,a*.65,b*.27,.55,.5)
  if d=='quartz':
   crystals=use('GeodeCrystals',mat('Crystal',s,'#d7a6cb',.08,.19,.25))
   for j in range(10):
    a=j*TAU/10;c=Vector((math.sin(a),math.cos(a)))*r*.77;rr=r*.075;z=rng.uniform(2,5)
    pts=[xyz(c+Vector((math.sin(t*TAU/5),math.cos(t*TAU/5)))*rr,.6) for t in range(5)]+[xyz(c,z)]
    crystals.add(pts,[(t,(t+1)%5,5) for t in range(5)])
  records.append(dict(indices=indices,value=value,label=label,normal=list(normal),right=list(right),up=list(up)))
 # Genuine internal inclusions; scale is bounded by the nearest face plane.
 if d in ['foil','glitter','astral']:
  foil=use('SuspendedFoil',mat('Foil',s,'#d1d6f2',.88,.18))
  pink=use('PinkFoil',mat('Foil',s,'#df74b2',.88,.18))
  for j in range(96 if d!='glitter' else 230):
   q=Vector((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-1,1)))
   if q.length>1:continue
   q*=inside*1.15;n=q.normalized();axis=n.cross(Vector((1,0,0)) if abs(n.x)<.9 else Vector((0,1,0))).normalized();u=n.cross(axis);sz=rng.uniform(1,4) if d!='glitter' else rng.uniform(.2,.65)
   (pink if j%4==0 else foil).add([q+axis*sz,q+u*sz,q-axis*sz],[(0,1,2)])
 if d in ['rose','terrarium']:
  green=use('LivingLeaves',mat('Inclusion',s,'#3c794c',0,.58));petals=use('PetalsOrCaps',mat('Petal' if d=='rose' else 'Inclusion',s,'#d9568d' if d=='rose' else '#bf3c40',0,.37));stems=use('Stems',mat('Inclusion',s,'#58713b' if d=='rose' else '#e2c7a2',0,.53))
  if d=='rose':
   tube(stems,(0,-inside*.8,0),(0,inside*.2,0),inside*.045)
   for layer,count in enumerate([5,7,9]):
    radius=inside*(.20+layer*.14);height=inside*(.52-layer*.065)
    for j in range(count):
     angle=j*TAU/count+layer*.67;pts=[];cols=7;rows=7
     for ri in range(rows):
      v=ri/(rows-1)
      for ci in range(cols):
       u=ci/(cols-1)*2-1;a=angle+u*(.6+layer*.07)*math.sin(v*math.pi*.82)
       rr=radius*(.2+.8*math.sin(v*math.pi/2));yy=inside*.14+height*math.sin(v*math.pi*.64)-height*u*u*.10
       pts.append(Vector((math.cos(a)*rr,yy,math.sin(a)*rr)))
     fs=[(r*cols+c,r*cols+c+1,(r+1)*cols+c+1,(r+1)*cols+c) for r in range(rows-1) for c in range(cols-1)]
     petals.add(pts,fs,smooth=True)
   for sign in [-1,1]:ellipsoid(green,(sign*inside*.25,-inside*.35,0),(inside*.28,inside*.08,inside*.13))
  else:
   ellipsoid(green,(0,-inside*.55,0),(inside*.8,inside*.22,inside*.65),16,8)
   for j,(xx,zz) in enumerate([(-.35,-.14),(.27,.14),(0,.35)]):
    c=Vector((xx*inside,-inside*.4,zz*inside));height=inside*(.45+j*.12);tube(stems,c,c+Vector((0,height,0)),inside*.045)
    ellipsoid(petals,c+Vector((0,height,0)),(inside*.24,inside*.10,inside*.24),12,5)
    dots=use('MushroomSpots',mat('Inclusion',s,'#f2e6cb',0,.4))
    for q in range(6):a=q*TAU/6;ellipsoid(dots,c+Vector((math.cos(a)*inside*.14,height+inside*.09,math.sin(a)*inside*.14)),(inside*.025,inside*.012,inside*.025),6,3)
 if d=='storm':
  lightning=use('InternalLightning',mat('Glow',s,'#8fddff',0,.2,emission=3))
  path=[Vector((rng.uniform(-.2,.2)*inside,y*inside,rng.uniform(-.2,.2)*inside)) for y in [-.85,-.55,-.2,.1,.45,.8]]
  for a,b in zip(path,path[1:]):tube(lightning,a,b,inside*.017,6)
  for j in range(1,5):
   a=path[j];b=a+Vector((inside*.45*(1 if j%2 else -1),inside*.18,inside*.13));tube(lightning,a,b,inside*.011,6)
 if d=='opal':
  materials['Numerals']=mat('RainbowInk',s,'#ffffff',1,.12,texture='opal-ink.png')
  ink.uv=[(.5+math.atan2(v[2],v[0])/TAU,.5+v[1]/(radius*2.1)) for v in ink.v]
 objects=[]
 for name,b in builders.items():
  if not b.v:continue
  mesh_name='GothicTracery' if d=='cathedral' and name=='Inset' else name
  ob=b.object(mesh_name+'_'+s['key'],materials[name]);objects.append(ob)
  if name=='Surface':
   bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=ob;ob.select_set(True)
   bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=.0001);bpy.ops.object.mode_set(mode='OBJECT')
   bevel=ob.modifiers.new('Fine polished bevel','BEVEL');bevel.width=.65;bevel.segments=2;bpy.ops.object.modifier_apply(modifier=bevel.name)
  bpy.context.view_layer.objects.active=ob;tri=ob.modifiers.new('Portable triangles','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name)
 root=bpy.data.objects.new('Eda_'+s['key']+'_'+kind,None);bpy.context.collection.objects.link(root)
 root['dieType']=kind;root['style']=s['key'];root['glow']=next((o.name for o in objects if 'Numerals' in o.name),objects[0].name);root['faceValues']=json.dumps(values)
 root['physicsShape']='eda.crystal.'+('d10' if kind=='d100' else kind) if custom else ('d10' if kind=='d100' else kind)
 for ob in objects:ob.parent=root;ob['castShadow']=True
 bpy.ops.object.select_all(action='DESELECT')
 for ob in objects+[root]:ob.select_set(True)
 out=ROOT/'models'/s['key'];out.mkdir(exist_ok=True)
 p=out/(kind+'.glb')
 bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',use_selection=True,export_yup=True,export_apply=True,export_extras=True,export_tangents=False,export_animations=False,export_cameras=False,export_lights=False)
 # Add glTF physical properties supported by DsN's renderer, only in new GLBs.
 data=p.read_bytes();length=struct.unpack_from('<I',data,12)[0];doc=json.loads(data[20:20+length]);binary=data[20+length:];used=set(doc.get('extensionsUsed',[]))
 for m in doc['materials']:
  tag=m['name'].split('__')[0];ext=m.setdefault('extensions',{});m['doubleSided']=tag in ['Eda_Foil','Eda_Pane','Eda_Petal']
  if tag in ['Eda_Glass','Eda_Opal','Eda_Pane']:
   ext['KHR_materials_transmission']={'transmissionFactor':.62 if s['key']=='opal' and tag=='Eda_Opal' else .7 if tag!='Eda_Glass' else 1};ext['KHR_materials_volume']={'thicknessFactor':8,'attenuationDistance':500,'attenuationColor':[.98,.99,1]};ext['KHR_materials_ior']={'ior':1.46}
  if tag in ['Eda_Opal','Eda_RainbowInk'] or (s['key']=='gear-prism' and tag=='Eda_Accent'):
   ext['KHR_materials_iridescence']={'iridescenceFactor':1,'iridescenceIor':1.3,'iridescenceThicknessMinimum':80 if s['key']=='opal' else 110,'iridescenceThicknessMaximum':520 if s['key']=='opal' else 460}
  if tag=='Eda_Pane':ext.pop('KHR_materials_volume',None)
  used.update(ext)
 doc['extensionsUsed']=sorted(used);blob=json.dumps(doc,separators=(',',':')).encode();blob+=b' '*((-len(blob))%4)
 p.write_bytes(struct.pack('<III',0x46546C67,2,20+len(blob)+len(binary))+struct.pack('<II',len(blob),0x4E4F534A)+blob+binary)
 triangles=0
 for ob in objects:ob.data.calc_loop_triangles();triangles+=len(ob.data.loop_triangles)
 stats.setdefault(s['key'],{})[kind]=dict(triangles=triangles,meshes=len(objects),radius=radius,faces=records,physicsShape=root['physicsShape'],inclusionRadius=inside if d in ['rose','terrarium','storm'] else None)
 META.write_text(json.dumps(stats,indent=2)+'\n')
 print('DONE',s['key'],kind,triangles,'triangles',flush=True)
for style in STYLES:
 if selected and style['key'] not in selected:continue
 for kind in TYPES:build(style,kind)
print('Artisan models complete.',flush=True)
