from pathlib import Path
import bpy, sys, json, math, hashlib, gc
from mathutils import Matrix,Vector,Quaternion
import os
R=Path(os.environ['EDA_PROJECT']).resolve()
O=Path(__file__).resolve().parent
for folder in ['proposed','actualsets','reverse','runicset']:(O/folder).mkdir(exist_ok=True)
styles=json.loads((R/'docs/organic-overhaul-plan.json').read_text())['styles']
meta=[json.loads((R/'docs'/name).read_text()) for name in ['model-metadata.json','collection-models.json','artisan-models.json','auxiliary-models.json']]
params=sys.argv[sys.argv.index('--')+1:]
kinds=[('d2',1),('dc',0),('d4',1),('d6',4),('df',-1),('d8',8),('d10',9),('d12',12),('d20',1),('d100',8)]
def bc(v):return Vector((v[0],-v[2],v[1]))
def area(loc,en,x,y,c):
 bpy.ops.object.light_add(type='AREA',location=loc)
 o=bpy.context.object;o.data.energy=en;o.data.shape='RECTANGLE';o.data.size=x;o.data.size_y=y;o.data.color=c
 o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
def make_scene(cols, dim, ns):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=ns;s.cycles.max_bounces=10;s.cycles.transmission_bounces=8;s.cycles.use_denoising=False
 s.render.threads_mode='FIXED';s.render.threads=8
 s.render.resolution_x=dim*cols;s.render.resolution_y=dim*(2 if cols==5 else 1);s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.film_transparent=False
 w=bpy.data.worlds.new('Cool ambient');s.world=w;w.use_nodes=True
 bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.57,.64,.8,1);bg.inputs[1].default_value=.72
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
 area((-6,-5,10),1150,7,3.5,(1,.93,.84));area((8,2,7),820,5,2,(.74,.85,1));area((0,7,4),480,9,1,(1,.89,.79))
 bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.02));ground=bpy.context.object
 m=bpy.data.materials.new('Table');m.use_nodes=True;bs=m.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(.016,.023,.039,1);bs.inputs['Roughness'].default_value=.92;bs.inputs['Specular IOR Level'].default_value=.02;ground.data.materials.append(m)
 bpy.ops.object.camera_add(location=(0,0,14));cam=bpy.context.object;cam.rotation_euler=(0,0,0);cam.data.type='ORTHO';cam.data.ortho_scale=cols*2.32;s.camera=cam
 return s
def put(row,kind,value,x,y,patched=False):
 key=row['key'];family=row['catalog']['family']
 path=R/'models'/('' if family=='dragon' else key)/(kind+'.glb') if not patched else O/'repair/d20.glb'
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(path));new=[o for o in bpy.data.objects if o not in before];par=bpy.data.objects.new('Test_'+kind,None);bpy.context.collection.objects.link(par)
 for ob in new:
  if ob.parent not in new:ob.parent=par
 data=meta[3][key][kind] if kind in ['d2','dc','df'] else meta[0][kind] if family=='dragon' else meta[2][key][kind] if family=='artisan' else meta[1][key][kind]
 face=next(f for f in data['faces'] if f['value']==value)
 src=Matrix((bc(face['right']),bc(face['up']),bc(face['normal']))).transposed()
 par.rotation_mode='QUATERNION';par.rotation_quaternion=src.transposed().to_quaternion();par.scale=(.01,.01,.01)
 if kind=='d4' and key!='runic':par.rotation_quaternion=Quaternion((0,1,0),math.pi)@par.rotation_quaternion
 if key!='runic' and kind in ['d4','d6','df']:
  angle=32 if kind=='d4' else 19
  par.rotation_quaternion=Quaternion((1,0,0),math.radians(-angle))@par.rotation_quaternion
  if kind!='d4':par.rotation_quaternion=Quaternion((0,1,0),math.radians(-23))@par.rotation_quaternion
 bpy.context.view_layer.update()
 limits=[]
 for ob in new:
  if ob.type=='MESH':
   import numpy as np
   vs=np.empty(len(ob.data.vertices)*3,dtype=np.float32)
   ob.data.vertices.foreach_get('co',vs);mat=np.array(ob.matrix_world);limits.append((vs.reshape(-1,3)@mat[2,:3]).min()+mat[2,3])
 par.location=(x,y,-min(limits)+.012)
 return (kind,value,hashlib.sha256(path.read_bytes()).hexdigest())
def finish(s,name,info):
 dest=O/'actualsets'/(name+'.png')
 s.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
 dest.with_suffix('.json').write_text(json.dumps(info))
 print('SAVED',name,flush=True)
if 'pair' in params:
 r=next(x for x in styles if x['key']=='emberfrost')
 sc=make_scene(1,560,32)
 for fixed in [False,True]:
  sc=make_scene(1,560,32);finish(sc,'corrected' if fixed else 'original',[put(r,'d20',20,0,0,fixed)])
else:
 for r in styles:
  k=r['key']
  if params and k not in params:continue
  if (O/'actualsets'/(k+'.json')).exists():continue
  sc=make_scene(5,208,10)
  if k=='runic':sc.camera.data.ortho_scale=5*3.25
  info=[put(r,kind,v,(i%5-2)*2.32,(.5-i//5)*2.32) for i,(kind,v) in enumerate(kinds)]
  finish(sc,k,info)
