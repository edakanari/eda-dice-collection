"""Eda's requested contrasting openwork lettering and sculpted molten lava.
Rebuilds from the bundled immutable v1.3.0 input, retaining collider and labels.
"""
from pathlib import Path
import copy,io,json,math,random,zipfile
import numpy as np
from PIL import Image,ImageFilter
from build_auxiliary import load,values,Writer,unit,SHAPES
ROOT=Path(__file__).resolve().parents[1]
TYPES=['d4','d6','d8','d10','d12','d20','d100']

def rgb(hex):
    c=np.array([int(hex[i:i+2],16)/255 for i in [1,3,5]])
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4).tolist()

def material(name,colour,rough=.4,metal=0,emission=0):
    out={'name':name,'pbrMetallicRoughness':{'baseColorFactor':rgb(colour)+[1],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':False}
    if emission:out['emissiveFactor']=[emission]*3
    return out

def copy_geometry(doc,binary,primitive):
    return {k:values(doc,binary,a) for k,a in primitive['attributes'].items()},values(doc,binary,primitive['indices']).reshape(-1,3)

def original_root(doc):return copy.deepcopy(doc['nodes'][doc['scenes'][doc.get('scene',0)]['nodes'][0]])

def add_texture(writer,image):
    raw=io.BytesIO();image.save(raw,format='PNG');view=writer.raw(raw.getvalue())
    images=writer.doc.setdefault('images',[]);image_index=len(images);images.append({'mimeType':'image/png','bufferView':view})
    samplers=writer.doc.setdefault('samplers',[])
    if not samplers:samplers.append({'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497})
    textures=writer.doc.setdefault('textures',[]);index=len(textures);textures.append({'sampler':0,'source':image_index});return index

def clip(poly,normal,distance):
    result=[];prev=poly[-1];pd=np.dot(prev,normal)-distance
    for point in poly:
        cd=np.dot(point,normal)-distance
        if (pd<=0)!=(cd<=0):result.append(prev+(point-prev)*pd/(pd-cd))
        if cd<=0:result.append(point)
        prev=point;pd=cd
    return result

def mesh_geometry(vertices,polygons,uvs=None):
    vertices=np.asarray(vertices);triangles=[]
    for p in polygons:
        triangles.extend([[p[0],p[i],p[i+1]] for i in range(1,len(p)-1)])
    triangles=np.array(triangles);p=vertices[triangles]
    cross=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);valid=np.linalg.norm(cross,axis=1)>1e-9;p=p[valid];triangles=triangles[valid]
    n=np.repeat(unit(cross[valid]),3,axis=0)
    return {'POSITION':p.reshape(-1,3),'NORMAL':n,'TEXCOORD_0':np.asarray(uvs)[triangles].reshape(-1,2) if uvs is not None else np.zeros((p.size//3,2))},np.arange(p.size//3).reshape(-1,3)

def contrast(doc,binary,info,key):
    writer=Writer(doc,binary);normals=np.array([f['normal'] for f in info['faces']])
    white='#fff6e7';shadow=material('Eda_InkShadow__'+key,'#171c29',.48,.15)
    dark=next((i for i,m in enumerate(writer.doc['materials']) if m['name'].startswith('Eda_InkShadow__')),None)
    if dark is None:dark=len(writer.doc['materials']);writer.doc['materials'].append(shadow)
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        output=[]
        for p in doc['meshes'][node['mesh']]['primitives']:
            attrs,indices=copy_geometry(doc,binary,p);mat=p['material']
            if node['name'].startswith(('Numerals_','AuxiliaryLabels_')) and not doc['materials'][mat]['name'].startswith('Eda_InkShadow__'):
                writer.doc['materials'][mat]=material(doc['materials'][mat]['name'],white,.38,.04,.025)
                points=attrs['POSITION'][indices];centres=points.mean(1);owner=normals[np.argmax(centres@normals.T,axis=1)]
                face_normals=unit(np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0]))
                front=np.sum(face_normals*owner,axis=1)>.82
                output.extend([(attrs,indices[front],mat),(attrs,indices[~front],dark)])
            else:output.append((attrs,indices,mat))
        writer.mesh(node['name'],output,node.get('extras'))
    root=original_root(doc);root.pop('children',None);root['extras']['organicRevision']='1.4.0'
    return writer,root

def molten(doc,binary,info,key,kind):
    writer=Writer(doc,binary);rng=np.random.default_rng(3800+int(''.join(c for c in kind if c.isdigit())))
    heat=np.zeros((512,512),float)
    for size,weight in [(7,.45),(17,.30),(48,.18),(130,.07)]:
        noise=Image.fromarray(np.uint8(rng.random((size,size))*255)).resize((512,512),Image.Resampling.BICUBIC)
        heat+=np.asarray(noise)/255*weight
    heat=np.clip((heat-.25)*1.8,0,1)
    stops=np.array([rgb('#b51c03'),rgb('#ff4b05'),rgb('#ff9d16'),rgb('#ffe39b')])
    # Store colour textures in sRGB, as glTF expects.
    srgb=np.array([[181,28,3],[255,75,5],[255,157,22],[255,227,155]])
    h=heat*3;index=np.minimum(2,h.astype(int));image=np.uint8(srgb[index]*(1-(h-index))[...,None]+srgb[index+1]*(h-index)[...,None])
    texture=add_texture(writer,Image.fromarray(image))
    lava=material('Eda_MoltenLava__obsidian','#ffffff',.28,.05)
    lava['pbrMetallicRoughness']['baseColorTexture']={'index':texture};lava['emissiveTexture']={'index':texture};lava['emissiveFactor']=[1,.55,.002]
    lava['extensions']={'KHR_materials_emissive_strength':{'emissiveStrength':.95},'KHR_materials_clearcoat':{'clearcoatFactor':.28,'clearcoatRoughnessFactor':.12}}
    basalt=material('Eda_Basalt__obsidian','#19181e',.88,.04)
    grain=np.random.default_rng(138).normal(39,10,(512,512)).clip(15,65)
    grain_texture=add_texture(writer,Image.fromarray(np.uint8(np.stack([grain,grain*.96,grain*1.04],axis=-1))))
    basalt['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,1];basalt['pbrMetallicRoughness']['baseColorTexture']={'index':grain_texture}
    pits=np.asarray(Image.fromarray(np.uint8(grain)).filter(ImageFilter.GaussianBlur(.7)))/255
    dy,dx=np.gradient(pits);normal_map=unit(np.stack([-dx*10,-dy*10,np.ones_like(dx)],axis=-1))
    basalt['normalTexture']={'index':add_texture(writer,Image.fromarray(np.uint8((normal_map*.5+.5)*255))),'scale':1.2}
    lava_index=len(writer.doc['materials']);writer.doc['materials'].append(lava)
    basalt_index=len(writer.doc['materials']);writer.doc['materials'].append(basalt)
    writer.doc['extensionsUsed']=sorted(set(writer.doc.get('extensionsUsed',[]))|{'KHR_materials_emissive_strength','KHR_materials_clearcoat'})
    normals=np.array([f['normal'] for f in info['faces']])
    for node in doc['nodes']:
        if 'mesh' not in node or node['name'].startswith('Surface_'):continue
        output=[]
        for p in doc['meshes'][node['mesh']]['primitives']:
            attrs,indices=copy_geometry(doc,binary,p);mat=p['material']
            if node['name'].startswith('Numerals_'):
                positions=attrs['POSITION'];owner=normals[np.argmax(positions@normals.T,axis=1)];attrs['POSITION']=positions+owner*2.5
                writer.doc['materials'][mat]=material(doc['materials'][mat]['name'],'#fff5e1',.38,.02,.02)
            output.append((attrs,indices,mat))
        writer.mesh(node['name'],output,node.get('extras'))
    shape=SHAPES['d10' if kind=='d100' else kind];radius=shape['scale']*100
    vertices=unit(np.array(shape['vertices']))*radius
    lava_primitives=[];crust_primitives=[]
    # Sample one warped 3D fracture field on a finely tessellated hull. Its
    # fissures cross face boundaries continuously, with no per-face outlines.
    field_rng=np.random.default_rng(380)
    seeds=unit(field_rng.normal(size=(58,3)))*field_rng.uniform(.72,1.08,(58,1))
    def noise(p):
        x,y,z=np.moveaxis(p,-1,0)
        return .5+.19*np.sin(x*19+y*7+np.sin(z*11))*np.cos(z*17-y*13)+.12*np.sin(x*43-z*37+y*31)+.07*np.cos(y*91+x*73-z*83)
    def fissure(p):
        q=p+.065*np.sin(p[:,[1,2,0]]*14)+.027*np.cos(p[:,[2,0,1]]*39)
        d=np.sqrt(np.sum((q[:,None,:]-seeds[None,:,:])**2,axis=2))
        nearest=np.partition(d,1,axis=1)[:,:2]
        return nearest[:,1]-nearest[:,0]-(.023+.012*noise(p))
    def dense_triangle(a,b,c,n=22):
        points=[];ids={};tris=[]
        for i in range(n+1):
            for j in range(n+1-i):
                ids[i,j]=len(points);points.append(a+(b-a)*i/n+(c-a)*j/n)
        for i in range(n):
            for j in range(n-i):
                tris.append([ids[i,j],ids[i+1,j],ids[i,j+1]])
                if i+j<n-1:tris.append([ids[i+1,j],ids[i+1,j+1],ids[i,j+1]])
        return np.array(points),np.array(tris)
    for face in info['faces']:
        normal=np.array(face['normal']);poly=vertices[face['indices']]
        attrs,indices=mesh_geometry(poly,[list(range(len(poly)))],[(q[[0,2]]/radius*.5+.5) for q in poly]);lava_primitives.append((attrs,indices,lava_index))
        all_points=[];all_polygons=[]
        for fan in range(1,len(poly)-1):
            samples,triangles=dense_triangle(poly[0],poly[fan],poly[fan+1]);f=fissure(samples/radius)
            for tri in triangles:
                result=[];prev=samples[tri[-1]];pd=f[tri[-1]]
                for vertex in tri:
                    point=samples[vertex];cd=f[vertex]
                    if (pd>=0)!=(cd>=0):result.append(prev+(point-prev)*pd/(pd-cd))
                    if cd>=0:result.append(point)
                    prev=point;pd=cd
                if len(result)<3:continue
                start=len(all_points);all_points.extend(result);all_polygons.append(list(range(start,start+len(result))))
        if not all_points:continue
        raw=np.array(all_points);p=raw/radius;f=np.maximum(0,fissure(p));n=noise(p)
        height=.30+1.05*n+.40*np.clip(f/.04,0,1)
        points=raw+unit(raw)*height[:,None]
        attrs,indices=mesh_geometry(points,all_polygons,[(q[[0,2]]*.5+.5) for q in p])
        shade=.70+.30*noise(attrs['POSITION']/radius)
        attrs['COLOR_0']=np.column_stack([np.repeat(shade[:,None],3,axis=1),np.ones(len(shade))])
        crust_primitives.append((attrs,indices,basalt_index))
    writer.mesh('MoltenChannels_obsidian',lava_primitives)
    writer.mesh('VolcanicCrust_obsidian',crust_primitives)
    root=original_root(doc);root.pop('children',None);root['extras']['organicRevision']='1.4.0';root['extras']['glow']='MoltenChannels_obsidian'
    info['numberOffset']=3.3
    return writer,root

def write(writer,root,info,path):
    writer.finish(path,root)
    info.update(meshes=len(writer.doc['meshes']),triangles=sum(writer.doc['accessors'][p['indices']]['count']//3 for m in writer.doc['meshes'] for p in m['primitives']),organicRevision='1.4.0')

if __name__=='__main__':
    metadata_path=ROOT/'docs/artisan-models.json';metadata=json.loads(metadata_path.read_text())
    with zipfile.ZipFile(ROOT/'tools/baselines/organic-inputs-v1.3.0.zip') as baseline:
        for key in ['hollow-gold','hollow-copper','obsidian']:
            for kind in TYPES:
                name=f'models/{key}/{kind}.glb';doc,binary=load(baseline.read(name));info=metadata[key][kind]
                writer,root=molten(doc,binary,info,key,kind) if key=='obsidian' else contrast(doc,binary,info,key)
                write(writer,root,info,ROOT/name);print('REFINED',key,kind,info['triangles'],flush=True)
    metadata_path.write_text(json.dumps(metadata,indent=2)+'\n')
