"""Add portable physical thin-film data and one-sided rendering to Blender GLBs."""
from pathlib import Path
import struct,json
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT/'models').glob('*.glb'):
    data=p.read_bytes();length=struct.unpack_from('<I',data,12)[0]
    doc=json.loads(data[20:20+length]);binary=data[20+length:]
    for mat in doc['materials']:
        mat['doubleSided']=False
        if mat['name']=='Eda_RoseGold':
            mat.pop('normalTexture',None)
        if mat['name']=='Eda_DragonScales':
            mat.setdefault('extensions',{})['KHR_materials_iridescence']={
              'iridescenceFactor':.12,'iridescenceIor':1.3,
              'iridescenceThicknessMinimum':310,'iridescenceThicknessMaximum':470,
              'iridescenceThicknessTexture':{'index':mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']}}
    doc.setdefault('extensionsUsed',[])
    if 'KHR_materials_iridescence' not in doc['extensionsUsed']:doc['extensionsUsed'].append('KHR_materials_iridescence')
    blob=json.dumps(doc,separators=(',',':')).encode();blob+=b' '*((-len(blob))%4)
    result=struct.pack('<III',0x46546C67,2,12+8+len(blob)+len(binary))+struct.pack('<II',len(blob),0x4E4F534A)+blob+binary
    p.write_bytes(result)
print('Seven self-contained GLBs finalized.')
