import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { processMaterial,beforeShaderCompile } from '../scripts/materials.js';
import { diceApiURL } from '../scripts/paths.js';
const root=fileURLToPath(new URL('../',import.meta.url));
const manifest=JSON.parse(fs.readFileSync(path.join(root,'module.json')));
const metadata=JSON.parse(fs.readFileSync(path.join(root,'docs/model-metadata.json')));
const alignment=JSON.parse(fs.readFileSync(path.join(root,'tools/alignment.json'))).shapes;
const types=['d4','d6','d8','d10','d12','d20','d100'];
function glb(type){const b=fs.readFileSync(path.join(root,'models',type+'.glb'));assert.equal(b.toString('ascii',0,4),'glTF');assert.equal(b.readUInt32LE(4),2);assert.equal(b.readUInt32LE(8),b.length);return JSON.parse(b.toString('utf8',20,20+b.readUInt32LE(12)));}

test('manifest targets Foundry 14 and DsN 6.4.5+, with real relative entrypoints',()=>{
  assert.equal(manifest.id,'eda-dragon-scale-dice');assert.equal(manifest.compatibility.minimum,'14');
  const dependency=manifest.relationships.requires[0];assert.equal(dependency.id,'dice-so-nice');assert.equal(dependency.compatibility.minimum,'6.4.5');
  for(const p of [...manifest.esmodules,manifest.readme,manifest.license,manifest.changelog])assert.ok(fs.existsSync(path.join(root,p)),p);
  assert.equal(dependency.compatibility.verified,'6.4.6');
  assert.equal(dependency.compatibility.maximum,undefined,'patch releases are not blocked');
  const repository='https://github.com/edakanari/eda-dice-collection';
  assert.equal(manifest.url,repository);
  assert.equal(manifest.manifest,`${repository}/releases/latest/download/module.json`);
  assert.equal(manifest.download,`${repository}/releases/download/v${manifest.version}/eda-dice-collection-v${manifest.version}.zip`);
});
for(const type of types){
  test(`${type}: complete embedded model, two meshes, one cloneable root, physical materials`,()=>{
    const j=glb(type);assert.equal(j.scenes[j.scene??0].nodes.length,1);const rootNode=j.nodes[j.scenes[j.scene??0].nodes[0]];
    assert.equal(rootNode.children.length,2);assert.equal(rootNode.extras.dieType,type);assert.equal(j.meshes.length,2);
    for(const b of j.buffers)assert.equal(b.uri,undefined);
    for(const i of j.images)assert.ok(Number.isInteger(i.bufferView),'embedded image');
    assert.ok(j.materials.some(m=>m.name==='Eda_RoseGold'));
    const m=j.materials.find(m=>m.name==='Eda_DragonScales');assert.ok(m.extensions.KHR_materials_iridescence);assert.ok(m.normalTexture);assert.ok(m.pbrMetallicRoughness.metallicRoughnessTexture);
    assert.ok(metadata[type].scales>100);assert.ok(metadata[type].triangles<65000);
    for(const mesh of j.meshes)for(const primitive of mesh.primitives){assert.ok(primitive.attributes.POSITION!==undefined);assert.ok(primitive.attributes.NORMAL!==undefined);assert.ok(primitive.attributes.TEXCOORD_0!==undefined);}
  });
  test(`${type}: every numbered face agrees with the actual DsN collider order`,()=>{
    const shape=alignment[type==='d100'?'d10':type];const records=metadata[type].faces;
    assert.deepEqual(records.map(r=>r.value),shape.faceValues);
    for(const r of records){assert.deepEqual(r.indices,shape.faces[records.indexOf(r)].slice(0,-1));assert.ok(Math.abs(Math.hypot(...r.normal)-1)<1e-5);}
    if(type==='d4')for(const record of records)for(const [vertex,label] of Object.entries(record.label)){
      const opposite=records.find(r=>!r.indices.includes(Number(vertex)));assert.equal(label,opposite.value);
    }
    if(type==='d100')assert.deepEqual(new Set(records.map(r=>r.label)),new Set(['00','10','20','30','40','50','60','70','80','90']));
  });
}
test('colour-shift shader changes scale metal before lighting and preserves gold',()=>{
  const shader={fragmentShader:'#include <normal_fragment_maps>\n#include <lights_physical_fragment>',uniforms:{}};
  const gold={name:'Eda_RoseGold',userData:{}};beforeShaderCompile(shader,gold);assert.ok(!shader.fragmentShader.includes('edaPhase'));
  const scales={name:'Eda_DragonScales',userData:{},isMeshPhysicalMaterial:true,roughnessMap:{}};
  processMaterial('d20',scales,{systemSettings:{colourShift:.6}});assert.equal(scales.roughness,1);beforeShaderCompile(shader,scales);
  assert.equal(shader.uniforms.edaColourShift.value,.6);assert.ok(shader.fragmentShader.includes('dot(normal, normalize(vViewPosition))'));
  assert.ok(shader.fragmentShader.indexOf('diffuseColor.rgb =')<shader.fragmentShader.lastIndexOf('#include <lights_physical_fragment>'));
});
test('dependency script resolves on game origin and supports Foundry route prefixes',()=>{
  assert.equal(diceApiURL('https://game.example/game',p=>'/'+p),'https://game.example/modules/dice-so-nice/api.js');
  assert.equal(diceApiURL('https://game.example/table/game',p=>'/table/'+p),'https://game.example/table/modules/dice-so-nice/api.js');
});
