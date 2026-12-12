"""Crafted-dice material and inclusion pass, from immutable v1.3.0 models.
python tools/build_organic.py [--styles midnight,sakura,malachite]
"""
from pathlib import Path
import argparse,copy,hashlib,json,math,random,zipfile
import numpy as np
from PIL import Image
from build_auxiliary import load,values,Writer,SHAPES,unit
from refine_playability import copy_geometry,original_root,add_texture,material,rgb,mesh_geometry
from organic_shapes import Studio,geometry,frame

ROOT=Path(__file__).resolve().parents[1]
TYPES=['d4','d6','d8','d10','d12','d20','d100']
RECIPES={
 'aurora':'foil','midnight':'nebula','midnight-cheeky':'nebula','moon':'lunar','honey':'honey','grove':'woodland','tide':'tide','sakura':'blossom','familiar':'familiar','emberfrost':'ember',
 'opal':'opal','icefoil':'icefoil','twilight':'twilight','cotton':'cloud','astral':'astral','runic':'runic','fracture':'fracture','rosequartz':'quartz','malachite':'malachite','elderwood':'wood','ivory':'ivory','roseglass':'rose','terrarium':'terrarium','stormglass':'storm','velvet':'velvet'}
NATURAL={'opal','runic','fracture','quartz','malachite','wood','ivory','velvet'}
CUSTOM={s['name']:s for s in json.loads((ROOT/'docs/crystal-shapes.json').read_text())}

def colour(hex):return np.array([int(hex[i:i+2],16)/255 for i in [1,3,5]])
def mix(a,b,t):return colour(a)*(1-t[...,None])+colour(b)*t[...,None]
def noise(p):
    x,y,z=np.moveaxis(p,-1,0)
    return np.clip(.5+.19*np.sin(x*4+np.sin(y*3.3)+z*2)*np.cos(z*5.7-y*2)+.12*np.sin(y*10.1+x*7.3-z*6.2)+.07*np.cos(z*19.2+x*13-y*14),0,1)

def field(recipe,p):
    x,y,z=np.moveaxis(p,-1,0);n=noise(p);fine=np.sin(x*211+y*127+z*173)*np.cos(y*179-z*233)
    if recipe=='malachite':
        q=p+.10*np.stack([np.sin(y*5+z*2),np.cos(z*5+x*3),np.sin(x*5+y*2)],-1)
        d=np.sqrt((q[...,0]+.42)**2+((q[...,1]-.18)*.84)**2+(q[...,2]-.10)**2)
        band=(.5+.5*np.sin(d*64+np.sin(d*21)*.9))**.7
        c=mix('#07432d','#7abf75',band);c*=.94+.06*fine[...,None]
        height=.015*band+.003*fine
    elif recipe=='wood':
        r=np.sqrt((x+.12*np.sin(y*3))**2+(z+.09*np.sin(y*2.1))**2)
        grain=.5+.5*np.sin(r*88+np.sin(y*3)*1.2+noise(p*2)*2)
        fibres=.5+.5*np.sin(y*210+np.sin(x*8+z*11))
        c=mix('#412618','#a97343',np.clip(grain*.65+n*.25,0,1));height=grain*.11+fibres*.025
    elif recipe=='ivory':
        c=mix('#cdbb99','#f3e8d0',np.clip(n*.85+.1,0,1));height=.012*fine+.015*n
    elif recipe=='quartz':
        vein=np.abs(np.sin(x*4.8+y*3.7+np.sin(z*4)+n*2))**12
        c=mix('#d99bb7','#f4dbe3',np.clip(n*.55+vein*.35,0,1));height=.012*fine+.01*vein
    elif recipe=='opal':
        hue=x*.28+y*.21-z*.17+n*.10
        c=.76+.24*np.cos(math.tau*(hue[...,None]+np.array([0,1/3,2/3])))
        c=c*.90+colour('#f1eff5')*.10;height=.004*fine
    elif recipe=='runic':
        c=mix('#acd7e6','#eef3ec',np.clip(n*.9+.05,0,1));c=c*.94+mix('#d8c7eb','#efdfa2',noise(p*.8))*.06;height=.006*fine
    elif recipe=='fracture':
        c=mix('#9ba8b8','#dce3eb',np.clip(.4+n*.4,0,1));height=.012*np.sin(y*260+noise(p)*3)
    elif recipe=='velvet':
        c=mix('#2b103d','#542467',np.clip(n*.6+.15,0,1));height=.015*fine+.005*np.sin(x*250-y*170)
    else:
        c=np.ones_like(p)*.96;height=.002*fine
    return np.clip(c,0,1),height

def hull(style,kind):
    base=SHAPES['d10' if kind=='d100' else kind];radius=base['scale']*100
    custom=style['key']=='runic' and kind in ['d4','d6','d8','d10','d100']
    definition=CUSTOM['eda.crystal.'+('d10' if kind=='d100' else kind)] if custom else base
    vertices=np.array(definition['vertices'])*radius if custom else unit(np.array(definition['vertices']))*radius
    return vertices,radius

def make_atlas(writer,style,kind,info,recipe,vertices,radius):
    tile=192;grid=math.ceil(math.sqrt(len(info['faces'])));atlas=np.zeros((grid*tile,grid*tile,3),np.uint8);normals=np.full_like(atlas,128);normals[:,:,2]=255
    frames=[]
    for i,f in enumerate(info['faces']):
        n=np.array(f['normal']);right=np.array(f['right']);up=np.array(f['up']);poly=vertices[f['indices']];centre=poly.mean(0)
        local=np.column_stack([(poly-centre)@right,(poly-centre)@up]);lo=local.min(0);span=local.max(0)-lo
        u,v=np.meshgrid(np.linspace(-.025,1.025,tile),np.linspace(-.025,1.025,tile))
        q=lo+np.stack([u,v],-1)*span;p=(centre+q[...,0,None]*right+q[...,1,None]*up)/radius
        c,height=field(recipe,p);dy,dx=np.gradient(height)
        normal=unit(np.stack([-dx*8,-dy*8,np.ones_like(dx)],-1))
        xx=(i%grid)*tile;yy=(i//grid)*tile
        atlas[yy:yy+tile,xx:xx+tile]=np.uint8(c*255+.5);normals[yy:yy+tile,xx:xx+tile]=np.uint8((normal*.5+.5)*255+.5)
        frames.append((centre,n,right,up,lo,span,xx,yy))
    image=add_texture(writer,Image.fromarray(atlas));normal_image=add_texture(writer,Image.fromarray(normals))
    return image,normal_image,frames,atlas.shape[0],tile

def apply_atlas(attrs,indices,frames,size,tile):
    # Split at face atlas seams while retaining the existing bevel geometry.
    ids=indices.reshape(-1);out={k:a[ids].copy() for k,a in attrs.items() if k not in ['TANGENT','COLOR_0']};tri=out['POSITION'].reshape(-1,3,3)
    ns=np.array([f[1] for f in frames]);dist=np.array([f[0]@f[1] for f in frames]);owners=np.argmax((tri.mean(1)@ns.T)/dist,axis=1)
    uv=np.zeros((len(ids),2))
    for i,f in enumerate(frames):
        select=np.flatnonzero(owners==i)
        if not len(select):continue
        selected=(select[:,None]*3+np.arange(3)).reshape(-1);p=out['POSITION'][selected]-f[0]
        local=np.column_stack([p@f[2],p@f[3]]);normalised=((local-f[4])/f[5]+.025)/1.05
        # glTF texture V starts at the top of an image when loaded without flipY.
        uv[selected]=np.column_stack([(f[6]+normalised[:,0]*(tile-1))/size,(f[7]+normalised[:,1]*(tile-1))/size])
    out['TEXCOORD_0']=uv
    return out,np.arange(len(ids)).reshape(-1,3)

def natural_material(writer,index,style,recipe,atlas,normal):
    old=writer.doc['materials'][index];m=copy.deepcopy(old);p=m.setdefault('pbrMetallicRoughness',{})
    p.update(baseColorFactor=[1,1,1,1],baseColorTexture={'index':atlas},metallicFactor=1 if recipe=='fracture' else 0,
        roughnessFactor={'opal':.055,'runic':.17,'fracture':.23,'quartz':.22,'malachite':.17,'wood':.5,'ivory':.42,'velvet':.91}[recipe])
    p.pop('metallicRoughnessTexture',None);m['normalTexture']={'index':normal,'scale':.55 if recipe=='wood' else .3};m['doubleSided']=False;m['alphaMode']='OPAQUE';m.pop('emissiveFactor',None);m.pop('emissiveTexture',None)
    ext=m.setdefault('extensions',{})
    if recipe in ['opal','runic','quartz']:
        ext.update(KHR_materials_transmission={'transmissionFactor':{'opal':.76,'runic':.66,'quartz':.18}[recipe]},KHR_materials_ior={'ior':1.48},KHR_materials_volume={'thicknessFactor':2,'attenuationDistance':500,'attenuationColor':[1,.98,.99]})
    else:
        for key in ['KHR_materials_transmission','KHR_materials_volume']:ext.pop(key,None)
    if recipe in ['opal','runic','malachite','fracture','quartz']:
        ext['KHR_materials_clearcoat']={'clearcoatFactor':.94 if recipe=='opal' else .55,'clearcoatRoughnessFactor':.045 if recipe=='opal' else .10}
    if recipe=='velvet':ext['KHR_materials_sheen']={'sheenColorFactor':rgb('#673d7e'),'sheenRoughnessFactor':.65};ext.pop('KHR_materials_clearcoat',None)
    writer.doc['materials'][index]=m;writer.doc['extensionsUsed']=sorted(set(writer.doc.get('extensionsUsed',[]))|set(ext))

def clear_material(writer,index,style):
    m=copy.deepcopy(writer.doc['materials'][index]);p=m.setdefault('pbrMetallicRoughness',{});tint=np.array(rgb(style['bodyA']))
    body=.82+.18*tint
    if style['key'] in ['midnight','midnight-cheeky']:body=np.array([.42,.58,.90])
    if style['key']=='sakura':body=np.array([1,.78,.86])
    if style['key']=='honey':body=np.array([1,.63,.16])
    if style['key']=='cotton':body=np.array([.93,.88,.99])
    if style['key']=='twilight':body=np.array([.80,.83,1])
    if style['key']=='emberfrost':body=np.ones(3)
    p.update(baseColorFactor=[*body,1],metallicFactor=0,roughnessFactor=.055)
    for key in ['baseColorTexture','metallicRoughnessTexture']:p.pop(key,None)
    m.pop('normalTexture',None);m.pop('emissiveFactor',None);m.pop('emissiveTexture',None);m['doubleSided']=False;m['alphaMode']='OPAQUE'
    ext=m.setdefault('extensions',{});ext.update(KHR_materials_transmission={'transmissionFactor':.98},KHR_materials_ior={'ior':1.47},KHR_materials_volume={'thicknessFactor':6,'attenuationDistance':450,'attenuationColor':(.87+.13*tint).tolist()},KHR_materials_clearcoat={'clearcoatFactor':.65,'clearcoatRoughnessFactor':.06})
    writer.doc['materials'][index]=m;writer.doc['extensionsUsed']=sorted(set(writer.doc.get('extensionsUsed',[]))|set(ext))

def build(style,kind,baseline,metadata):
    key=style['key'];recipe=RECIPES[key];family_file='collection-models.json' if style['family'] in ['core','foil'] else 'artisan-models.json'
    info=metadata[family_file][key][kind];name=f'models/{key}/{kind}.glb';source=baseline.read(name);doc,binary=load(source);writer=Writer(doc,binary)
    vertices,radius=hull(style,kind);face_normals=np.array([f['normal'] for f in info['faces']]);plane_dist=np.array([vertices[f['indices']].mean(0)@face_normals[i] for i,f in enumerate(info['faces'])]);limit=min(plane_dist)*.91
    studio=Studio(writer,key,limit,key+'-'+kind)
    primary=next((f for f in info['faces'] if f['value']==(1 if kind=='d4' else 20 if kind=='d20' else 6 if kind=='d6' else max(g['value'] for g in info['faces']))),info['faces'][0])
    basis=np.column_stack([primary['right'],primary['up'],primary['normal']])
    atlas=make_atlas(writer,style,kind,info,recipe,vertices,radius) if recipe in NATURAL else None
    remove=['ConceptField_','CloudInterior','Cloud0_','Cloud1_','Cloud2_','Cloud3_','StormField_','FaceLightning_']
    if recipe in ['nebula','lunar','honey','woodland','tide','blossom','familiar','ember']:remove+=['LiquidCore_']
    if recipe in ['foil','icefoil']:remove+=['PrismShard','HolographicFoil_','SuspendedFoil_','PinkFoil_']
    if recipe in ['woodland','blossom','familiar']:remove+=['EmbeddedArtwork_']
    if recipe=='blossom':remove+=['BlossomPetals','BlossomCentres']
    if recipe=='twilight':remove+=['PinkFoil_','SuspendedFoil_']
    if recipe=='terrarium':remove+=['Garden','LivingLeaves_','PetalsOrCaps_','MushroomSpots_','Stems_']
    if recipe=='storm':remove+=['InternalLightning_']
    for node in doc['nodes']:
        if 'mesh' not in node or any(node['name'].startswith(prefix) for prefix in remove):continue
        output=[]
        for primitive in doc['meshes'][node['mesh']]['primitives']:
            attrs,indices=copy_geometry(doc,binary,primitive);mat_index=primitive['material']
            if key in ['emberfrost','cotton','roseglass'] and writer.doc['materials'][mat_index]['name'].split('__')[0] in ['Eda_Ink','Eda_Emblem']:
                writer.doc['materials'][mat_index]=material(writer.doc['materials'][mat_index]['name'],style['ink'],.38,.04)
            if node['name'].startswith(('Surface_','CrystalShell_')):
                if atlas:
                    natural_material(writer,mat_index,style,recipe,atlas[0],atlas[1]);attrs,indices=apply_atlas(attrs,indices,atlas[2],atlas[3],atlas[4])
                else:clear_material(writer,mat_index,style)
                if recipe=='ember':
                    t=np.clip((attrs['POSITION']@basis[:,0])/radius/.5+.5,0,1)
                    colours=np.array(rgb('#62c5eb'))*(1-t[:,None])+np.array(rgb('#f36d42'))*t[:,None]
                    attrs['COLOR_0']=np.column_stack([.55+.45*colours,np.ones(len(t))])
            if recipe=='fracture' and node['name'].startswith('Numerals_'):
                writer.doc['materials'][mat_index]=material(writer.doc['materials'][mat_index]['name'],style['ink'],.38,.04)
            if recipe=='rose' and node['name'].startswith('PetalsOrCaps_'):
                m=writer.doc['materials'][mat_index];m['pbrMetallicRoughness'].update(metallicFactor=0,roughnessFactor=.68);m.setdefault('extensions',{})['KHR_materials_sheen']={'sheenColorFactor':[.12,.04,.08],'sheenRoughnessFactor':.7};writer.doc['extensionsUsed']=sorted(set(writer.doc.get('extensionsUsed',[]))|{'KHR_materials_sheen'})
            if recipe=='rose' and node['name'].startswith(('PetalsOrCaps_','LivingLeaves_','Stems_')):
                attrs['POSITION']=attrs['POSITION']@basis.T;attrs['NORMAL']=attrs['NORMAL']@basis.T
            output.append((attrs,indices,mat_index))
        writer.mesh(node['name'],output,node.get('extras'))
    if recipe=='foil':studio.foil(['#52d0e5','#c56ccf','#ebbf6e','#8e83dd'],110,(.055,.18))
    elif recipe=='icefoil':studio.foil(['#c7f4f4','#edb6d4','#c0bde7','#e7f1f7'],145)
    elif recipe=='nebula':studio.wisps(['#17336f','#593080','#853c87'],3)
    elif recipe=='lunar':studio.wisps(['#bad7ea','#dce7ee','#aca9c7'],3)
    elif recipe=='tide':studio.wisps(['#65bdca','#dcadbb','#c0e6da'],3)
    elif recipe=='ember':
        studio.wisps(['#2075c5','#b6e4f2'],1,offset=(-.25,0,0),scale=.72)
        studio.wisps(['#db451e','#f2a33b'],1,offset=(.25,0,0),scale=.72)
    elif recipe=='honey':studio.honeycomb()
    elif recipe=='woodland':studio.garden(True);studio.wisps(['#6e608f','#b49eca'],1)
    elif recipe=='blossom':studio.flowers()
    elif recipe=='familiar':studio.cat();studio.wisps(['#5c4a85','#8e77b6'],1)
    elif recipe=='cloud':
        studio.wisps(['#ea81b8','#70c7e7','#ad83d4'],3,True)
        mat=studio.mat('CloudPigment','#ffffff',.82,trans=.12,sheen=True)
        for j,c in enumerate(['#eea0cb','#84cfe8','#c0a1df','#edbddc']):
            centre=np.array([studio.rng.uniform(-.3,.3) for _ in range(3)])*limit;studio.sphere('SoftCloudPuffs',centre,limit*np.array([.3,.22,.25]),c,mat,bump=.22)
    elif recipe=='twilight':studio.crystals(['#73bcd9','#9575be','#d7d9ee'],5)
    elif recipe=='opal':studio.foil(['#cde8e7','#eccdde','#e6dcae'],55)
    elif recipe=='astral':studio.planet()
    elif recipe=='terrarium':studio.garden()
    elif recipe=='storm':studio.lightning()
    if recipe in ['nebula','lunar','astral','ember']:studio.sparkles()
    names=studio.finish(basis if recipe in ['woodland','familiar','astral','terrarium','twilight','storm','honey','ember'] else None);root=original_root(doc);root.pop('children',None)
    root['extras']['organicRevision']='1.4.0';root['extras']['sourceSHA256']=hashlib.sha256(source).hexdigest()
    if not any(n.get('name')==root['extras'].get('glow') for n in writer.doc['nodes']):root['extras']['glow']=names[0] if names else writer.doc['nodes'][0]['name']
    writer.finish(ROOT/name,root)
    info.update(triangles=sum(writer.doc['accessors'][p['indices']]['count']//3 for m in writer.doc['meshes'] for p in m['primitives']),meshes=len(writer.doc['meshes']),organicRevision='1.4.0',flatOverlayRemoved=True)
    info['radius']=radius
    print('ORGANIC',key,kind,info['triangles'],flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--styles');args=parser.parse_args();selected=args.styles.split(',') if args.styles else None
    styles=json.loads((ROOT/'tools/styles.json').read_text());metadata={name:json.loads((ROOT/'docs'/name).read_text()) for name in ['collection-models.json','artisan-models.json']}
    with zipfile.ZipFile(ROOT/'tools/baselines/organic-inputs-v1.3.0.zip') as baseline:
        for style in styles:
            if style['key'] not in RECIPES or selected and style['key'] not in selected:continue
            for kind in TYPES:build(style,kind,baseline,metadata)
    for name,data in metadata.items():(ROOT/'docs'/name).write_text(json.dumps(data,indent=2)+'\n')
