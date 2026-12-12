"""Export the collection's existing serif lettering for the added dice types.
blender -b --factory-startup --python tools/make_auxiliary_glyphs.py
"""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from build_models import glyph
out={}
for label in ['1','2','+','−','HEADS','TAILS']:
    vertices,faces,size=glyph(label)
    # Blender conversion can contain ngons; use its tessellator, not a fan.
    import mathutils.geometry
    lookup={tuple(v):i for i,v in enumerate(vertices)}
    triangles=[]
    for face in faces:
        for tri in mathutils.geometry.tessellate_polygon([[vertices[i] for i in face]]):
            triangles.append([face[v] if isinstance(v,int) else lookup[tuple(v)] for v in tri])
    out[label]={'vertices':[list(v) for v in vertices],
                'triangles':triangles,
                'size':list(size)}
p=ROOT/'build/auxiliary/glyphs.json';p.parent.mkdir(parents=True,exist_ok=True)
p.write_text(json.dumps(out,separators=(',',':')))
print('Exported serif glyph geometry.',flush=True)
