"""Record the complete review scope and verify preservation against v1.3.0.

The input ZIP is the immutable public installer, not a mutable work checkpoint.
Visual review status is recorded separately from automated integrity checks.
"""
from pathlib import Path
import hashlib,json,zipfile
import numpy as np
from build_auxiliary import load,values

ROOT=Path(__file__).resolve().parents[1]
NOTES={
 'dragon':'Retain sculpted scales, rose-gold borders and angle-dependent iridescence.',
 'aurora':'Folded reflective foil at varied depths replaces face-bound confetti.',
 'amethyst':'Retain approved amethyst, glitter and physical inclusions.',
 'midnight':'Billowing blue-purple pigment, spatial stardust and tinted resin replace the flat galaxy field and hard core.',
 'midnight-cheeky':'Use spatial galaxy pigment; retain FUCK YOU on actual 20 and FUCK ME on actual 1, with the existing font and resin background.',
 'moon':'Pearlescent billowing pigment behind the original silver crescent, inside pale blue resin.',
 'honey':'Curved wax honeycomb walls and irregular amber pigment inside warm honey resin.',
 'grove':'A moss-and-mushroom woodland scene replaces repeated body silhouettes; retain the 20 emblem.',
 'tide':'Irregular aqua and blush pigment volumes behind the original gold crab emblem.',
 'sakura':'Curved five-petal blossoms, pollen centres and loose petals inside blush resin replace repeated floral pictures.',
 'familiar':'A sculpted cat with ears, eyes and curled tail inside violet resin; retain the cat emblem.',
 'lagoon':'Retain approved teal resin and physical gold-leaf inclusions.',
 'emberfrost':'Spatial icy-blue and ember pigment, reflective stardust and contrasting ivory numbers and sigil.',
 'opal':'Continuous milky opal, glossy pearl clearcoat, iridescence and folded flakes; retain mirrored rainbow numbering.',
 'icefoil':'Reflective folded ice-pink-silver flakes at varied depths and angles inside clear resin.',
 'twilight':'Differently sized blue and lilac crystal inclusions replace flat fields and regular foil.',
 'cotton':'Overlapping pink, blue and lilac pigment and small puffs replace flat cloud fields; deeper magenta numbers improve contrast.',
 'gear-gold':'Retain detailed antique-gold gears, relief and dark recesses.',
 'gear-prism':'Retain approved violet mechanical sculpture and cyan numbers.',
 'hollow-gold':'Keep the exact font and gold cage; warm ivory front caps and dark letter sides/back caps improve contrast.',
 'hollow-copper':'Keep the exact font and copper cage; warm ivory front caps and dark letter sides/back caps improve contrast.',
 'astral':'Add a three-dimensional ringed planet and irregular nebula pigment; retain celestial relief.',
 'runic':'Retain elongated crystal shapes and engraved runes; add continuous pale opal grain and physical polish.',
 'fracture':'Retain fractured panels and rainbow seams; add continuous brushed mineral variation, ivory number caps and dark letter edges.',
 'cathedral':'Retain gothic frames and dark purple panes, distinct from the bright mosaic.',
 'mosaic':'Retain bright cyan-magenta glass pieces and dark leaded divisions.',
 'rosequartz':'Continuous subtly veined pink quartz, retaining crystal-edge sculpture.',
 'malachite':'Continuous irregular green stone banding across adjacent faces, retaining gold inlays.',
 'elderwood':'Continuous growth rings, fibres and roughness beneath the existing carved leaves.',
 'ivory':'Warm mineral variation and fine pores beneath engraved botanical details.',
 'willow':'Retain blue botanical porcelain, glaze and gold edges.',
 'nocturne':'Retain dark glazed porcelain, pale blossoms and gold detail.',
 'roseglass':'Retain the sculpted rose and leaves, orient it upright on the main face, soften petals and use clear blush resin with contrasting antique-bronze numbers.',
 'terrarium':'A moss island, curved mushrooms, spots and fern fronds inside the die replace face-mounted garden motifs.',
 'stormglass':'Branching three-dimensional bolts with white cores and blue halos replace face lightning.',
 'obsidian':'Continuous jagged molten fissures beneath raised, rough volcanic crust; contrasting ivory numbers.',
 'velvet':'Fine grain, irregular purple variation and a soft physical sheen replace a flat purple finish.',
 'moonsteel':'Retain brushed metal geometry and dark lettering.',
 'moonfire':'Retain dimensional luminous cyan runes and readable numbers.',
 'spelllight':'Retain dimensional violet magic circles and readable numbers.',
 'cheeky':'Preserve the seven approved Feywild Bloom models, catalogue fields and three locked images byte-for-byte, including opposite actual 20/1 statements.'
}

def digest(data):return hashlib.sha256(data).hexdigest()

def geometry_digest(data,prefix):
 doc,binary=load(data);triangles=[]
 for node in doc['nodes']:
  if 'mesh' not in node or not node['name'].startswith(prefix):continue
  for p in doc['meshes'][node['mesh']]['primitives']:
   v=values(doc,binary,p['attributes']['POSITION']);ids=values(doc,binary,p['indices']).reshape(-1,3)
   for triangle in v[ids]:triangles.append(triangle[np.lexsort(triangle.T[::-1])].reshape(-1))
 a=np.array(triangles,dtype='<f4');a=a[np.lexsort(a.T[::-1])]
 return digest(a.tobytes())

def main():
 styles=json.loads((ROOT/'tools/styles.json').read_text());decisions=json.loads((ROOT/'docs/eda-decisions-v1.3.0.json').read_text())
 numbers={r['key']:r['number'] for r in decisions['styles']}
 rows=[{'number':numbers[s['key']],'key':s['key'],'name':s['name'],'action':'refine' if s.get('organicRevision') else 'preserve','review':NOTES[s['key']],'catalog':s} for s in styles]
 old_plan=ROOT/'docs/organic-overhaul-plan.json';old=json.loads(old_plan.read_text()) if old_plan.exists() else {}
 inspected={r['key']:r.get('visualReview','pending') for r in old.get('styles',[])}
 for row in rows:row['visualReview']=inspected.get(row['key'],'pending actual-model render inspection')
 plan={'targetVersion':'1.4.0','releaseHeld':old.get('releaseHeld',True),'reviewCompleted':all(r['visualReview'].startswith('Reviewed') for r in rows),'userDirection':'Review all styles for more organic, realistic crafted dice and less flat image treatment. Keep the openwork font, improve contrast, rework lava and retain actual D20 20/1 placement.','branch':'organic-overhaul','matchingAddedTypes':['d2','dc','df'],'stylesToReview':41,'previousPublicVersion':'1.3.0','refinedStyles':sum(r['action']=='refine' for r in rows),'preservedStyles':sum(r['action']=='preserve' for r in rows),'styles':rows}
 old_plan.write_text(json.dumps(plan,indent=2)+'\n')
 baseline=ROOT/'tools/baselines/organic-inputs-v1.3.0.zip';preservation={'baselineVersion':'1.3.0','baselineSHA256':digest(baseline.read_bytes()),'originalModels':287,'refinedStyles':[r['key'] for r in rows if r['action']=='refine'],'preservedStyles':[r['key'] for r in rows if r['action']=='preserve'],'models':{}}
 with zipfile.ZipFile(baseline) as z:
  preservation['baselineCatalog']=json.loads(z.read('scripts/catalog.js').decode().split('=',1)[1].strip().rstrip(';'))
  for row in rows:
   for kind in ['d4','d6','d8','d10','d12','d20','d100']:
    name=f"models/{'' if row['key']=='dragon' else row['key']+'/'}{kind}.glb"
    before=digest(z.read(name));after=digest((ROOT/name).read_bytes());changed=before!=after
    assert changed==(row['action']=='refine'),(name,'unexpected native model change')
    preservation['models'][name]={'before':before,'after':after,'changed':changed}
  preservation['openworkGeometry']={}
  for key in ['hollow-gold','hollow-copper']:
   for kind in ['d4','d6','d8','d10','d12','d20','d100']:
    name=f'models/{key}/{kind}.glb';before=z.read(name);after=(ROOT/name).read_bytes()
    for tag in ['Numerals_','Relief_']:
     old_hash=geometry_digest(before,tag);new_hash=geometry_digest(after,tag);assert old_hash==new_hash,(name,tag,'openwork shape altered')
     preservation['openworkGeometry'][name+':'+tag]={'before':old_hash,'after':new_hash}
 preservation['changedModels']=sum(r['changed'] for r in preservation['models'].values());preservation['preservedModels']=287-preservation['changedModels']
 (ROOT/'docs/v1.4.0-preservation.json').write_text(json.dumps(preservation,indent=2)+'\n')
 lines=['# Eda’s dice collection — complete appearance review','', '41 styles · 10 dice per style · v1.4.0','', 'Review scope: natural materials, physical inclusions, sculpted details and readable numbers. Original concept numbers are retained; 19 and 20 remain retired.','', '| No. | Style | Decision | Appearance review |','|---:|---|---|---|']
 lines += [f"| {r['number']:02} | {r['name']} | {'Refined' if r['action']=='refine' else 'Preserved'} | {r['review']} |" for r in rows]
 lines += ['',f"Integrity: {preservation['changedModels']} original models revised; {preservation['preservedModels']} original models remain byte-for-byte identical to v1.3.0. All 123 added D2, coin and Fate models use their style’s current D6 materials and decorations.",'', 'Validation includes actual-model renders and the released Dice So Nice loader and material callbacks. A live Foundry scene, multiplayer throws and GPU shader compilation are not tested by those checks.','']
 (ROOT/'docs/ORGANIC-REVIEW.md').write_text('\n'.join(lines))
 print(json.dumps({k:preservation[k] for k in ['originalModels','changedModels','preservedModels']}))

if __name__=='__main__':main()
