"""Reapply Eda's 23 authorised refinements from immutable 1.2.4 GLBs.
blender -b --factory-startup --python-exit-code 1 --python tools/build_refinements.py -- --styles cotton --types d20
Protected models are never opened for writing. Collider/face frames are retained.
"""
import bpy,json,math,random,sys,struct,zipfile
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_models import Builder,text_mesh,polygon_ring,clip_polygon,blender_coord
from cheeky_lettering import build_statement
ROOT=Path(__file__).resolve().parents[1];ART=ROOT/'textures/refinements'
decisions=json.loads((ROOT/'docs/eda-decisions-v1.3.0.json').read_text());rows=[r for r in decisions['styles'] if r['action']=='refine'];styles={s['key']:s for s in json.loads((ROOT/'tools/styles.json').read_text())};shapes=json.loads((ROOT/'tools/alignment.json').read_text())['shapes']
meta={n:json.loads((ROOT/'docs'/n).read_text()) for n in ['collection-models.json','artisan-models.json']}
baseline_path=ROOT/'dist/eda-dice-collection-v1.2.4.zip'
if not baseline_path.exists():baseline_path=ROOT/'tools/baselines/refinement-inputs-v1.2.4.zip'
baseline=zipfile.ZipFile(baseline_path);TMP=ROOT/'build/refinements';TMP.mkdir(parents=True,exist_ok=True)
selected=sys.argv[sys.argv.index('--styles')+1].split(',') if '--styles' in sys.argv else None;types=sys.argv[sys.argv.index('--types')+1].split(',') if '--types' in sys.argv else ['d4','d6','d8','d10','d12','d20','d100']
def rgb(h):return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in [int(h[i:i+2],16)/255 for i in [1,3,5]])
def material(tag,key,col='#ffffff',metal=0,rough=.35,trans=0,tex=None,emit=0,alpha=False):
 m=bpy.data.materials.new('Eda_'+tag+'__'+key);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
 for k,v in [('Base Color',(*rgb(col),1)),('Metallic',metal),('Roughness',rough),('Transmission Weight',trans),('IOR',1.40),('Coat Weight',.25 if trans else .12),('Coat Roughness',.09)]:bs.inputs[k].default_value=v
 if tex:
  n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(ART/(tex+'.png')),check_existing=True)
  if not alpha or tag!='Emblem':m.node_tree.links.new(n.outputs['Color'],bs.inputs['Base Color'])
  if alpha:m.node_tree.links.new(n.outputs['Alpha'],bs.inputs['Alpha']);m.surface_render_method='DITHERED'
 if emit:
  bs.inputs['Emission Strength'].default_value=emit;ep=ART/((tex or key)+'-emission.png')
  if ep.exists():n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(ep));m.node_tree.links.new(n.outputs['Color'],bs.inputs['Emission Color'])
  elif tex:m.node_tree.links.new(n.outputs['Color'],bs.inputs['Emission Color'])
  else:bs.inputs['Emission Color'].default_value=(*rgb(col),1)
 if tex and (ART/(tex+'-normal.png')).exists():
  n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(ART/(tex+'-normal.png')));n.image.colorspace_settings.name='Non-Color';nn=m.node_tree.nodes.new('ShaderNodeNormalMap');nn.inputs['Strength'].default_value=.45;m.node_tree.links.new(n.outputs['Color'],nn.inputs['Color']);m.node_tree.links.new(nn.outputs['Normal'],bs.inputs['Normal'])
 return m
def tube(b,a,c,r,segments=6):
 a,c=Vector(a),Vector(c);n=(c-a).normalized();u=n.cross(Vector((0,1,0)) if abs(n.y)<.9 else Vector((1,0,0))).normalized();v=n.cross(u);pts=[p+(u*math.cos(i*math.tau/segments)+v*math.sin(i*math.tau/segments))*r for p in [a,c] for i in range(segments)];b.add(pts,[(i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments)])
def ball(b,xyz,c,scale,z,segments=8,rings=5):
 pts=[];sx,sy,sz=scale
 for j in range(rings+1):
  t=math.pi*(j+.001)/(rings+.002)
  for i in range(segments):a=i*math.tau/segments;pts.append(xyz(c+Vector((sx*math.sin(t)*math.cos(a),sy*math.cos(t))),z+sz*math.sin(t)*math.sin(a)))
 b.add(pts,[(j*segments+i,j*segments+(i+1)%segments,(j+1)*segments+(i+1)%segments,(j+1)*segments+i) for j in range(rings) for i in range(segments)],smooth=True)
def build(row,kind):
 key=row['key'];s=styles[key];mf='artisan-models.json' if s['family']=='artisan' else 'collection-models.json';info=meta[mf][key][kind];rng=random.Random(key+kind);print('REFINE',key,kind,flush=True)
 for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
 tmp=TMP/(key+'-'+kind+'.glb');tmp.write_bytes(baseline.read('models/'+key+'/'+kind+'.glb'));bpy.ops.import_scene.gltf(filepath=str(tmp));root=next(o for o in bpy.data.objects if o.parent is None);builders={};mats={}
 def use(tag,col='#ffffff',**kw):
  if tag not in builders:builders[tag]=Builder();mats[tag]=material(tag,key,col,**kw)
  return builders[tag]
 def remove(prefix):
  for o in list(bpy.data.objects):
   if o.name.startswith(prefix):bpy.data.objects.remove(o,do_unlink=True)
 def replace(prefix,m):
  for o in bpy.data.objects:
   if o.type=='MESH' and o.name.startswith(prefix):o.data.materials.clear();o.data.materials.append(m)
 core=s['family']!='artisan'
 if core:
  m=material('ResinShell',key,'#f8f7ff',rough=.10,trans=.94);bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['IOR'].default_value=1.25;bs.inputs['Coat Weight'].default_value=.12;bs.inputs['Specular IOR Level'].default_value=.20;replace('CrystalShell_',m);field=use('ConceptField',tex=key,rough=.31,metal=.05,emit=.08)
  if key=='midnight-cheeky':remove('RaisedNumerals_');remove('BoldStatements_');numbers=use('Ink',s['ink'],metal=.28,rough=.30);words=use('Statements',s['ink'],metal=.28,rough=.30);mats['Statements']=mats['Ink'];layouts=[]
  if key=='sakura':replace('EmbeddedArtwork_',material('Decoration',key,tex='pink-blossoms',rough=.4,alpha=True))
 else:
  if key=='cotton':
   m=material('Glass',key,'#f6f6ff',rough=.13,trans=.94);bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['IOR'].default_value=1.16;bs.inputs['Coat Weight'].default_value=.15;bs.inputs['Specular IOR Level'].default_value=.16;replace('Surface_',m);replace('Numerals_',material('Ink',key,'#ce2f80',metal=.25,rough=.30));cloudcore=use('CloudInterior',tex='cotton',rough=.65)
  elif key in ['icefoil','twilight']:replace('Surface_',material('Glass',key,'#e9f7ff',rough=.12,trans=.94));field=use('ConceptField',tex=key,rough=.25,metal=.08,emit=.06)
  elif key=='terrarium':replace('Surface_',material('Glass',key,'#f7fff5',rough=.12,trans=.95))
  elif key=='stormglass':replace('Surface_',material('Glass',key,'#acaee4',rough=.13,trans=.75));field=use('StormField',tex=key,rough=.25,emit=1.2)
  elif key=='opal':
   m=material('Opal',key,tex='opal',rough=.09,trans=.48);bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Coat Weight'].default_value=.96;bs.inputs['Coat Roughness'].default_value=.04;replace('Surface_',m)
  elif key in ['fracture','malachite','elderwood','ivory','obsidian','velvet']:
   m=material('Body',key,tex=key,metal=.62 if key=='fracture' else 0,rough=.45 if key=='fracture' else .42 if key in ['elderwood','ivory'] else .18 if key=='malachite' else .82 if key=='velvet' else .65,emit=.65 if key=='obsidian' else 0)
   if key=='velvet':
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Sheen Weight'].default_value=.65;bs.inputs['Sheen Tint'].default_value=(*rgb('#59256f'),1);bs.inputs['Specular IOR Level'].default_value=.10;bs.inputs['Coat Weight'].default_value=0
   replace('Surface_',m)
  if key=='cathedral':
   for o in bpy.data.objects:
    if o.type=='MESH' and o.name.startswith('Pane'):
     i=int(o.name[4]) if o.name[4].isdigit() else 0;o.data.materials.clear();o.data.materials.append(material('Pane',key,['#8228cb','#bb57e4','#6432b8'][i%3],rough=.22,trans=.22,emit=.30))
   remove('GothicTracery_')
  if key=='ivory':remove('Relief_')
  if key in ['twilight','stormglass']:
   for ob in bpy.data.objects:
    if ob.type=='MESH' and ob.name.startswith('Surface_'):
     bs=ob.data.materials[0].node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*rgb('#f2f5ff'),1);bs.inputs['IOR'].default_value=1.25;bs.inputs['Transmission Weight'].default_value=.98;bs.inputs['Coat Weight'].default_value=.12;bs.inputs['Specular IOR Level'].default_value=.15
 base=shapes['d10' if kind=='d100' else kind];vs=[Vector(v).normalized()*info['radius'] for v in base['vertices']]
 for fi,f in enumerate(info['faces']):
  n=Vector(f['normal']);right=Vector(f['right']);up=Vector(f['up']);poly=[vs[i] for i in f['indices']];centre=sum(poly,Vector())/len(poly);local=[Vector(((v-centre).dot(right),(v-centre).dot(up))) for v in poly];r=min(abs(a.x*b.y-a.y*b.x)/(b-a).length for a,b in zip(local,local[1:]+local[:1]))
  def xyz(q,z=0):return centre+right*q.x+up*q.y+n*z
  def line(b,a,c,w=.35,z=.5):tube(b,xyz(Vector(a),z),xyz(Vector(c),z),w)
  def uvs(qs):
   x0=min(q.x for q in local);x1=max(q.x for q in local);y0=min(q.y for q in local);y1=max(q.y for q in local);return [((q.x-x0)/(x1-x0),(q.y-y0)/(y1-y0)) for q in qs]
  if core or key in ['icefoil','twilight','stormglass']:
   qs=[q*.982 for q in local];field.add([xyz(q,-.65) for q in qs],[tuple(range(len(qs)))],uvs(qs))
  if key=='midnight-cheeky':
   label=f['label'];value=f['value']
   if kind=='d4':
    for vi in f['indices']:u=(vs[vi]-centre).normalized();text_mesh(numbers,str(label[str(vi)]),centre+(vs[vi]-centre)*.57+n*.65,u.cross(n).normalized(),u,n,23,28)
   elif kind=='d20' and value in [1,20]:layouts.append(build_statement(words,local,xyz,right,up,n,r,value))
   else:
    size=r*1.02;text_mesh(numbers,label,centre+n*.65,right,up,n,size,r*1.37)
    if label in ['6','9']:
     q=Vector((0,-size*.63));bw=size*.11;bh=size*.023;numbers.add([xyz(q+v,.9) for v in [Vector((-bw,-bh)),Vector((bw,-bh)),Vector((bw,bh)),Vector((-bw,bh))]],[(0,1,2,3)])
  if key in ['grove','familiar','honey'] and kind=='d20' and f['value']==20:
   if key=='honey':remove('Nat20Emblem_')
   icon='fairy' if key=='grove' else 'cat' if key=='familiar' else 'bee';b=use('Emblem','#140b23',metal=0,rough=.35,tex=icon+'-icon',alpha=True);w=r*.88;qs=[Vector((-w,-w)),Vector((w,-w)),Vector((w,w)),Vector((-w,w))];b.add([xyz(q,.95) for q in qs],[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)]);f['label']='emblem:'+icon+'-icon'
   if key in ['grove','familiar']:
    b=use('WoodlandBorder','#21102c',rough=.6);pts=[Vector(((-.77+t*1.52)*r,(-.68+.18*math.sin(t*math.pi))*r)) for t in [i/16 for i in range(17)]]
    for a,c in zip(pts,pts[1:]):line(b,a,c,r*.025,.45)
    if key=='grove':
     for sign in [-1,1]:
      q=Vector((sign*r*.60,-r*.53));line(b,q,q+Vector((0,r*.26)),r*.025,.5);ball(b,xyz,q+Vector((0,r*.28)),(r*.17,r*.07,r*.025),.5,8,3)
  if key=='moon' and kind=='d20' and f['value']==20:
   remove('Nat20Emblem_');b=use('LunarCrescent','#e1d9f2',metal=.75,rough=.24);rr=r*.70;outline=[Vector((math.cos(math.pi/3+i/40*math.pi*4/3),math.sin(math.pi/3+i/40*math.pi*4/3)))*rr for i in range(41)]+[Vector((.05+.45*t*t,t*math.sqrt(3)/2))*rr for t in [-1+i/30*2 for i in range(31)]];count=len(outline);b.add([xyz(q,z) for z in [.65,1.55] for q in outline],[tuple(reversed(range(count))),tuple(range(count,count*2))]+[(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)])
  if key=='tide' and kind=='d20' and f['value']==20:
   remove('Nat20Emblem_');b=use('SculptedCrab','#dfb54c',metal=.58,rough=.25);ball(b,xyz,Vector((0,-r*.03)),(r*.36,r*.22,r*.10),1.0,12,6)
   for sign in [-1,1]:
    for j in range(3):
     pts=[Vector((sign*.25*r,(-.07-j*.06)*r)),Vector((sign*.57*r,(-.10-j*.16)*r)),Vector((sign*.73*r,(-.05-j*.23)*r))]
     for a,c in zip(pts,pts[1:]):line(b,a,c,r*.027,1.0)
    line(b,(sign*.14*r,.10*r),(sign*.17*r,.30*r),r*.025,1.2);ball(b,xyz,Vector((sign*.17*r,.30*r)),(r*.045,r*.045,r*.035),1.2,6,3);line(b,(sign*.27*r,.07*r),(sign*.58*r,.30*r),r*.035,1.0);line(b,(sign*.58*r,.30*r),(sign*.57*r,.48*r),r*.04,1.0);pts=[Vector((sign*(.57+.13*math.cos(a)),.56+.16*math.sin(a)))*r for a in [math.pi*.05+i/16*math.pi*1.65 for i in range(17)]]
    for a,c in zip(pts,pts[1:]):line(b,a,c,r*.035,1.0)
  if key=='cotton':
   cloudcore.add([v*.91 for v in poly],[tuple(range(len(poly)))],uvs([q*.91 for q in local]))
   for j,(cx,cy,c) in enumerate([(-.47,.32,'#ee95ce'),(.44,.35,'#b3a3de'),(0,-.48,'#ee95ce'),(0,0,'#88d2e2')]):
    cx+=rng.uniform(-.15,.15);cy+=rng.uniform(-.15,.15);b=use('Cloud'+str(j),c,rough=.64)
    for dx,dy,sz in [(-.21,-.03,.73),(0,.10,1),(.22,-.05,.74)]:ball(b,xyz,Vector(((cx+dx)*r,(cy+dy)*r)),(r*.48*sz,r*.40*sz,r*.27),-r*.28,10,6)
  if key in ['aurora','icefoil']:
   for j in range(8 if key=='aurora' else 13):
    b=use('PrismShard'+str(j%4),(['#23c5e3','#d43ba7','#784cc5','#f4c159'] if key=='aurora' else ['#88edf4','#f2a1d9','#d6c4f7','#eefaff'])[j%4],metal=.55,rough=.23);a=rng.uniform(0,math.tau);q=Vector((math.cos(a),math.sin(a)))*r*rng.uniform(.2,.85);w=rng.uniform(.08,.24)*r;b.add([xyz(q+Vector((-w,0)),-.12),xyz(q+Vector((w,w*.65)),-.12),xyz(q+Vector((w*.25,-w)),-.12)],[(0,1,2)])
  if key=='sakura':
   for j,(xx,yy) in enumerate([(-.53,.08),(.50,-.30)]):
    q=Vector((xx*r,yy*r));b=use('BlossomPetals'+str(j),'#ef91b8' if j==0 else '#f8bfd9',rough=.40)
    for k in range(5):a=k*math.tau/5;ball(b,xyz,q+Vector((math.sin(a),math.cos(a)))*r*.14,(r*.14,r*.13,r*.045),.02,6,3)
    ball(use('BlossomCentres','#e49e66',rough=.5),xyz,q,(r*.065,r*.065,r*.035),.12,6,3)
  if key in ['elderwood','ivory','malachite']:
   b=use('BotanicalCarving','#9f6738' if key=='elderwood' else '#796045' if key=='ivory' else '#d2af63',metal=.5 if key=='malachite' else 0,rough=.42)
   for a,c in zip(local,local[1:]+local[:1]):
    a=a*.78;c=c*.78;direction=c-a;mid=(a+c)*.5;inward=(-mid).normalized();pts=[a.lerp(c,t/10)+inward*math.sin(t/10*math.pi)*r*.12 for t in range(11)]
    for v,w in zip(pts,pts[1:]):line(b,v,w,.28 if key=='ivory' else .48,.5)
    if key!='malachite':
     for t in [.22,.43,.65,.83]:
      q=a.lerp(c,t);u=direction.normalized();w=inward*(1 if int(t*10)%2 else -1);tip=q+w*r*.19+u*r*.04;side=u*r*.065;b.add([xyz(q,.4),xyz((q+tip)*.5-side,.7),xyz(tip,.4),xyz((q+tip)*.5+side,.7),xyz((q+tip)*.5,1.25)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)])
  if key=='cathedral':
   b=use('GothicTracery','#20122e',rough=.55,metal=.2);inner=[q*.90 for q in local]
   def lead(a,c,w=.065):
    v=c-a
    if v.length<1e-5:return
    wv=Vector((-v.y,v.x)).normalized()*r*w/2;qs=clip_polygon([a-wv,c-wv,c+wv,a+wv],inner)
    if len(qs)>2:b.add([xyz(q,.55) for q in qs],[tuple(range(len(qs)))])
   for offset,width,height in [(0,.72,1.45),(-.36,.29,.55),(.36,.29,.55)]:
    bottom=-.82*r;top=height*r;spring=.18*r;arch=[Vector(((offset-width)*r,bottom)),Vector(((offset-width)*r,spring))]
    for j in range(1,13):t=j/12;arch.append(Vector(((offset-width*(1-t)**2)*r,spring*(1-t)**2+2*(1-t)*t*(top-.13*r)+t*t*top)))
    for j in range(1,13):t=j/12;arch.append(Vector(((offset+width*t*t)*r,top*(1-t)**2+2*(1-t)*t*(top-.13*r)+t*t*spring)))
    arch.append(Vector(((offset+width)*r,bottom)))
    for a,c in zip(arch,arch[1:]+arch[:1]):lead(a,c,.075)
   polygon_ring(b,poly,n,[(.99,0),(.97,1.1),(.89,1.1),(.87,0)])
  if key=='terrarium':
   moss=use('GardenMoss','#548443',rough=.75);cap=use('GardenCaps','#b63132',rough=.40);stem=use('GardenStems','#efdeb1',rough=.55);dots=use('GardenSpots','#fff3da',rough=.5)
   for j,(xx,yy) in enumerate([(-.46,-.30),(.42,-.54)]):
    q=Vector((xx*r,yy*r));ball(moss,xyz,q+Vector((0,-r*.10)),(r*.38,r*.17,r*.11),-.18*r,8,4);line(stem,q,q+Vector((0,r*.29)),r*.045,-r*.12);q+=Vector((0,r*.32));ball(cap,xyz,q,(r*.25,r*.12,r*.13),-r*.08,10,4)
    for a in [0,2,4]:ball(dots,xyz,q+Vector((math.cos(a)*r*.12,math.sin(a)*r*.05)),(r*.027,r*.022,r*.017),r*.055,6,3)
  if key=='stormglass':
   b=use('FaceLightning','#d7f3ff',rough=.3,emit=4);pts=[Vector((r*(-.75+i*.2),r*(.65-i*.16+rng.uniform(-.15,.15)))) for i in range(8)]
   for a,c in zip(pts,pts[1:]):line(b,a,c,.60,-.10)
   for j in [2,4,6]:line(b,pts[j],pts[j]+Vector((r*.22,r*.35)),.35,-.10)
 if key in ['grove','familiar'] and kind=='d20':
  import bmesh
  for o in list(bpy.data.objects):
   if o.type=='MESH' and (o.name.startswith('RaisedNumerals_') or o.name.startswith('EmbeddedArtwork_')):
    bm=bmesh.new();bm.from_mesh(o.data);doomed=[f for f in bm.faces if max(info['faces'],key=lambda g:f.calc_center_median().dot(Vector(blender_coord(g['normal']))))['value']==20];bmesh.ops.delete(bm,geom=doomed,context='FACES');bm.to_mesh(o.data);bm.free()
 if key=='midnight-cheeky':root['statementLayout']=json.dumps(layouts);info['statementLayout']=layouts
 for tag,b in builders.items():
  name='RaisedNumerals' if key=='midnight-cheeky' and tag=='Ink' else 'BoldStatements' if key=='midnight-cheeky' and tag=='Statements' else tag
  if b.v:o=b.object(name+'_'+key,mats[tag]);o.parent=root
 meshes=[o for o in bpy.data.objects if o.type=='MESH']
 for o in meshes:bpy.context.view_layer.objects.active=o;tri=o.modifiers.new('Portable triangles','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name);o.data.calc_loop_triangles()
 root['glow']=meshes[0].name;root['conceptRevision']='1.3.0';bpy.ops.object.select_all(action='SELECT');out=ROOT/'models'/key/(kind+'.glb');bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,export_yup=True,export_apply=True,export_extras=True,export_tangents=True,export_animations=False,export_cameras=False,export_lights=False)
 raw=out.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+ln]);binary=raw[20+ln:];extensions=set(doc.get('extensionsUsed',[]))
 # Spherical UV seams in the mirrored Opalite ink can yield unused zero
 # tangents. These materials have no normal map and do not need tangents.
 if key=='opal':
  for mesh in doc['meshes']:
   for primitive in mesh['primitives']:
    if not doc['materials'][primitive['material']].get('normalTexture'):primitive['attributes'].pop('TANGENT',None)
 for m in doc['materials']:
  tag=m['name'].split('__')[0];ext=m.setdefault('extensions',{})
  if tag in ['Eda_ResinShell','Eda_Glass','Eda_Opal']:ext['KHR_materials_volume']={'thicknessFactor':2,'attenuationDistance':900,'attenuationColor':[.99,.99,1]};m['doubleSided']=False
  if tag=='Eda_Pane':ext.pop('KHR_materials_volume',None)
  if key=='opal' and tag in ['Eda_Opal','Eda_RainbowInk']:ext['KHR_materials_iridescence']={'iridescenceFactor':1,'iridescenceIor':1.3,'iridescenceThicknessMinimum':80,'iridescenceThicknessMaximum':650}
  if tag.startswith('Eda_PrismShard'):ext['KHR_materials_iridescence']={'iridescenceFactor':1,'iridescenceIor':1.3,'iridescenceThicknessMinimum':110,'iridescenceThicknessMaximum':480};m['doubleSided']=True
  if tag in ['Eda_Emblem','Eda_Decoration']:m['alphaMode']='MASK';m['alphaCutoff']=.25;m['doubleSided']=True
  extensions.update(ext)
 doc['extensionsUsed']=sorted(extensions);blob=json.dumps(doc,separators=(',',':')).encode();blob+=b' '*((-len(blob))%4);out.write_bytes(struct.pack('<III',0x46546c67,2,20+len(blob)+len(binary))+struct.pack('<II',len(blob),0x4e4f534a)+blob+binary)
 info.update(triangles=sum(len(o.data.loop_triangles) for o in meshes),meshes=len(meshes),conceptRevision='1.3.0');(ROOT/'docs'/mf).write_text(json.dumps(meta[mf],indent=2)+'\n');print('REFINED',key,kind,info['triangles'],flush=True)
for row in rows:
 if selected and row['key'] not in selected:continue
 for kind in types:build(row,kind)
