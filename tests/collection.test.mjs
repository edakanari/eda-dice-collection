import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {COLLECTION} from '../scripts/catalog.js';
import {processCrystalMaterial,compileCrystalMaterial,linearColour} from '../scripts/collection-materials.js';
const root=new URL('../',import.meta.url),meta=JSON.parse(fs.readFileSync(new URL('docs/collection-models.json',root))),alignment=JSON.parse(fs.readFileSync(new URL('tools/alignment.json',root))).shapes;
const types=['d4','d6','d8','d10','d12','d20','d100'];
function glb(style,type){const b=fs.readFileSync(new URL(`models/${style.key}/${type}.glb`,root));assert.equal(b.readUInt32LE(8),b.length);return JSON.parse(b.subarray(20,20+b.readUInt32LE(12)));}
test('41 distinct selectable sets; source and runtime catalogs agree',()=>{assert.equal(COLLECTION.length,41);assert.equal(new Set(COLLECTION.map(s=>s.id)).size,41);assert.deepEqual(COLLECTION,JSON.parse(fs.readFileSync(new URL('tools/styles.json',root))));});
for(const style of COLLECTION.filter(s=>['core','foil'].includes(s.family)))for(const type of types){
 test(`${style.key}/${type}: embedded glass model, contained core or foil, one cloneable root`,()=>{
  const j=glb(style,type),node=j.nodes[j.scenes[j.scene??0].nodes[0]];assert.equal(j.scenes[j.scene??0].nodes.length,1);assert.equal(node.extras.dieType,type);assert.equal(node.extras.style,style.key);assert.equal(node.children.length,j.meshes.length);assert.ok(j.nodes.some(n=>n.name===node.extras.glow));
  for(const b of j.buffers)assert.equal(b.uri,undefined);for(const i of j.images??[])assert.ok(Number.isInteger(i.bufferView));
  const shell=j.materials.find(m=>m.name.startsWith('Eda_ResinShell'));assert.ok(Math.abs(shell.extensions.KHR_materials_transmission.transmissionFactor-(style.organicRevision?.98:style.conceptRevision?.94:1))<1e-6);assert.ok(shell.extensions.KHR_materials_volume.thicknessFactor>0);
  if(style.organicRevision){assert.ok(!j.nodes.some(n=>n.name.startsWith('ConceptField_')));assert.ok(j.nodes.some(n=>n.name.startsWith(style.family==='foil'?'FoldedFoil_':style.key==='sakura'?'DriedBlossoms_':style.key==='grove'?'MossIsland_':style.key==='familiar'?'FamiliarBody_':'OrganicClouds_')));}
  else assert.ok(j.nodes.some(m=>m.name.startsWith(style.family==='core'?'LiquidCore_':'HolographicFoil_')));
  if(style.decoration)assert.ok(j.materials.some(m=>m.name.startsWith('Eda_Decoration')&&m.alphaMode==='MASK'));
  if(style.leaf)assert.ok(j.meshes.some(m=>m.name.startsWith('GoldLeaf')));
  assert.ok(meta[style.key][type].triangles<(style.conceptRevision?45000:20000));assert.ok(meta[style.key][type].coreRadius<meta[style.key][type].radius*.8);
 });
 test(`${style.key}/${type}: face results and labels match Dice So Nice physics`,()=>{
  const shape=alignment[type==='d100'?'d10':type],records=meta[style.key][type].faces;assert.deepEqual(records.map(f=>f.value),shape.faceValues);
  records.forEach((f,i)=>{assert.deepEqual(f.indices,shape.faces[i].slice(0,-1));assert.ok(Math.abs(Math.hypot(...f.normal)-1)<1e-5);});
  if(type==='d4')for(const f of records)for(const [vertex,label] of Object.entries(f.label))assert.equal(label,records.find(r=>!r.indices.includes(+vertex)).value);
  if(type==='d100')assert.deepEqual(new Set(records.map(f=>f.label)),new Set(['00','10','20','30','40','50','60','70','80','90']));
  if(type==='d20'&&style.icon)assert.equal(records.find(f=>f.value===20).label,'emblem:'+style.icon);
  if(type==='d20'&&style.rude){assert.equal(records.find(f=>f.value===1).label,'FUCK\nME');assert.equal(records.find(f=>f.value===20).label,'FUCK\nYOU');}
 });
}
test('moving glitter uses DsN time in seconds and a per-appearance off switch',()=>{
 const make=()=>({name:'Eda_CoreGlitter__moon',userData:{},color:{set(){}},isMeshPhysicalMaterial:true});
 const mat=make();processCrystalMaterial(COLLECTION.find(s=>s.key==='moon'),'d20',mat,{systemSettings:{coreMotion:false}});
 const shader={vertexShader:'#include <beginnormal_vertex>\n#include <begin_vertex>',fragmentShader:'#include <lights_physical_fragment>',uniforms:{}};
 const clock={value:9};globalThis.game={dice3d:{uniforms:{time:clock}}};compileCrystalMaterial(COLLECTION.find(s=>s.key==='moon'),shader,mat);
 assert.equal(shader.uniforms.edaTime,clock);assert.equal(shader.uniforms.edaMotion.value,0);assert.ok(shader.vertexShader.includes('objectNormal=mat3'));assert.ok(shader.vertexShader.includes('edaTime*0.24*edaMotion'));delete globalThis.game;
});
test('colour inputs use linear RGB and shader tint precedes physical lighting',()=>{
 assert.deepEqual(linearColour('#ffffff'),[1,1,1]);assert.deepEqual(linearColour('#000000'),[0,0,0]);
 const mat={name:'Eda_ResinShell__emberfrost',userData:{}},shader={vertexShader:'#include <begin_vertex>',fragmentShader:'#include <lights_physical_fragment>',uniforms:{}};
 compileCrystalMaterial(COLLECTION.find(s=>s.key==='emberfrost'),shader,mat);assert.ok(!shader.fragmentShader.includes('diffuseColor.rgb*='),'refined embedded colours must not be tinted twice');
});
