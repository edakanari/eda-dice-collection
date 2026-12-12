"""Build original jewellery dice in Blender 4.3+.

blender -b --python tools/build_models.py
Only the mathematical collider coordinates and face order are aligned to DsN;
the bevelled bodies, rims, beadwork, scales and extruded typography are original.
"""
import bpy, math, json, sys
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT/'tools/alignment.json').read_text())['shapes']
OUT = ROOT/'models'
OUT.mkdir(exist_ok=True)
FONT = str(ROOT/'tools/fonts/DejaVuSerif.ttf')
if '--font' in sys.argv:
    FONT = sys.argv[sys.argv.index('--font')+1]
font = bpy.data.fonts.load(FONT)
stats = {}

def srgb(v):
    return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4

def material(name, colour, rough, coat=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*[srgb(v) for v in colour],1)
    p.inputs['Metallic'].default_value=1
    p.inputs['Roughness'].default_value=rough
    p.inputs['Coat Weight'].default_value=coat
    p.inputs['Coat Roughness'].default_value=.17
    return m

def map_node(m, filename, colorspace='Non-Color'):
    node=m.node_tree.nodes.new('ShaderNodeTexImage')
    node.image=bpy.data.images.load(str(ROOT/'textures'/filename),check_existing=True)
    node.image.colorspace_settings.name=colorspace
    return node

scales=material('Eda_DragonScales',(.12,.28,.60),.235,.16)
gold=material('Eda_RoseGold',(.83,.53,.39),.205,.16)
for m,filename in [(scales,'scales-orm.png'),(gold,'rose-gold-orm.png')]:
    nt=m.node_tree;p=nt.nodes.get('Principled BSDF');img=map_node(m,filename)
    sep=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(img.outputs['Color'],sep.inputs[0])
    nt.links.new(sep.outputs['Green'],p.inputs['Roughness'])
    nt.links.new(sep.outputs['Blue'],p.inputs['Metallic'])
    if m==scales:
        norm=nt.nodes.new('ShaderNodeNormalMap');norm.inputs['Strength'].default_value=.3
        nt.links.new(map_node(m,'metal-normal.png').outputs['Color'],norm.inputs['Color'])
        nt.links.new(norm.outputs['Normal'],p.inputs['Normal'])
nt=scales.node_tree;nt.links.new(map_node(scales,'scales-colour.png','sRGB').outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color'])

# Work in DsN's Y-up coordinates. Convert vertices to Blender's Z-up only on write.
def blender_coord(p):return (p[0],-p[2],p[1])

class Builder:
    def __init__(self):self.v=[];self.f=[];self.uv=[];self.smooth=[]
    def add(self, verts, faces, uvs=None, smooth=False):
        start=len(self.v);self.v.extend([tuple(v) for v in verts])
        self.uv.extend(uvs or [(0,0)]*len(verts))
        self.f.extend([tuple(start+i for i in f) for f in faces]);self.smooth.extend([smooth]*len(faces))
    def object(self,name,mat):
        mesh=bpy.data.meshes.new(name);mesh.from_pydata([blender_coord(v) for v in self.v],[],self.f);mesh.update()
        layer=mesh.uv_layers.new(name='UVMap')
        for poly,smooth in zip(mesh.polygons,self.smooth):
            poly.use_smooth=smooth
            for li in poly.loop_indices:layer.data[li].uv=self.uv[mesh.loops[li].vertex_index]
        obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj);obj.data.materials.append(mat)
        obj['castShadow']=True
        return obj

def polygon_ring(builder, polygon, normal, rings):
    center=sum(polygon,Vector())/len(polygon);count=len(polygon)
    verts=[center+(v-center)*s+normal*h for s,h in rings for v in polygon]
    faces=[]
    for row in range(len(rings)-1):
        for i in range(count):j=(i+1)%count;faces.append((row*count+i,row*count+j,(row+1)*count+j,(row+1)*count+i))
    builder.add(verts,faces)

glyph_cache={}
def glyph(text):
    if text in glyph_cache:return glyph_cache[text]
    curve=bpy.data.curves.new('glyph','FONT');curve.body=text;curve.font=font
    curve.align_x='CENTER';curve.align_y='CENTER';curve.size=1
    curve.extrude=.018;curve.bevel_depth=.009;curve.bevel_resolution=0;curve.resolution_u=3
    ob=bpy.data.objects.new('glyph',curve);bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active=ob;ob.select_set(True)
    bpy.ops.object.convert(target='MESH')
    mesh=ob.data;verts=[v.co.copy() for v in mesh.vertices];faces=[list(p.vertices) for p in mesh.polygons]
    lo=Vector([min(v[i] for v in verts) for i in range(3)]);hi=Vector([max(v[i] for v in verts) for i in range(3)])
    mid=(lo+hi)/2;verts=[v-Vector((mid.x,mid.y,lo.z)) for v in verts]
    result=(verts,faces,hi-lo);glyph_cache[text]=result
    bpy.data.objects.remove(ob,do_unlink=True)
    return result

def text_mesh(builder,text,origin,right,up,normal,height,maxwidth):
    verts,faces,size=glyph(text);scale=min(height/size.y,maxwidth/size.x)
    out=[origin+right*v.x*scale+up*v.y*scale+normal*v.z*scale for v in verts]
    builder.add(out,faces,smooth=False)

def inside(point, poly, margin=0):
    for a,b in zip(poly,poly[1:]+poly[:1]):
        edge=b-a;cross=edge.x*(point.y-a.y)-edge.y*(point.x-a.x)
        if cross<margin*edge.length:return False
    return True

def clip_polygon(subject, clip):
    """Clip edge scales to the inset face so the relief reaches its border."""
    for a,b in zip(clip,clip[1:]+clip[:1]):
        if not subject:return []
        result=[];edge=b-a
        side=lambda p: edge.x*(p.y-a.y)-edge.y*(p.x-a.x)
        previous=subject[-1];pd=side(previous)
        for current in subject:
            cd=side(current)
            if (pd>=0)!=(cd>=0):result.append(previous+(current-previous)*(pd/(pd-cd)))
            if cd>=0:result.append(current)
            previous=current;pd=cd
        subject=result
    return subject

def make_die(kind):
    print('BUILD',kind,flush=True)
    for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
    shape=DATA['d10' if kind=='d100' else kind]
    radius=shape['scale']*100
    vertices=[Vector(v).normalized()*radius for v in shape['vertices']]
    faces=[f[:-1] for f in shape['faces']]
    metal=Builder();skin=Builder();face_records=[];scale_count=0
    # A small bevel on the original core leaves a sharp, polished jewellery edge.
    core_mesh=bpy.data.meshes.new('core');core_mesh.from_pydata([blender_coord(v) for v in vertices],[],faces);core_mesh.update()
    core=bpy.data.objects.new('core',core_mesh);bpy.context.collection.objects.link(core)
    bpy.context.view_layer.objects.active=core;core.select_set(True)
    bevel=core.modifiers.new('Fine polished edge','BEVEL');bevel.width=.75;bevel.segments=2
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    metal.add([Vector((v.co.x,v.co.z,-v.co.y)) for v in core.data.vertices],[list(p.vertices) for p in core.data.polygons])
    bpy.data.objects.remove(core,do_unlink=True)
    vertex_values={}
    if kind=='d4':
        for f,val in zip(faces,shape['faceValues']):vertex_values[next(v for v in range(4) if v not in f)]=val
    for face_index, (indices,value) in enumerate(zip(faces,shape['faceValues'])):
        poly=[vertices[i] for i in indices];center=sum(poly,Vector())/len(poly)
        normal=(poly[1]-poly[0]).cross(poly[2]-poly[0]).normalized()
        assert normal.dot(center)>0
        # Keep a vertex or the long kite tip at the top of each authored face.
        top=max(poly,key=lambda v:(v-center).length) if len(poly)==4 and kind in ('d10','d100') else poly[-1]
        up=(top-center).normalized();right=up.cross(normal).normalized()
        local=[Vector(((v-center).dot(right),(v-center).dot(up))) for v in poly]
        minx=min(v.x for v in local);maxx=max(v.x for v in local);miny=min(v.y for v in local);maxy=max(v.y for v in local)
        width=maxx-minx;height=maxy-miny
        def xyz(q,z=0):return center+right*q.x+up*q.y+normal*z
        def uv(q):return ((q.x-minx)/width,(q.y-miny)/height)
        skin.add([xyz(v*.90,.18) for v in local],[tuple(range(len(local)))],[uv(v*.90) for v in local])
        polygon_ring(metal,poly,normal,[(.984,.10),(.965,1.23),(.912,1.23),(.892,.22)])
        bead_poly=[v*.865 for v in local]
        spacing=9 if kind=='d4' else 6.2
        br=.80 if kind=='d4' else .65
        for a,b in zip(bead_poly,bead_poly[1:]+bead_poly[:1]):
            count=max(3,round((b-a).length/spacing))
            for j in range(count):
                p=a+(b-a)*(j+.5)/count
                vs=[xyz(p+Vector((math.cos(k*math.tau/8)*br,math.sin(k*math.tau/8)*br)),.25) for k in range(8)]
                vs.append(xyz(p,.25+br*.85))
                metal.add(vs,[(k,(k+1)%8,8) for k in range(8)],smooth=True)
        # Raised overlapping scale plates. Two bevel rings and a domed crown.
        pitch={'d4':14.8,'d6':11.8,'d8':11.4,'d10':9.4,'d100':9.4,'d12':10.2,'d20':10.6}[kind]
        footprint=[Vector(p) for p in [(-.47,.32),(-.5,0),(-.35,-.25),(0,-.46),(.35,-.25),(.5,0),(.47,.32),(0,.43)]]
        row=0;y=miny
        while y<=maxy:
            x=minx-(pitch*.5 if row%2 else 0)
            while x<=maxx:
                p=Vector((x,y));outer=[p+t*pitch*.97 for t in footprint]
                outer=clip_polygon(outer,[v*.847 for v in local])
                if len(outer)>=3:
                    cp=sum(outer,Vector((0,0)))/len(outer);count=len(outer)
                    coords=outer+[cp+(q-cp)*.78 for q in outer]+[cp+Vector((0,pitch*.02))]
                    zs=[.26]*count+[.83]*count+[1.02]
                    fs=[]
                    for k in range(count):
                        j=(k+1)%count;fs.extend([(k,j,j+count,k+count),(k+count,j+count,2*count)])
                    skin.add([xyz(q,z) for q,z in zip(coords,zs)],fs,[uv(q) for q in coords],smooth=True)
                    scale_count+=1
                x+=pitch
            y+=pitch*.64;row+=1
        inradius=min(abs(a.x*b.y-a.y*b.x)/(b-a).length for a,b in zip(local,local[1:]+local[:1]))
        if kind=='d4':
            for index in indices:
                direction=(vertices[index]-center).normalized();r=direction.cross(normal).normalized()
                text_mesh(metal,str(vertex_values[index]),center+(vertices[index]-center)*.57+normal*1.35,r,direction,normal,24,29)
            label={str(i):vertex_values[i] for i in indices}
        else:
            label='00' if kind=='d100' and value==10 else str(value*10) if kind=='d100' else '0' if kind=='d10' and value==10 else str(value)
            size=inradius*1.05
            text_mesh(metal,label,center+normal*1.48,right,up,normal,size,inradius*1.28)
            if label in ('6','9'):
                p=Vector((0,-size*.68));bar=[Vector((-.11*size,-.025*size)),Vector((.11*size,-.025*size)),Vector((.11*size,.025*size)),Vector((-.11*size,.025*size))]
                metal.add([xyz(p+q,1.65) for q in bar],[(0,1,2,3)])
        face_records.append({'indices':indices,'value':value,'label':label,'normal':list(normal),'up':list(up),'right':list(right)})
    root=bpy.data.objects.new('Eda_'+kind,None);bpy.context.collection.objects.link(root)
    root['glow']='EdaScales_'+kind
    root['dieType']=kind
    root['faceValues']=json.dumps(shape['faceValues'])
    a=metal.object('EdaRoseGold_'+kind,gold);a.parent=root
    b=skin.object('EdaScales_'+kind,scales);b.parent=root
    # Resolve pentagonal/ngon faces before tangent generation for portable normals.
    for ob in (a,b):
        bpy.context.view_layer.objects.active=ob
        triangulate=ob.modifiers.new('Portable triangles','TRIANGULATE')
        bpy.ops.object.modifier_apply(modifier=triangulate.name)
    bpy.ops.object.select_all(action='DESELECT')
    for o in (root,a,b):o.select_set(True)
    # No Draco, external buffers, remote textures, or runtime decoder is needed.
    bpy.ops.export_scene.gltf(filepath=str(OUT/(kind+'.glb')),export_format='GLB',use_selection=True,
        export_yup=True,export_apply=True,export_extras=True,export_tangents=True,export_animations=False,export_cameras=False,export_lights=False)
    for mesh in (a.data,b.data):mesh.calc_loop_triangles()
    stats[kind]={'triangles':sum(len(o.data.loop_triangles) for o in (a,b)),
      'scales':scale_count,'meshes':2,'radius':radius,'faces':face_records}
    print(kind,stats[kind]['triangles'],'triangles',scale_count,'scales',flush=True)

if __name__=='__main__':
    for kind in ['d4','d6','d8','d10','d12','d20','d100']:make_die(kind)
    (ROOT/'docs/model-metadata.json').write_text(json.dumps(stats,indent=2))
    print('All seven custom models exported.',flush=True)
