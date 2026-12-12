"""Render actual exported GLBs with Cycles CPU, without an external browser.
-- --styles key,key --full-set --samples 16 --size 1100
"""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1]
styles=json.loads((ROOT/'tools/styles.json').read_text());selected=sys.argv[sys.argv.index('--styles')+1].split(',') if '--styles' in sys.argv else None
auxiliary='--auxiliary' in sys.argv
full='--full-set' in sys.argv or auxiliary;samples=int(sys.argv[sys.argv.index('--samples')+1]) if '--samples' in sys.argv else 16
size=int(sys.argv[sys.argv.index('--size')+1]) if '--size' in sys.argv else 1000
face_value=int(sys.argv[sys.argv.index('--face')+1]) if '--face' in sys.argv else 20
yaw=float(sys.argv[sys.argv.index('--yaw')+1]) if '--yaw' in sys.argv else 0
metas=[json.loads((ROOT/'docs'/name).read_text()) for name in ['model-metadata.json','collection-models.json','artisan-models.json']]
auxmeta=json.loads((ROOT/'docs/auxiliary-models.json').read_text()) if full else {}
OUT=ROOT/'previews/actual';OUT.mkdir(exist_ok=True)
def bc(p):return Vector((p[0],-p[2],p[1]))
def light(name,location,power,scale):
 bpy.ops.object.light_add(type='AREA',location=location);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=scale;o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
def setup():
 for ob in list(bpy.data.objects):bpy.data.objects.remove(ob,do_unlink=True)
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=samples;scene.cycles.max_bounces=12;scene.cycles.transmission_bounces=8;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=6
 scene.render.resolution_x=size;scene.render.resolution_y=round(size*(.65 if auxiliary else .52 if full else 1));scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
 scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.025,.03,.045,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.2
 scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
 light('Softbox',(3,-4,6),700,4);light('Fill',(-4,-1,3),300,3);light('Rim',(1,4,4),700,3)
 bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.02));ground=bpy.context.object
 m=bpy.data.materials.new('Backdrop');m.diffuse_color=(.0025,.003,.005,1);m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.0025,.003,.005,1);m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.68;ground.data.materials.append(m)
 bpy.ops.object.camera_add(location=(0,-10,8) if full else (0,-5,3));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,1.1 if full and not auxiliary else .3 if full else .7))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=11.7 if full else 3.65;scene.camera=cam
 return scene
for s in styles:
 if selected and s['key'] not in selected:continue
 kinds=['d2','dc','df'] if auxiliary else ['d2','dc','d4','d6','df','d8','d10','d12','d20','d100'] if full else ['d20']
 if any(not (ROOT/'models'/('' if s['family']=='dragon' else s['key'])/(k+'.glb')).exists() for k in kinds):continue
 scene=setup();labels=[];source_hashes={}
 if s['key']=='opal':
  # A modest white reflection strip makes a glossy pearl surface inspectable.
  # It is a scene light, not baked colour or an extra emissive material.
  light('Pearl reflection strip',(0,-4,3),60,1)
  strip=bpy.context.object;strip.data.shape='RECTANGLE';strip.data.size=2;strip.data.size_y=.35
 for i,kind in enumerate(kinds):
  before=set(bpy.data.objects);p=ROOT/'models'/('' if s['family']=='dragon' else s['key'])/(kind+'.glb');source_hashes[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest();bpy.ops.import_scene.gltf(filepath=str(p));loaded=[o for o in bpy.data.objects if o not in before]
  parent=bpy.data.objects.new('Display_'+kind,None);bpy.context.collection.objects.link(parent)
  for ob in loaded:
   if ob.parent not in loaded:ob.parent=parent
  info=auxmeta[s['key']][kind] if kind in ['d2','dc','df'] else metas[0][kind] if s['family']=='dragon' else metas[2][s['key']][kind] if s['family']=='artisan' else metas[1][s['key']][kind]
  face=next((f for f in info['faces'] if f['value']==(1 if kind=='d4' else face_value if kind=='d20' else 6 if kind=='d6' else info['faces'][0]['value'])),info['faces'][0])
  src=Matrix((bc(face['right']),bc(face['up']),bc(face['normal']))).transposed();n=Vector((0,-.86,.52));right=Vector((1,0,0));up=n.cross(right);target=Matrix((right,up,n)).transposed()
  parent.rotation_mode='QUATERNION';parent.rotation_quaternion=Quaternion(Vector((0,0,1)),math.radians(yaw))@(target@src.transposed()).to_quaternion();parent.scale=(.01,.01,.01)
  if kind=='d4' and not (s['key']=='runic'):parent.rotation_quaternion=bc(face['normal']).rotation_difference(Vector((0,0,-1)))
  bpy.context.view_layer.update();coords=[ob.matrix_world@Vector(c) for ob in loaded if ob.type=='MESH' for c in ob.bound_box];parent.location.z=-min(p.z for p in coords)+.015
  if full:
   parent.location.x=(i%5-2)*2.45;parent.location.y=2.1 if i<5 else -2.1;scene.camera.data.ortho_scale=13.3
  if auxiliary:parent.location.x=(i-1)*2.6;parent.location.y=0;scene.camera.data.ortho_scale=8.4
  labels.append({'kind':kind,'x':parent.location.x,'y':parent.location.y})
  # A physically metallic surface needs no custom shader to retain its authored
  # sculpture. Preview colours approximate angle-based runtime effects.
  if s['family']=='dragon':
   for ob in loaded:
    if ob.type=='MESH':
     for m in ob.data.materials:
      if m and m.name.startswith('Eda_DragonScales'):
       bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.035,.19,.55,1)
  bpy.context.view_layer.update()
 suffix='-auxiliary' if auxiliary else '-full-set-v'+json.loads((ROOT/'module.json').read_text())['version'] if full else '-d20'+(f'-face{face_value}' if '--face' in sys.argv else '')+(f'-yaw{int(yaw)}' if yaw else '')
 scene.render.filepath=str(OUT/(s['key']+suffix+'.png'));bpy.ops.render.render(write_still=True)
 (OUT/(s['key']+suffix+'.json')).write_text(json.dumps({'style':s['key'],'version':json.loads((ROOT/'module.json').read_text())['version'],'renderer':'Blender Cycles CPU','samples':samples,'size':size,'full_set':full,'source_hashes':source_hashes},indent=2)+'\n')
 print('RENDERED',s['key'],'full set' if full else 'd20',flush=True)
print('Actual GLB rendering complete.',flush=True)
