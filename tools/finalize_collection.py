"""Finalize self-contained glTF physical materials after Blender export."""
from pathlib import Path
import json,struct,sys
ROOT=Path(__file__).resolve().parents[1]
styles=sys.argv[sys.argv.index('--styles')+1].split(',') if '--styles' in sys.argv else None
types=sys.argv[sys.argv.index('--types')+1].split(',') if '--types' in sys.argv else None
count=0
for p in (ROOT/'models').glob('*/*.glb'):
    if styles and p.parent.name not in styles:continue
    if types and p.stem not in types:continue
    data=p.read_bytes();length=struct.unpack_from('<I',data,12)[0]
    doc=json.loads(data[20:20+length]);binary=data[20+length:]
    used=set(doc.get('extensionsUsed',[]))
    for m in doc['materials']:
        tag=m['name'].split('__')[0];m['doubleSided']=tag in ['Eda_CoreGlitter','Eda_HoloFoil']
        ext=m.setdefault('extensions',{})
        if tag=='Eda_ResinShell':
            ext['KHR_materials_transmission']={'transmissionFactor':1}
            ext['KHR_materials_volume']={'thicknessFactor':12,'attenuationDistance':350,'attenuationColor':[.96,.98,1]}
            ext['KHR_materials_ior']={'ior':1.48}
            ext['KHR_materials_clearcoat']={'clearcoatFactor':.08,'clearcoatRoughnessFactor':.08}
            ext['KHR_materials_specular']={'specularFactor':.25}
        if tag=='Eda_HoloFoil':ext['KHR_materials_iridescence']={'iridescenceFactor':1,'iridescenceIor':1.3,'iridescenceThicknessMaximum':390}
        if tag in ['Eda_Decoration','Eda_Emblem']:m['alphaMode']='MASK';m['alphaCutoff']=.35
        used.update(ext)
    doc['extensionsUsed']=sorted(used)
    blob=json.dumps(doc,separators=(',',':')).encode();blob+=b' '*((-len(blob))%4)
    p.write_bytes(struct.pack('<III',0x46546C67,2,20+len(blob)+len(binary))+struct.pack('<II',len(blob),0x4E4F534A)+blob+binary);count+=1
print(count,'resin models finalized.')
