"""Finish portable tangent data, then refresh matching D2/Coin/Fate models."""
import argparse,json,subprocess,sys
from pathlib import Path
from build_auxiliary import Writer,load
from refine_playability import copy_geometry,original_root,contrast,write
ROOT=Path(__file__).resolve().parents[1]

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--styles');args=parser.parse_args();selected=set(args.styles.split(',')) if args.styles else None
 styles=json.loads((ROOT/'tools/styles.json').read_text())
 for style in styles:
  if not style.get('organicRevision') or selected and style['key'] not in selected:continue
  for kind in ['d4','d6','d8','d10','d12','d20','d100']:
   path=ROOT/'models'/style['key']/(kind+'.glb');doc,binary=load(path);writer=Writer(doc,binary)
   for m in writer.doc['materials']:
    if m.get('doubleSided'):m.get('extensions',{}).pop('KHR_materials_volume',None)
   for node in doc['nodes']:
    if 'mesh' not in node:continue
    parts=[]
    for p in doc['meshes'][node['mesh']]['primitives']:
     attrs,indices=copy_geometry(doc,binary,p);parts.append((attrs,indices,p['material']))
    writer.mesh(node['name'],parts,node.get('extras'))
   root=original_root(doc);root.pop('children',None);writer.finish(path,root)
   if style['key']=='fracture':
    doc,binary=load(path);info=json.loads((ROOT/'docs/artisan-models.json').read_text())['fracture'][kind]
    writer,root=contrast(doc,binary,info,'fracture');writer.finish(path,root)
 subprocess.run([sys.executable,str(ROOT/'tools/build_auxiliary.py')]+(['--styles',args.styles] if selected else []),check=True,cwd=ROOT)
 p=ROOT/'docs/auxiliary-models.json';meta=json.loads(p.read_text())
 for key in ['hollow-gold','hollow-copper','fracture']:
  if selected and key not in selected:continue
  for kind in ['d2','dc','df']:
   path=ROOT/'models'/key/(kind+'.glb');doc,binary=load(path);info=meta[key][kind]
   writer,root=contrast(doc,binary,info,key);write(writer,root,info,path)
 p.write_text(json.dumps(meta,indent=2)+'\n')
 subprocess.run([sys.executable,str(ROOT/'tools/review_organic.py')],check=True,cwd=ROOT)

if __name__=='__main__':main()
