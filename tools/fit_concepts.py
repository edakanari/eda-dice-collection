"""Build selected revisions from the unmodified v1.4.0 release. No publication actions."""
import sys,math,json,zipfile,hashlib,os,copy,argparse
from pathlib import Path
import numpy as np
from PIL import Image
from build_auxiliary import Writer,load,unit,build as auxiliary
from build_organic import hull,apply_atlas,TYPES
from refine_playability import original_root,material,rgb,add_texture,copy_geometry
from organic_shapes import Studio,geometry
from concept_fields import atlas,heat,sat,soft
root=Path(__file__).resolve().parents[1]
jobs=[i for i in json.loads((root/'docs/eda-decisions-v1.3.0.json').read_text())['styles'] if i['action']=='refine']
keys=[i['key'] for i in jobs]
assert len(keys)==23 and 'cathedral' in keys
styles={s['key']:s for s in json.loads((root/'tools/styles.json').read_text())}
reports={n:json.loads((root/'docs'/f'{n}-models.json').read_text()) for n in ['artisan','collection','auxiliary']}
cache=Path(os.environ['DICE_CACHE']) if 'DICE_CACHE' in os.environ else None
def inputs(k,kind):
 style=styles[k];info=reports['artisan' if style['family']=='artisan' else 'collection'][k][kind]
 vv,r=hull(style,kind)
 f0=next(f for f in info['faces'] if f['value']=={'d4':1,'d6':6,'d8':8,'d10':10,'d12':12,'d20':20,'d100':10}[kind])
 bas=np.array([f0['right'],f0['up'],f0['normal']]).T
 return info,vv,r,bas
def bake(pair):
 k,kind=pair
 data=atlas(k,kind,*inputs(k,kind),cache)
 return k,kind

# Pairs of face paint and a hairline undercut. Shapes and typefaces never change.
paints={'emberfrost':'#130d26','honey':'#170a02','tide':'#ffca55','sakura':'#850031','cotton':'#9a0648','elderwood':'#ffe0b1','malachite':'#ffd978','ivory':'#401709','obsidian':'#ffd279','velvet':'#ffda85','terrarium':'#fff2cf','cathedral':'#ffe5ff'}
def extra(w,mat):
 w.doc['materials'].append(mat);return len(w.doc['materials'])-1
def edge_index(w,key):
 name='Eda_EnamelLip__'+key
 for i,m in enumerate(w.doc['materials']):
  if m['name']==name:return i
 col='#ffefdb' if key=='emberfrost' else '#ffe5ef' if key=='sakura' else '#211331' if key=='opal' else '#14091b' if key!='ivory' else '#5d2f12'
 return extra(w,material(name,col,.58,.04))
def lip(attrs,idx,faces,wid):
 # Extract the actual glyph outlines from front-facing triangle boundaries and
 # lay a narrow strip just behind each cap. No plaques or panels are added.
 vs=attrs['POSITION'].astype(float)
 tri=vs[idx];normal=unit(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
 fn=np.array([f['normal'] for f in faces]);owner=fn[np.argmax(tri.mean(1)@fn.T,axis=1)]
 front=np.sum(normal*owner,axis=1)>.991
 if not front.any():return None
 tri=tri[front];ns=owner[front]
 pts,ix=np.unique(np.round(tri.reshape(-1,3),4),axis=0,return_inverse=True)
 ix=ix.reshape(-1,3)
 e=np.vstack([ix[:,[0,1]],ix[:,[1,2]],ix[:,[2,0]]]);ns=np.tile(ns,(3,1))
 _,first,count=np.unique(np.sort(e,axis=1),axis=0,return_index=True,return_counts=True)
 sel=first[count==1];e=e[sel];ns=ns[sel]
 k=np.linalg.norm(pts[e[:,1]]-pts[e[:,0]],axis=1)>1e-4;e=e[k];ns=ns[k]
 if not len(e):return None
 perp=unit(np.cross(pts[e[:,1]]-pts[e[:,0]],ns))
 miter=np.zeros_like(pts)
 for j in range(2):np.add.at(miter,e[:,j],perp)
 miter=unit(miter)
 def end(i):
  p=pts[e[:,i]]-ns*.44
  a=miter[e[:,i]]/np.maximum(.62,np.sum(miter[e[:,i]]*perp,axis=1))[:,None]
  return p-.09*a,p+wid*a
 a,b=end(0);c,d=end(1)
 points=np.stack([a,b,d,c],1)
 tr=points[:,[[0,1,2],[0,2,3]]].reshape(-1,3,3);nr=np.repeat(ns,2,axis=0)
 area=np.sum(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])*nr,axis=1);valid=area>1e-7
 tr=tr[valid];nr=nr[valid];ps=tr.reshape(-1,3)
 return {'POSITION':ps,'NORMAL':np.repeat(nr,3,axis=0)},np.arange(len(ps)).reshape(-1,3)
def edge_parts(w,key,kind,faces,attrs,idx):
 high=key in ['grove','familiar','emberfrost','tide','icefoil','twilight','terrarium','fracture','opal']
 if key in ['honey','ivory','cotton'] or (kind=='d4' and not high):return []
 width=(1.06 if key=='sakura' else 1.43 if key in ['opal','fracture','icefoil','aurora','cathedral','stormglass','obsidian'] else 1.12)
 if high:
  width=(1.25 if kind=='d4' else 1.46 if key=='opal' else 1.38 if key=='emberfrost' else 1.94 if kind=='d20' else 2.16)
 data=lip(attrs,idx,faces,width*(.8 if kind=='dc' else 1))
 return [(*data,edge_index(w,key))] if data else []
def seat_cube(a,key,kind):
 # Sink the foot of each raised letter into the die. Preserve the whole outline,
 # and keep a shallow crown above the tallest point of the surrounding finish.
 if kind not in ('d6','df'):return
 pos=a['POSITION'].astype(float);norm=np.eye(3)[np.argmax(abs(pos),axis=1)]*np.sign(pos)
 level=np.sum(pos*norm,axis=1);surface=90/math.sqrt(3)
 volume=key=='obsidian'
 target=3.74 if volume else 3.15 if key in ['cathedral','elderwood','malachite','ivory','fracture'] else 2.04
 height=(level-surface-(2.5 if volume else 0)-.6)/(7.6 if kind=='df' else 5.64)
 scale=(target+.15)/(7.6 if kind=='df' else 5.64)
 a['POSITION']=pos+norm*(surface-.15+height*(target+.15)-level)[:,None]
 n=a['NORMAL']
 a['NORMAL']=unit(n+(1/scale-1)*np.sum(n*norm,axis=1)[:,None]*norm)
def paint(w,i,key):
 m=w.doc['materials'][i]
 if key=='opal':
  p=m['pbrMetallicRoughness'];p['metallicFactor']=1.;p['roughnessFactor']=.101
  phase=np.linspace(-23,23,768)[None,:,None]
  bands=.008+.989*(.5+.5*np.cos(phase+[.14,2.24,4.33]))**1.5
  film=add_texture(w,Image.fromarray(np.uint8(np.tile(bands**(1/2.2),(12,1,1))*255+.5)))
  p['baseColorTexture']={'index':film};p['baseColorFactor']=[1,1,1,1]
  m.update(emissiveTexture={'index':film},emissiveFactor=[.115,.115,.115])
  return
 if key=='fracture':return
 ink=paints.get(key,'#fffafd')
 updated=material(m['name'],ink,.27,.24)
 if key not in ['sakura','cotton','ivory','honey']:updated['emissiveFactor']=(np.array(rgb(ink))*.10).tolist()
 w.doc['materials'][i]=updated
def rainbow(a,faces):
 v=a['POSITION'];fn=np.array([f['normal'] for f in faces]);sel=np.argmax(v@fn.T,axis=1)
 u=np.array([f['right'] for f in faces])[sel];up=np.array([f['up'] for f in faces])[sel]
 t=(np.sum(v*u,1)*.145+np.sum(v*up,1)*.218)[:,None]
 a['TEXCOORD_0']=np.column_stack([t[:,0]/46+.5,np.full(len(v),.5)])
 a.pop('COLOR_0',None)
def prepare(w,k,kind,info,vv,r,bas):
 arr,bump,frames,total,tile=atlas(k,kind,info,vv,r,bas,cache)
 tex=add_texture(w,Image.fromarray(arr))
 normal=add_texture(w,Image.fromarray(bump)) if k in ('opal','velvet','malachite','elderwood','ivory','fracture','obsidian') else None
 return tex,normal,(frames,total,tile)
def body(w,k,i,tex,normal,tag):
 m=w.doc['materials'][i];p=m.setdefault('pbrMetallicRoughness',{});ext=m.setdefault('extensions',{})
 p.update(baseColorTexture={'index':tex},baseColorFactor=[1,1,1,1])
 if normal is not None:m['normalTexture']={'index':normal,'scale':{'elderwood':.57,'obsidian':.93,'velvet':.34}.get(k,.5)}
 # Surface transmission stays separate from tinted particles and luminous minerals.
 strength={'aurora':.48,'midnight':.55,'midnight-cheeky':.54,'moon':.49,'honey':.45,'grove':.54,'familiar':.52,'tide':.48,'sakura':.11,'emberfrost':.50,'opal':.085,'icefoil':.42,'twilight':.55,'cotton':.178,'terrarium':.118,'stormglass':.86,'cathedral':.38,'obsidian':.82,'fracture':.025,'velvet':.025,'malachite':.04}.get(k,0)
 if strength:
  m['emissiveTexture']={'index':tex};m['emissiveFactor']=[strength]*3
 if k in ['aurora','midnight','midnight-cheeky','moon','grove','familiar','tide','sakura','honey','emberfrost','icefoil','twilight','cotton','terrarium','stormglass']:
  val={'cotton':.72,'sakura':.69,'honey':.71,'grove':.69,'familiar':.65,'stormglass':.55,'terrarium':.82,'twilight':.77,'moon':.48,'emberfrost':.70,'icefoil':.73,'aurora':.73}.get(k,.44)
  p['baseColorFactor']=[val,val,val,1]
  if k in ('sakura','terrarium','cotton'):p.pop('baseColorTexture')
  ext['KHR_materials_clearcoat']={'clearcoatFactor':.79,'clearcoatRoughnessFactor':.046}
  ext['KHR_materials_ior']={'ior':1.36}
  if k=='cotton':ext['KHR_materials_transmission']['transmissionFactor']=.94
  if k=='icefoil':ext['KHR_materials_transmission']['transmissionFactor']=.86
  if k=='stormglass':ext['KHR_materials_transmission']['transmissionFactor']=.83
 if k=='cathedral':
  p.update(roughnessFactor=.11,metallicFactor=.12,baseColorFactor=[[.40,.65,1,1],[1,.62,.91,1],[.63,.33,.78,1]][int(tag[4])])
  ext['KHR_materials_transmission']={'transmissionFactor':.35};ext['KHR_materials_ior']={'ior':1.48}
  m['emissiveFactor']=[[.14,.51,.54],[.48,.16,.43],[.18,.28,.38]][int(tag[4])]
 if k=='fracture':p.update(metallicFactor=.76,roughnessFactor=.3)
 if k=='opal':ext['KHR_materials_transmission']['transmissionFactor']=.65;p['roughnessFactor']=.039
 if k=='velvet':ext['KHR_materials_sheen']={'sheenColorFactor':[.36,.096,.42],'sheenRoughnessFactor':.47}
 if k=='obsidian':m['emissiveFactor']=[.88,.22,.05];p.update(roughnessFactor=.9,metallicFactor=.045)
 if not ext:m.pop('extensions',None)
 w.doc['extensionsUsed']=sorted(set(w.doc.get('extensionsUsed',[]))|set(ext))
def native(k,kind,baseline):
 info,vv,r,bas=inputs(k,kind)
 path=f'models/{k}/{kind}.glb';d,bin=load(baseline.read(path))
 if k=='obsidian':
  from volcanic import sculpt
  d,bin=sculpt(d,bin,info,kind)
 w=Writer(d,bin);tex,nm,layout=prepare(w,k,kind,info,vv,r,bas)
 norms=np.array([f['normal'] for f in info['faces']]);limit=min(vv[f['indices']].mean(0)@norms[j] for j,f in enumerate(info['faces']))*.926
 s=Studio(w,k,limit,'concept-'+k+'-'+kind);rims=[]
 for n in d['nodes']:
  if 'mesh' not in n:continue
  node=n['name'];parts=[];tag=node.split('_')[0]
  if k=='sakura' and tag in ['DriedBlossoms','PollenCentres','LoosePetals']:continue
  if k in ['honey','familiar','grove'] and tag=='Emblem':continue
  if k in ['malachite','elderwood','ivory'] and tag=='BotanicalCarving':continue
  if k=='malachite' and tag=='Relief':continue
  if k=='terrarium' and tag in ['MushroomCanopies','MushroomSpots','CurvedMushroomStems','FernFronds','MossIsland']:continue
  if k in ['familiar','grove'] and tag=='WoodlandBorder':continue
  for prim in d['meshes'][n['mesh']]['primitives']:
   a,idx=copy_geometry(d,bin,prim);i=prim['material'];m=w.doc['materials'][i];p=m['pbrMetallicRoughness']
   if tag in ['Surface','CrystalShell','VolcanicCrust'] or tag.startswith('Pane'):
    body(w,k,i,tex,nm,tag)
    a,idx=apply_atlas(a,idx,*layout)
   if tag=='MoltenChannels':
    a,idx=apply_atlas(a,idx,*layout)
    p.update(baseColorTexture={'index':tex},baseColorFactor=[1,.47,.05,1])
    m.update(emissiveTexture={'index':tex},emissiveFactor=[1,.52,.002])
    m['extensions']['KHR_materials_emissive_strength']={'emissiveStrength':2.25}
   if tag in ['Numerals','RaisedNumerals']:seat_cube(a,k,kind)
   if tag in ['Numerals','RaisedNumerals','BoldStatements'] and 'InkShadow' not in m['name']:
    paint(w,i,k)
    if k=='opal':rainbow(a,info['faces'])
    if tag!='BoldStatements':rims+=edge_parts(w,k,kind,info['faces'],a,idx)
   if tag=='Nat20Emblem' and k=='emberfrost':
    old=next(j for j,t in enumerate(w.doc['textures']) if w.doc['images'][t['source']].get('name')=='sigil')
    m.update(alphaMode='MASK',alphaCutoff=.25,doubleSided=True)
    p.update(baseColorTexture={'index':old},baseColorFactor=[.009,.003,.021,1],roughnessFactor=.49)
    local=a['POSITION']@bas;local[:,:2]*=1.19;a['POSITION']=local@bas.T
   if tag=='LunarCrescent':w.doc['materials'][i]=material(m['name'],'#fffafd',.21,.23,.26)
   if tag=='SculptedCrab':
    pos=a['POSITION']@bas;pos[:,:2]*=1.195;a['POSITION']=pos@bas.T
    w.doc['materials'][i]=material(m['name'],'#ffbf37',.29,.31)
    m=w.doc['materials'][i];m['emissiveFactor']=[.18,.056,.005]
   if tag=='OrganicClouds' and k in ['grove','familiar','honey']:
    local=a['POSITION']@bas;local[:,2]=local[:,2]*.33-limit*.44;a['POSITION']=local@bas.T
   if tag in ('OrganicClouds','SoftCloudPuffs') and k=='cotton':
    local=(a['POSITION']@bas)/limit
    t=.5+.5*np.sin(5*local[:,0]-7*local[:,1]+4*local[:,2]);a['COLOR_0'][:,:3]=np.array(rgb('#ff76b5'))+t[:,None]*(np.array(rgb('#52ceff'))-np.array(rgb('#ff76b5')))
   if tag=='FoldedFoil' and k in ['icefoil','aurora']:
    nfoil=list(d['meshes'][n['mesh']]['primitives']).index(prim)
    colour=(['#1ae7fb','#ff16ab','#ffc945','#a03bff'] if k=='aurora' else ['#baffff','#ff1b69','#08badb','#faffff'])[nfoil]
    p['baseColorFactor']=[*rgb(colour),1];m['emissiveFactor']=(np.array(rgb(colour))*.25).tolist()
   if tag=='SpatialLightning' or tag=='SpatialLightningGlow':
    t=a['POSITION']@bas;t[:,0]=t[:,0]*.66-.36*limit;t[:,1]*=1.16;a['POSITION']=t@bas.T
    m.get('extensions',{}).get('KHR_materials_emissive_strength',{})['emissiveStrength']=2.8 if tag=='SpatialLightning' else .8
   if tag=='RainbowSeams':
    loc=(a['POSITION']@bas)/r
    c=.08+.9*(.5+.5*np.cos((loc[:,0]*9+loc[:,1]*6+loc[:,2]*4)[:,None]+[0,2.1,4.19]))**2
    a['COLOR_0']=np.column_stack([c,np.ones(len(c))]);p.update(baseColorFactor=[1,1,1,1],roughnessFactor=.12,metallicFactor=.58)
   parts.append((a,idx,i))
  w.mesh(node,parts,n.get('extras'))
 if rims:w.mesh('NumeralRim_'+k,rims)
 from relief_work import decorate
 decorate(s,k,kind,info,vv,bas,r)
 s.finish(bas)
 rt=original_root(d);rt.pop('children',None)
 if not any(x['name']==rt['extras'].get('glow') for x in w.doc['nodes']):rt['extras']['glow']=w.doc['nodes'][0]['name']
 rt['extras']['designStudy']='01'
 writefile(w,rt,info,root/path)
 return info
def writefile(w,rt,info,path):
 w.finish(path,rt)
 info.update(triangles=sum(w.doc['accessors'][p['indices']]['count']//3 for m in w.doc['meshes'] for p in m['primitives']),meshes=len(w.doc['meshes']))
 print(path.parent.name,path.stem,info['triangles'],sum(len(m['primitives']) for m in w.doc['meshes']),flush=True)
def aux(k,kind):
 info=auxiliary(styles[k],kind)
 path=root/info['model'];d,bin=load(path);w=Writer(d,bin);rims=[]
 for n in d['nodes']:
  if 'mesh' not in n or n['name'].startswith('NumeralRim_'):continue
  parts=[]
  for prim in d['meshes'][n['mesh']]['primitives']:
   a,idx=copy_geometry(d,bin,prim);i=prim['material']
   if n['name'].startswith('AuxiliaryLabels_'):
    seat_cube(a,k,kind)
    rims+=edge_parts(w,k,kind,info['faces'],a,idx)
    if k=='opal':rainbow(a,info['faces'])
    if k=='fracture':
     dark=next(j for j,m in enumerate(w.doc['materials']) if 'InkShadow' in m['name'])
     fn=np.array([f['normal'] for f in info['faces']]);tri=a['POSITION'][idx];owner=fn[np.argmax(tri.mean(1)@fn.T,axis=1)]
     front=np.sum(unit(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))*owner,1)>.82
     parts.extend([(a,idx[front],i),(a,idx[~front],dark)]);continue
   parts.append((a,idx,i))
  w.mesh(n['name'],parts,n.get('extras'))
 if rims:w.mesh('NumeralRim_'+k,rims)
 rt=original_root(d);rt.pop('children',None);writefile(w,rt,info,path)
 return info
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--styles',default=','.join(keys));ap.add_argument('--d20-only',action='store_true');ap.add_argument('--others',action='store_true');ap.add_argument('--parallel',type=int,default=4);opt=ap.parse_args()
 sel=opt.styles.split(',');assert set(sel)<=set(keys)
 import multiprocessing as mp
 with mp.Pool(opt.parallel) as pool:
  for k,items in pool.imap_unordered(build_group,[(k,opt.d20_only,opt.others) for k in sel]):
   reports['artisan' if styles[k]['family']=='artisan' else 'collection'][k].update(items[0])
   reports['auxiliary'][k].update(items[1])
 for n,d in reports.items():(root/'docs'/f'{n}-models.json').write_text(json.dumps(d,separators=(',',':'))+'\n')
def build_group(t):
 k,d20_only,others=t;nat={};additional={}
 with zipfile.ZipFile(root/'tools/baselines/appearance-inputs-v1.4.0.zip') as z:
  for kind in (['d20'] if d20_only else [t for t in TYPES if t!='d20'] if others else TYPES):nat[kind]=native(k,kind,z)
 if not d20_only:
  import build_auxiliary as mod
  mod.META[2 if styles[k]['family']=='artisan' else 1][k]['d6']=nat['d6']
  for kind in ['d2','dc','df']:additional[kind]=aux(k,kind)
 return k,(nat,additional)
if __name__=='__main__':main()
