"""Author complete original crystal/resin sets. Blender 4.3+, no online assets.
blender -b --python-exit-code 1 --python tools/build_collection.py
Optional: -- --styles aurora,amethyst (for a bounded rebuild).
"""
import bpy,math,json,random,sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_models import Builder,text_mesh,DATA,blender_coord,clip_polygon
from cheeky_lettering import build_statement
from amethyst_crystals import mineral_core
ROOT=Path(__file__).resolve().parents[1]
STYLES=json.loads((ROOT/'tools/styles.json').read_text())
META=ROOT/'docs/collection-models.json'
stats=json.loads(META.read_text()) if META.exists() else {}
types=sys.argv[sys.argv.index('--types')+1].split(',') if '--types' in sys.argv else ['d4','d6','d8','d10','d12','d20','d100']
selected=None
if '--styles' in sys.argv:selected=sys.argv[sys.argv.index('--styles')+1].split(',')

def linear(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def rgb(h):return tuple(linear(int(h.lstrip('#')[i:i+2],16)/255) for i in (0,2,4))
def material(tag,style,colour='#ffffff',metal=0,rough=.1):
    m=bpy.data.materials.new('Eda_'+tag+'__'+style['key']);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb(colour),1)
    p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    p.inputs['Coat Weight'].default_value=.3;p.inputs['Coat Roughness'].default_value=.10
    return m
def image_node(m,name):
    n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(ROOT/'textures/collection'/name),check_existing=True);return n
def artwork(style,name,ink=False):
    m=material('Emblem' if ink else 'Decoration',style,style['ink'] if ink else '#ffffff',.7 if ink and style['ink'] not in ['#12101c','#151009','#171420'] else 0,.2)
    n=image_node(m,name+'.png');p=m.node_tree.nodes.get('Principled BSDF')
    if not ink:m.node_tree.links.new(n.outputs['Color'],p.inputs['Base Color'])
    m.node_tree.links.new(n.outputs['Alpha'],p.inputs['Alpha']);m.surface_render_method='DITHERED'
    return m
def colour_attributes(obj,colour_values):
    attr=obj.data.color_attributes.new(name='Colour',type='FLOAT_COLOR',domain='POINT')
    for target,value in zip(attr.data,colour_values):target.color=(*value,1)
    nt=obj.data.materials[0].node_tree;n=nt.nodes.new('ShaderNodeVertexColor');n.layer_name='Colour'
    nt.links.new(n.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color'])

def fey_colours(obj,radius,core=False):
    """Colour is carried by the exported mesh, shared by the game and preview."""
    cyan=Vector(rgb('#126bb8' if core else '#52d4e9'))
    pink=Vector(rgb('#ff47b1' if core else '#ff6acb'))
    colours=[]
    for v in obj.data.vertices:
        q=v.co/radius
        band=math.exp(-((q.z+.06+math.sin(q.x*4)*.10)/(.63 if core else .49))**2)
        colours.append(tuple(cyan.lerp(pink,band)))
    colour_attributes(obj,colours)

def sphere(style,radius):
    if style.get('design')=='amethyst-mineral':return mineral_core(style,radius,Builder,material,image_node)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=radius,location=(0,0,0))
    ob=bpy.context.object;ob.name='LiquidCore_'+style['key']
    for p in ob.data.polygons:p.use_smooth=True
    m=material('Core',style,style['coreA'],.14,.29)
    nt=m.node_tree;nt.links.new(image_node(m,'core-cloud.png').outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color'])
    n=image_node(m,'core-normal.png');n.image.colorspace_settings.name='Non-Color'
    normal=nt.nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.2
    nt.links.new(n.outputs['Color'],normal.inputs['Color']);nt.links.new(normal.outputs['Normal'],nt.nodes.get('Principled BSDF').inputs['Normal'])
    ob.data.materials.append(m)
    if style.get('design')=='fairy-bloom':
        # A softly irregular cloud avoids a visibly perfect ball in clear resin.
        for v in ob.data.vertices:
            q=v.co/radius;v.co*=.92+.055*math.sin(q.x*8+q.y*4)*math.sin(q.z*7)
        p=nt.nodes.get('Principled BSDF');p.inputs['Metallic'].default_value=0;p.inputs['Transmission Weight'].default_value=.35;p.inputs['Roughness'].default_value=.28
        fey_colours(ob,radius,True)
    return ob

def build(style,kind):
    print('BUILD',style['key'],kind,flush=True)
    for ob in list(bpy.data.objects):bpy.data.objects.remove(ob,do_unlink=True)
    shape=DATA['d10' if kind=='d100' else kind];radius=shape['scale']*100
    verts=[Vector(v).normalized()*radius for v in shape['vertices']]
    faces=[f[:-1] for f in shape['faces']]
    seed=sum((i+1)*ord(c) for i,c in enumerate(style['key']+kind));rng=random.Random(seed)
    shell=Builder();shell.add(verts,faces)
    body=shell.object('CrystalShell_'+style['key'],material('ResinShell',style,style['bodyA'],0,.065))
    bpy.context.view_layer.objects.active=body;body.select_set(True)
    bevel=body.modifiers.new('Polished sharp edges','BEVEL');bevel.width=.70;bevel.segments=2
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    if style.get('design')=='fairy-bloom':fey_colours(body,radius)
    ink=Builder();decals=Builder();emblem=Builder();foil=Builder();leaf=Builder()
    records=[];core_radius=None;statements=[];word_mesh=Builder()
    vertex_values={}
    if kind=='d4':
        for f,value in zip(faces,shape['faceValues']):vertex_values[next(i for i in range(4) if i not in f)]=value
    for fi,(indices,value) in enumerate(zip(faces,shape['faceValues'])):
        poly=[verts[i] for i in indices];center=sum(poly,Vector())/len(poly)
        normal=(poly[1]-poly[0]).cross(poly[2]-poly[0]).normalized()
        up=(max(poly,key=lambda v:(v-center).length)-center).normalized() if kind in ('d10','d100') else ((poly[-1]+poly[-2])*.5-center).normalized() if kind=='d6' else (poly[-1]-center).normalized()
        right=up.cross(normal).normalized();local=[Vector(((v-center).dot(right),(v-center).dot(up))) for v in poly]
        inradius=min(abs(a.x*b.y-a.y*b.x)/(b-a).length for a,b in zip(local,local[1:]+local[:1]))
        core_radius=min(core_radius or 10000,center.length*.86)
        def xyz(q,z=0):return center+right*q.x+up*q.y+normal*z
        if kind=='d4':
            for index in indices:
                u=(verts[index]-center).normalized();r=u.cross(normal).normalized()
                text_mesh(ink,str(vertex_values[index]),center+(verts[index]-center)*.57+normal*.65,r,u,normal,23,28)
            label={str(i):vertex_values[i] for i in indices}
        else:
            label='00' if kind=='d100' and value==10 else str(value*10) if kind=='d100' else '0' if kind=='d10' and value==10 else str(value)
            if kind=='d20' and style.get('rude') and value in (1,20):label='FUCK\nME' if value==1 else 'FUCK\nYOU'
            if kind=='d20' and value==20 and style.get('icon'):
                label='emblem:'+style['icon'];r=inradius*.65
                qs=[Vector((-r,-r)),Vector((r,-r)),Vector((r,r)),Vector((-r,r))]
                emblem.add([xyz(q,.9) for q in qs],[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)])
            elif kind=='d20' and style.get('rude') and not style.get('classicLettering') and value in (1,20):
                statements.append(build_statement(word_mesh,local,xyz,right,up,normal,inradius,value))
            else:
                size=inradius*1.02
                text_mesh(ink,label,center+normal*.65,right,up,normal,size,inradius*1.37)
                if label in ('6','9'):
                    q=Vector((0,-size*.63));r=size*.11;w=size*.023
                    ink.add([xyz(q+p,.9) for p in [Vector((-r,-w)),Vector((r,-w)),Vector((r,w)),Vector((-r,w))]],[(0,1,2,3)])
        if style.get('decoration'):
            minx=min(p.x for p in local);maxx=max(p.x for p in local);miny=min(p.y for p in local);maxy=max(p.y for p in local)
            decals.add([xyz(q*.97,-.40) for q in local],[tuple(range(len(local)))],[((q.x-minx)/(maxx-minx),1-(q.y-miny)/(maxy-miny)) for q in local])
        if style.get('leaf'):
            for corner in local:
                for k in range(9):
                    c=corner*.72+Vector((rng.uniform(-7,7),rng.uniform(-7,7)));w=rng.uniform(4,11)
                    outline=[c+Vector((math.cos(a*math.tau/7)*w*rng.uniform(.7,1.1),math.sin(a*math.tau/7)*w*rng.uniform(.6,1.0))) for a in range(7)]
                    outline=clip_polygon(outline,[p*.97 for p in local])
                    if len(outline)>2:
                        leaf.add([xyz(q,.25+rng.uniform(-.15,.15)) for q in outline],[tuple(range(len(outline)))])
        records.append({'indices':indices,'value':value,'label':label,'normal':list(normal),'up':list(up),'right':list(right)})
    objects=[body]
    inkmat=material('Ink',style,style['ink'],.8 if style['ink'] not in ['#12101c','#151009','#171420'] else .05,.19)
    objects.append(ink.object('RaisedNumerals_'+style['key'],inkmat))
    if word_mesh.v:
        objects.append(word_mesh.object('BoldStatements_'+style['key'],inkmat))
    if emblem.v:objects.append(emblem.object('Nat20Emblem_'+style['key'],artwork(style,style['icon'],True)))
    if decals.v:objects.append(decals.object('EmbeddedArtwork_'+style['key'],artwork(style,style['decoration'])))
    if leaf.v:objects.append(leaf.object('GoldLeafInclusions_'+style['key'],material('GoldLeaf',style,'#d9a248',1,.29)))
    if style['family']=='core':
        objects.append(sphere(style,core_radius));particles=Builder();colours=[]
        for j in range(768):
            direction=Vector((rng.gauss(0,1),rng.gauss(0,1),rng.gauss(0,1))).normalized()
            p=direction*core_radius*rng.uniform(1.005,1.022)
            axis=Vector((0,1,0)) if abs(direction.y)<.9 else Vector((1,0,0))
            r=direction.cross(axis).normalized();u=direction.cross(r).normalized();s=rng.uniform(.16,.65)
            particles.add([p+(-r-u)*s,p+(r-u)*s,p+(r+u)*s,p+(-r+u)*s],[(0,1,2,3)])
            palette=['#ffffff','#dae8ff','#ffd8ef','#c2fcff'] if style['key']!='honey' else ['#fff2b0','#ffda47','#ffffff']
            colours.extend([rgb(rng.choice(palette))]*4)
        ob=particles.object('SuspendedGlitter_'+style['key'],material('CoreGlitter',style,'#ffffff',.88,.15));ob['castShadow']=False;colour_attributes(ob,colours);objects.append(ob)
    else:
        colours=[]
        for j in range(62):
            direction=Vector((rng.gauss(0,1),rng.gauss(0,1),rng.gauss(0,1))).normalized()
            p=direction*core_radius*rng.uniform(.25,1.08);n=Vector((rng.random()-.5,rng.random()-.5,rng.random()-.5)).normalized()
            r=n.cross(Vector((0,1,0))).normalized();u=n.cross(r).normalized();w=rng.uniform(4,13);count=rng.randint(3,6)
            pts=[p+r*math.cos(i*math.tau/count)*w+u*math.sin(i*math.tau/count)*w*.65 for i in range(count)]
            foil.add(pts,[tuple(range(count))]);colours.extend([rgb(rng.choice(['#e5fbff','#baf5ff','#faadee','#d1c5ff','#fdf3b2']))]*count)
        ob=foil.object('HolographicFoil_'+style['key'],material('HoloFoil',style,'#ffffff',.85,.15));colour_attributes(ob,colours);objects.append(ob)
    root=bpy.data.objects.new('Eda_'+style['key']+'_'+kind,None);bpy.context.collection.objects.link(root)
    root['glow']=next((o.name for o in objects if o.name.startswith('LiquidCore_')),objects[-1].name)
    root['dieType']=kind;root['style']=style['key'];root['faceValues']=json.dumps(shape['faceValues'])
    if statements:root['statementLayout']=json.dumps(statements)
    for ob in objects:
        ob.parent=root;ob['castShadow']=ob.get('castShadow',True)
        bpy.context.view_layer.objects.active=ob
        m=ob.modifiers.new('Portable triangles','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects+[root]:ob.select_set(True)
    directory=ROOT/'models'/style['key'];directory.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(directory/(kind+'.glb')),export_format='GLB',use_selection=True,export_yup=True,export_apply=True,export_extras=True,export_tangents=True,export_animations=False,export_cameras=False,export_lights=False)
    triangles=0
    for ob in objects:ob.data.calc_loop_triangles();triangles+=len(ob.data.loop_triangles)
    stats.setdefault(style['key'],{})[kind]={'statementLayout':statements,'triangles':triangles,'meshes':len(objects),'coreRadius':core_radius,'particles':768 if style['family']=='core' else 0,'radius':radius,'faces':records}
    print('DONE',style['key'],kind,triangles,'triangles',flush=True)

for style in STYLES:
    if style['family'] not in ['core','foil'] or (selected and style['key'] not in selected):continue
    for kind in types:build(style,kind)
    META.write_text(json.dumps(stats,indent=2))
print('Collection models exported.',flush=True)
