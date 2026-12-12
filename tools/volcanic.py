from refine_playability import *
from concept_fields import heat as fracture_field
import tempfile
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
    def noise(p):
        x,y,z=np.moveaxis(p,-1,0)
        return .47+.22*np.sin(x*18+y*9+np.sin(z*11))*np.cos(z*15-y*9)+.12*np.sin(x*43-z*37+y*31)+.12*np.cos(y*91+x*73-z*83)
    def fissure(p):
        return fracture_field(p)-(.008+.012*noise(p))
    def dense_triangle(a,b,c,n=30):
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
        height=.14+1.55*n+.75*np.clip(f/.05,0,1)
        points=raw+unit(raw)*height[:,None]
        attrs,indices=mesh_geometry(points,all_polygons,[(q[[0,2]]*.5+.5) for q in p])
        shade=.56+.38*noise(attrs['POSITION']/radius)
        attrs['COLOR_0']=np.column_stack([np.repeat(shade[:,None],3,axis=1),np.ones(len(shade))])
        crust_primitives.append((attrs,indices,basalt_index))
    writer.mesh('MoltenChannels_obsidian',lava_primitives)
    writer.mesh('VolcanicCrust_obsidian',crust_primitives)
    root=original_root(doc);root.pop('children',None);root['extras']['organicRevision']='1.4.0';root['extras']['glow']='MoltenChannels_obsidian'
    info['numberOffset']=3.3
    return writer,root


def sculpt(d,bin,info,kind):
    with zipfile.ZipFile(ROOT/'tools/baselines/organic-inputs-v1.3.0.zip') as base:
        doc,b=load(base.read('models/obsidian/'+kind+'.glb'))
    w,rt=molten(doc,b,info,'obsidian',kind)
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)/'work.glb';w.finish(out,rt);return load(out)
