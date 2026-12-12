"""Audit the approved revision against the published installer, including every historical hash."""
from pathlib import Path
import hashlib,zipfile,json,struct
root=Path(__file__).resolve().parents[1]
def read(name):return json.loads((root/name).read_text())
def sha(buf):return hashlib.sha256(buf).hexdigest()
before=root/'tools/baselines/appearance-inputs-v1.4.0.zip'
digest=sha(before.read_bytes())
assert digest=='9ca91a053994b0b086208017e8236eeba359524b37f8ccfc4c2e8d30c0525ef2'
old=read('docs/v1.4.0-preservation.json')
choices=read('docs/eda-decisions-v1.3.0.json')['styles']
catalog=read('tools/styles.json')
decisions={s['key']:s for s in choices if s['key'] in {j['key'] for j in catalog}}
revised={2,4,5,6,7,8,9,10,11,13,14,15,16,17,26,27,30,31,32,36,37,38,39}
assert set(d['number'] for d in decisions.values())==set(range(1,44))-{19,20}
assert {s['number'] for s in choices if s['action']=='refine'}==revised
proof={'baseline':'v1.4.0','sha256':digest,'revised':sorted(revised),'unchanged':sorted(set(range(1,44))-revised-{19,20}),'models':{}}
def doc(buf):return json.loads(buf[20:20+struct.unpack('<I',buf[12:16])[0]])
with zipfile.ZipFile(before) as archive:
 names={x for x in archive.namelist() if x.startswith('models/') and x.endswith('.glb')}
 assert len(names)==410
 assert names=={p.relative_to(root).as_posix() for p in (root/'models').rglob('*.glb')}
 for n in sorted(names):
  prev=archive.read(n);new=(root/n).read_bytes();a,b=sha(prev),sha(new)
  if n in old['models']:assert a==old['models'][n]['after'],n
  split=n.split('/');k=split[1] if len(split)>2 else 'dragon';num=decisions[k]['number']
  assert (a!=b)==(num in revised),n
  p=doc(prev);q=doc(new)
  def extra(d):return d['nodes'][d['scenes'][0]['nodes'][0]]['extras']
  for key in ['faceValues','physicsShape','style','dieType']:assert extra(q).get(key)==extra(p).get(key),n
  if num in revised and n.endswith('/d20.glb'):assert extra(q).get('designStudy')=='01'
  if num==13 and n.endswith('/d20.glb'):
   mesh=next(x for x in q['meshes'] if x['name'].startswith('Nat20Emblem_'))
   m=q['materials'][mesh['primitives'][0]['material']]
   tx=q['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']]
   assert m['alphaMode']=='MASK' and q['images'][tx['source']]['name']=='sigil'
  if num in [5,43] and n.endswith('/d20.glb'):
   assert not any(m['name'].startswith('Eda_StatementPanel') for m in q['materials'])
   assert any(x['name'].startswith('BoldStatements_') for x in q['meshes'])
  proof['models'][n]={'number':num,'before':a,'after':b,'changed':a!=b}
 assert len(old['models'])==287 and set(old['models']).issubset(names)
 proof['modified']=sum(s['changed'] for s in proof['models'].values())
 proof['identical']=len(names)-proof['modified']
 assert (proof['modified'],proof['identical'])==(230,180)
(root/'docs/appearance-review.json').write_text(json.dumps(proof,indent=2)+'\n')
print(proof['modified'],'revised and',proof['identical'],'byte-identical.')
