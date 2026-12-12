"""Add matching D2, coin and Fate models without rewriting the existing dice.

The D6's authored materials, embedded artwork and decorations supply each new
model. Fate retains that hull. Coin artwork is curved from a square panel onto
a round disc, with subdivided edges and inverse-transpose transformed normals.
No material is replaced by a generic gold coin or a fallback Dice So Nice die.

First run make_auxiliary_glyphs.py in Blender, then python tools/build_auxiliary.py.
"""
from pathlib import Path
import argparse,copy,hashlib,json,math,struct
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
DTYPES={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
WIDTH={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
SHAPES=json.loads((ROOT/'tools/alignment.json').read_text())['shapes']
META=[json.loads((ROOT/'docs'/p).read_text()) for p in ['model-metadata.json','collection-models.json','artisan-models.json']]
GLYPHS=None

def load(path):
    raw=path if isinstance(path,bytes) else path.read_bytes();n=struct.unpack_from('<I',raw,12)[0]
    return json.loads(raw[20:20+n]),raw[28+n:]

def values(doc,binary,index):
    a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
    dtype=np.dtype(DTYPES[a['componentType']]);width=WIDTH[a['type']]
    result=np.ndarray((a['count'],width),dtype=dtype,buffer=binary,
        offset=v.get('byteOffset',0)+a.get('byteOffset',0),
        strides=(v.get('byteStride',dtype.itemsize*width),dtype.itemsize)).copy()
    if a.get('normalized'):
        result=np.maximum(-1,result.astype(float)/np.iinfo(dtype).max)
    return result

def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-15)

def tangents(attrs,indices):
    """Author a portable tangent frame for normal-mapped geometry."""
    p=attrs['POSITION'];n=unit(attrs['NORMAL']);uv=attrs['TEXCOORD_0'];tri=np.asarray(indices).reshape(-1,3)
    a=p[tri[:,1]]-p[tri[:,0]];b=p[tri[:,2]]-p[tri[:,0]];u=uv[tri[:,1]]-uv[tri[:,0]];v=uv[tri[:,2]]-uv[tri[:,0]]
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0];valid=np.abs(det)>1e-12;inv=np.divide(1,det,out=np.zeros_like(det),where=valid)
    t=(a*v[:,1,None]-b*u[:,1,None])*inv[:,None];bt=(b*u[:,0,None]-a*v[:,0,None])*inv[:,None]
    total=np.zeros_like(p);bitotal=np.zeros_like(p)
    for j in range(3):np.add.at(total,tri[:,j],t);np.add.at(bitotal,tri[:,j],bt)
    total-=n*np.sum(n*total,axis=1,keepdims=True);bad=np.linalg.norm(total,axis=1)<1e-9
    axis=np.zeros_like(n);axis[:,0]=1;axis[np.abs(n[:,0])>.9]=[0,1,0]
    total[bad]=np.cross(axis[bad],n[bad]);total=unit(total)
    handed=np.where(np.sum(np.cross(n,total)*bitotal,axis=1)<0,-1,1)
    return np.column_stack([total,handed])

def tessellate(attributes,indices,inverse):
    """Subdivide long edges before curving; retain interpolated UV/colour data."""
    keys=list(attributes);widths=[attributes[k].shape[1] for k in keys]
    joined=np.concatenate([attributes[k] for k in keys],axis=1)
    tris=joined[indices.reshape(-1,3)]
    points=attributes['POSITION'][indices.reshape(-1,3)]@inverse.T
    lengths=np.maximum.reduce([np.linalg.norm(points[:,i]-points[:,j],axis=1) for i,j in [(0,1),(1,2),(2,0)]])
    levels=np.clip(np.ceil(lengths/.24).astype(int),1,16)
    parts=[]
    for n in np.unique(levels):
        bary=[]
        for i in range(n):
            for j in range(n-i):
                a=np.array([i,j])/n;b=np.array([i+1,j])/n;c=np.array([i,j+1])/n
                for q in [a,b,c]:bary.append([1-q.sum(),q[0],q[1]])
                if i+j<n-1:
                    d=np.array([i+1,j+1])/n
                    for q in [b,d,c]:bary.append([1-q.sum(),q[0],q[1]])
        parts.append(np.einsum('qi,tij->tqj',np.array(bary),tris[levels==n]).reshape(-1,joined.shape[1]))
    all_vertices=np.concatenate(parts);out={};offset=0
    for key,width in zip(keys,widths):out[key]=all_vertices[:,offset:offset+width];offset+=width
    return out,np.arange(len(all_vertices)).reshape(-1,3)

def disc(attributes,inverse):
    q=attributes['POSITION']@inverse.T;u,v,w=q.T
    ax=np.sqrt(np.maximum(.02,1-v*v/2));ay=np.sqrt(np.maximum(.02,1-u*u/2))
    # Retain sculpted face relief at a readable depth on the thinner coin.
    depth=np.sign(w)*(4.5*np.minimum(np.abs(w),1)+38*np.maximum(np.abs(w)-1,0))
    attributes['POSITION']=np.column_stack([90*u*ax,90*v*ay,depth])
    jac=np.zeros((len(q),3,3));jac[:,0,0]=90*ax;jac[:,0,1]=-45*u*v/ax
    jac[:,1,0]=-45*u*v/ay;jac[:,1,1]=90*ay;jac[:,2,2]=np.where(np.abs(w)>1,38,4.5)
    full=jac@inverse
    if 'NORMAL' in attributes:
        attributes['NORMAL']=unit(np.linalg.solve(np.swapaxes(full,1,2),attributes['NORMAL'][...,None])[...,0])
    if 'TANGENT' in attributes:
        attributes['TANGENT'][:,:3]=unit(np.einsum('nij,nj->ni',full,attributes['TANGENT'][:,:3]))
    return attributes

class Writer:
    def __init__(self,source,binary):
        self.doc={k:copy.deepcopy(source[k]) for k in ['asset','materials','textures','samplers','extensionsUsed','extensionsRequired'] if k in source}
        self.doc.update(buffers=[{'byteLength':0}],bufferViews=[],accessors=[],meshes=[],nodes=[],scenes=[{'nodes':[]}],scene=0)
        self.binary=bytearray()
        self.doc['images']=[]
        for image in source.get('images',[]):
            image=copy.deepcopy(image);view=source['bufferViews'][image['bufferView']]
            image['bufferView']=self.raw(binary[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']])
            self.doc['images'].append(image)
    def raw(self,data,target=None):
        self.binary.extend(b'\0'*(-len(self.binary)%4));offset=len(self.binary);self.binary.extend(data)
        view={'buffer':0,'byteOffset':offset,'byteLength':len(data)}
        if target:view['target']=target
        self.doc['bufferViews'].append(view);return len(self.doc['bufferViews'])-1
    def accessor(self,a,index=False,position=False):
        a=np.asarray(a,dtype='<u4' if index else '<f4');width=1 if a.ndim==1 else a.shape[1]
        acc={'bufferView':self.raw(a.tobytes(),34963 if index else 34962),'componentType':5125 if index else 5126,'count':len(a),'type':'SCALAR' if width==1 else 'VEC'+str(width)}
        if position:acc.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
        self.doc['accessors'].append(acc);return len(self.doc['accessors'])-1
    def mesh(self,name,primitives,extras=None):
        groups={}
        for attrs,indices,material in primitives:
            if not len(indices):continue
            if self.doc['materials'][material].get('normalTexture') and 'TANGENT' not in attrs:
                attrs=dict(attrs);attrs['TANGENT']=tangents(attrs,indices)
            group=groups.setdefault((material,tuple(sorted(attrs))),[])
            group.append((attrs,np.asarray(indices)))
        primitives=[]
        for (material,keys),parts in groups.items():
            merged={k:[] for k in keys};merged_indices=[];offset=0
            for attrs,indices in parts:
                for k in keys:merged[k].append(attrs[k])
                merged_indices.append(indices+offset);offset+=len(attrs['POSITION'])
            primitives.append(({k:np.concatenate(v) for k,v in merged.items()},np.concatenate(merged_indices),material))
        exported=[]
        for attrs,indices,material in primitives:
            if not len(indices):continue
            attrs={k:np.asarray(v,dtype='<f4') for k,v in attrs.items()}
            if 'NORMAL' in attrs:attrs['NORMAL']=unit(attrs['NORMAL'])
            if 'TANGENT' in attrs:attrs['TANGENT'][:,:3]=unit(attrs['TANGENT'][:,:3])
            keys=list(attrs);widths=[attrs[k].shape[1] for k in keys]
            flat=np.concatenate([attrs[k] for k in keys],axis=1)
            unique,remap=np.unique(flat,axis=0,return_inverse=True);offset=0;packed={}
            for key,width in zip(keys,widths):
                packed[key]=self.accessor(unique[:,offset:offset+width],position=key=='POSITION');offset+=width
            exported.append({'attributes':packed,'indices':self.accessor(remap[np.asarray(indices).reshape(-1)].astype('<u4'),index=True),'material':material})
        if not exported:return None
        idx=len(self.doc['meshes']);self.doc['meshes'].append({'name':name,'primitives':exported})
        node={'name':name,'mesh':idx,'extras':extras or {'castShadow':True}}
        self.doc['nodes'].append(node);return len(self.doc['nodes'])-1
    def finish(self,path,root):
        if not self.doc['images']:self.doc.pop('images')
        root['children']=list(range(len(self.doc['nodes'])));idx=len(self.doc['nodes']);self.doc['nodes'].append(root);self.doc['scenes'][0]['nodes']=[idx]
        self.binary.extend(b'\0'*(-len(self.binary)%4));self.doc['buffers'][0]['byteLength']=len(self.binary)
        data=json.dumps(self.doc,separators=(',',':'),allow_nan=False).encode();data+=b' '*(-len(data)%4)
        path.write_bytes(struct.pack('<III',0x46546c67,2,28+len(data)+len(self.binary))+struct.pack('<II',len(data),0x4e4f534a)+data+struct.pack('<II',len(self.binary),0x004e4942)+self.binary)

def lettering(label,origin,right,up,normal,height,width,max_depth=None):
    global GLYPHS
    if GLYPHS is None:GLYPHS=json.loads((ROOT/'build/auxiliary/glyphs.json').read_text())
    glyph=GLYPHS[label];v=np.array(glyph['vertices']);size=np.array(glyph['size']);scale=min(height/size[1],width/size[0])
    zscale=min(scale,max_depth/size[2]) if max_depth else scale
    p=np.array(origin)+scale*(v[:,0,None]*np.array(right)+v[:,1,None]*np.array(up))+zscale*v[:,2,None]*np.array(normal)
    faces=np.array(glyph['triangles']);triangles=p[faces]
    cross=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    valid=np.linalg.norm(cross,axis=1)>1e-9;faces=faces[valid];p=triangles[valid].reshape(-1,3)
    normals=unit(cross[valid])
    normals=np.repeat(normals,3,axis=0)
    uv=np.column_stack([np.clip(v[:,0]*scale/width+.5,0,1),np.clip(v[:,1]*scale/height+.5,0,1)])[faces].reshape(-1,2)
    return {'POSITION':p,'NORMAL':normals,'TEXCOORD_0':uv},np.arange(len(p)).reshape(-1,3)

def build(style,kind):
    folder=ROOT/'models'/('' if style['family']=='dragon' else style['key']);source=folder/'d6.glb';doc,binary=load(source)
    info=META[0]['d6'] if style['family']=='dragon' else META[2][style['key']]['d6'] if style['family']=='artisan' else META[1][style['key']]['d6']
    # Derive hull size from its canonical collider, not decoration metadata.
    # Rose Reliquary's old metadata radius records a flower petal's radius.
    radius=SHAPES['d6']['scale']*100;length=radius/math.sqrt(3)
    stretch=(np.eye(3)*.88+np.ones((3,3))*(1.65-.88)/3) if style['key']=='runic' else np.eye(3)
    inverse=np.linalg.inv(stretch*length)
    writer=Writer(doc,binary);ink=None;body_triangles=0
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        assert not any(k in node for k in ['matrix','rotation','translation','scale'])
        name=node.get('name','Decoration');mesh=doc['meshes'][node['mesh']]
        if name.startswith(('RaisedNumerals_','Numerals_')):
            ink=mesh['primitives'][0]['material'];continue
        output=[]
        for primitive in mesh['primitives']:
            attrs={k:values(doc,binary,a) for k,a in primitive['attributes'].items()}
            indices=values(doc,binary,primitive['indices']).reshape(-1,3)
            if name.startswith('EdaRoseGold_'):
                ink=primitive['material'];centres=attrs['POSITION'][indices].mean(axis=1);a=np.sort(np.abs(centres),axis=1)
                indices=indices[~((a[:,2]>length+1.30)&(a[:,1]<length*.72))]
            if kind!='df':attrs,indices=tessellate(attrs,indices,inverse);attrs=disc(attrs,inverse)
            output.append((attrs,indices,primitive['material']));body_triangles+=len(indices)
        writer.mesh(name.replace('_d6','_'+kind),output,node.get('extras'))
    assert ink is not None
    records=[];letters=[]
    if kind=='df':
        vertices=np.array(SHAPES['d6']['vertices'])@stretch.T*length
        for f in info['faces']:
            result=(f['value']-1)%3-1;label={-1:'−',0:'',1:'+'}[result]
            centre=vertices[f['indices']].mean(axis=0);normal=np.array(f['normal'])
            if label:
                attrs,indices=lettering(label,centre+normal*info.get('numberOffset',.8),f['right'],f['up'],normal,radius*.58,radius*.69)
                letters.append((attrs,indices,ink))
            records.append({'colliderValue':f['value'],'value':result,'label':label,'normal':f['normal'],'up':f['up'],'right':f['right']})
    else:
        # DsN rotates authored Z by +90 degrees around X: +Z is Cannon -Y,
        # cap index 8 (value 2); -Z is cap index 9 (value 1).
        for sign,value,label in [(1,2,'2'),(-1,1,'1')] if kind=='d2' else [(1,1,'HEADS'),(-1,0,'TAILS')]:
            normal=[0,0,sign];right=[sign,0,0];up=[0,1,0]
            attrs,indices=lettering(label,[0,0,sign*6.4],right,up,normal,65 if kind=='d2' else 30,125,max_depth=.7)
            letters.append((attrs,indices,ink));records.append({'colliderValue':2 if sign==1 else 1,'value':value,'label':label,'normal':normal,'up':up,'right':right})
    letter_node=writer.mesh('AuxiliaryLabels_'+style['key']+'_'+kind,letters)
    old=doc['nodes'][doc['scenes'][doc.get('scene',0)]['nodes'][0]]
    root={'name':'Eda_'+style['key']+'_'+kind,'extras':copy.deepcopy(old.get('extras',{}))}
    root['extras'].update(dieType=kind,style=style['key'],faceValues=json.dumps([f['value'] for f in records]),
        physicsShape=('eda.crystal.d6' if style['key']=='runic' else 'd6') if kind=='df' else 'd2',
        glow=writer.doc['nodes'][letter_node]['name'],auxiliaryRevision='1.3.1',sourceD6=hashlib.sha256(source.read_bytes()).hexdigest())
    output=folder/(kind+'.glb');writer.finish(output,root)
    report={'sourceModel':str(source.relative_to(ROOT)),'sourceSHA256':root['extras']['sourceD6'],
        'model':str(output.relative_to(ROOT)),'radius':radius if kind=='df' else 90,
        'physicsShape':root['extras']['physicsShape'],'faces':records,'materialsCopiedExactly':writer.doc['materials']==doc['materials'],
        'bodyTriangles':body_triangles,'triangles':sum(writer.doc['accessors'][p['indices']]['count']//3 for m in writer.doc['meshes'] for p in m['primitives'])}
    print('BUILT',style['key'],kind,report['triangles'],flush=True);return report

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--styles');args=ap.parse_args()
    styles=json.loads((ROOT/'tools/styles.json').read_text());selected=args.styles.split(',') if args.styles else None
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'models').rglob('*.glb') if p.stem not in ['d2','dc','df']}
    target=ROOT/'docs/auxiliary-models.json';report=json.loads(target.read_text()) if target.exists() else {}
    for style in styles:
        if selected and style['key'] not in selected:continue
        report[style['key']]={kind:build(style,kind) for kind in ['d2','dc','df']}
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==sha for p,sha in before.items())
    target.write_text(json.dumps(report,indent=2)+'\n')
    (ROOT/'docs/auxiliary-input-preservation.json').write_text(json.dumps({'preservedInputModels':len(before),'sha256':before},indent=2)+'\n')
    print('All input native models preserved byte for byte.',flush=True)
