import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import * as T from '../tools/vendor/three/build/three.module.js';
import {COLLECTION} from '../scripts/catalog.js';
import {processArtisanMaterial} from '../scripts/artisan-materials.js';
import {compileCrystalMaterial} from '../scripts/collection-materials.js';
const root=new URL('../',import.meta.url);
function json(path){return JSON.parse(fs.readFileSync(new URL(path,root)));}
function model(path){const b=fs.readFileSync(new URL(path,root));return JSON.parse(b.subarray(20,20+b.readUInt32LE(12)));}
test('the v1.3.0 revision history and retired-model archive remain intact',()=>{
 const d=json('docs/eda-decisions-v1.3.0.json'),hashes=json('docs/v1.2.4-model-hashes.json');assert.equal(Object.keys(hashes).length,301);const allowed=new Set(d.styles.filter(r=>r.action==='refine').map(r=>r.key)),removed=d.styles.filter(r=>r.action==='remove');assert.deepEqual(removed.map(r=>r.number),[19,20]);let changes=0;
 const baseline=json('docs/v1.4.0-preservation.json');assert.equal(baseline.baselineSHA256,'28601265cb15145066b959973a49010877a59d1027011a61dc0520432c1fb567');
 for(const [file,hash] of Object.entries(hashes)){const retired=removed.some(r=>file.startsWith('models/'+r.key+'/'));if(retired){const actual='archive/removed-v1.3.0/'+file;assert.equal(createHash('sha256').update(fs.readFileSync(new URL(actual,root))).digest('hex'),hash);assert.ok(!fs.existsSync(new URL(file,root)));}else if(baseline.models[file].before!==hash){assert.ok(allowed.has(file.split('/')[1]),file);changes++;}}
 assert.equal(changes,161);assert.equal(COLLECTION.length,41);
});
test('Feywild Bloom is exactly preserved as the approved extra set 43',()=>{
 const lock=json('docs/feywild-bloom-lock.json');assert.deepEqual(COLLECTION.find(s=>s.key==='cheeky'),lock.catalog);assert.equal(lock.number,43);
 for(const [file,hash] of Object.entries(lock.models))assert.equal(createHash('sha256').update(fs.readFileSync(new URL(file,root))).digest('hex'),hash);
 for(const [file,hash] of Object.entries(lock.approved_render_hashes))assert.equal(createHash('sha256').update(fs.readFileSync(new URL(file,root))).digest('hex'),hash);
 assert.equal(COLLECTION[4].key,'midnight-cheeky');assert.notEqual(COLLECTION[4].id,COLLECTION.find(s=>s.key==='cheeky').id);
});
test('all seven cheeky dice carry pink and aqua mesh colours, woodland artwork and an unmodified colour path',()=>{
 const style=COLLECTION.find(s=>s.key==='cheeky');assert.equal(style.design,'fairy-bloom');assert.equal(style.decoration,'grove');
 for(const type of ['d4','d6','d8','d10','d12','d20','d100']){
  const j=model(`models/cheeky/${type}.glb`);
  for(const prefix of ['CrystalShell_','LiquidCore_']){
   const node=j.nodes.find(n=>n.name.startsWith(prefix));assert.ok(node);const mesh=j.meshes[node.mesh];assert.ok(mesh.primitives.every(p=>p.attributes.COLOR_0!==undefined));
  }
  assert.ok(j.materials.some(m=>m.name.startsWith('Eda_Decoration')&&m.alphaMode==='MASK'&&m.pbrMetallicRoughness.baseColorTexture));
 }
 for(const tag of ['Eda_ResinShell','Eda_Core']){
  const shader={uniforms:{},vertexShader:'#include <begin_vertex>',fragmentShader:'#include <lights_physical_fragment>'};
  compileCrystalMaterial(style,shader,{name:tag+'__cheeky',userData:{}});
  assert.ok(!shader.fragmentShader.includes('diffuseColor.rgb*=mix(edaA,edaB'));
  assert.ok(!shader.fragmentShader.includes('diffuseColor.rgb*=edaCloudColour'));
 }
});
test('nat 1 and nat 20 have fitted statements on the original resin, with the same ink as ordinary numbers',()=>{
 const j=model('models/cheeky/d20.glb'),node=j.nodes[j.scenes[j.scene??0].nodes[0]],layout=JSON.parse(node.extras.statementLayout);
 assert.equal(layout.length,2);
 for(const [value,expected] of [[1,['1','FUCK','ME']],[20,['20','FUCK','YOU']]]){
  const face=layout.find(f=>f.value===value);assert.ok(face);assert.equal(face.font,'DejaVu Sans Condensed Bold');assert.deepEqual(face.lines.map(l=>l.word),expected);
  assert.ok(face.lines[1].height>=14,'bold first word large enough');assert.ok(face.lines[2].height>=19,'large outcome word');
  for(const line of face.lines)assert.ok(line.minY<line.maxY&&line.minX<line.maxX);
 }
 assert.ok(!j.materials.some(m=>m.name.startsWith('Eda_StatementPanel')));
 assert.ok(!j.nodes.some(n=>n.name.startsWith('Nat1Frame')||n.name.startsWith('Nat20Frame')));
 const wordNode=j.nodes.find(n=>n.name.startsWith('BoldStatements')),numberNode=j.nodes.find(n=>n.name.startsWith('RaisedNumerals'));
 assert.equal(j.meshes[wordNode.mesh].primitives[0].material,j.meshes[numberNode.mesh].primitives[0].material);
 for(const face of layout){assert.equal(face.background,'original-resin');assert.equal(face.addedPanel,false);}
 const faces=json('docs/collection-models.json').cheeky.d20.faces;assert.equal(faces.find(f=>f.value===1).label,'FUCK\nME');assert.equal(faces.find(f=>f.value===20).label,'FUCK\nYOU');
});
test('all seven opalite dice carry glossy pearl and rainbow material data',()=>{
 for(const type of ['d4','d6','d8','d10','d12','d20','d100']){
  const j=model(`models/opal/${type}.glb`),shell=j.materials.find(m=>m.name.startsWith('Eda_Opal')),ink=j.materials.find(m=>m.name.startsWith('Eda_RainbowInk'));
  assert.ok(shell.pbrMetallicRoughness.baseColorTexture);assert.ok(shell.pbrMetallicRoughness.roughnessFactor<=.13);
  assert.ok(shell.extensions.KHR_materials_clearcoat.clearcoatFactor>=.8);assert.ok(shell.extensions.KHR_materials_clearcoat.clearcoatRoughnessFactor<=.06);
  assert.equal(shell.extensions.KHR_materials_iridescence.iridescenceFactor,1);assert.ok(ink.pbrMetallicRoughness.baseColorTexture);assert.equal(ink.pbrMetallicRoughness.metallicFactor??1,1);
 }
 const style=COLLECTION.find(s=>s.key==='opal');const m=new T.MeshPhysicalMaterial({name:'Eda_Opal__opal'});processArtisanMaterial(style,'d20',m,{});assert.ok(m.isMeshPhysicalMaterial);
});
