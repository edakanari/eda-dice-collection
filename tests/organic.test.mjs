import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {COLLECTION} from '../scripts/catalog.js';
import {CRYSTAL_SHAPES} from '../scripts/crystal-shapes.js';
import {processCrystalMaterial,compileCrystalMaterial} from '../scripts/collection-materials.js';
import {processArtisanMaterial} from '../scripts/artisan-materials.js';
import * as T from '../tools/vendor/three/build/three.module.js';
const root=new URL('../',import.meta.url),types=['d4','d6','d8','d10','d12','d20','d100'];
const meta=Object.assign({},...['collection-models.json','artisan-models.json'].map(n=>JSON.parse(fs.readFileSync(new URL('docs/'+n,root)))));
const alignment=JSON.parse(fs.readFileSync(new URL('tools/alignment.json',root))).shapes;
function glb(key,type){const b=fs.readFileSync(new URL(`models/${key}/${type}.glb`,root)),n=b.readUInt32LE(12);return {j:JSON.parse(b.subarray(20,20+n)),b:b.subarray(28+n)};}
function attr(j,b,index){const a=j.accessors[index],v=j.bufferViews[a.bufferView];assert.equal(a.componentType,5126);const width={VEC2:2,VEC3:3,VEC4:4}[a.type],out=[];for(let i=0;i<a.count;i++)out.push(Array.from({length:width},(_,k)=>b.readFloatLE((v.byteOffset??0)+(a.byteOffset??0)+i*(v.byteStride??width*4)+k*4)));return out;}
const spatial=/^(OrganicClouds|FoldedFoil|DriedBlossoms|PollenCentres|LoosePetals|OrganicHoneycomb|MossIsland|CurvedMushroomStems|MushroomCanopies|MushroomSpots|FernFronds|FamiliarBody|FamiliarHead|FamiliarEars|FamiliarEyes|CurledFamiliarTail|TinyPlanet|PlanetRings|NaturalCrystalGarden|SoftCloudPuffs|SpatialLightning|ScatteredStardust)_/;
for(const s of COLLECTION.filter(s=>s.organicRevision))test(`${s.key}: spatial inclusions stay within every native hull and flat fields are removed`,()=>{
 for(const type of types){
  const {j,b}=glb(s.key,type);assert.ok(!j.nodes.some(n=>/^(ConceptField|StormField|FaceLightning|CloudInterior)_/.test(n.name??'')));
  const base=alignment[type==='d100'?'d10':type],custom=s.key==='runic'&&['d4','d6','d8','d10','d100'].includes(type)?CRYSTAL_SHAPES.find(x=>x.name==='eda.crystal.'+(type==='d100'?'d10':type)):null;
  const vertices=(custom??base).vertices.map(p=>{const v=new T.Vector3(...p);if(!custom)v.normalize();return v.multiplyScalar(base.scale*100).toArray();});
  for(const node of j.nodes){if(!spatial.test(node.name??'')||node.mesh===undefined)continue;
   for(const p of j.meshes[node.mesh].primitives)for(const v of attr(j,b,p.attributes.POSITION)){
    assert.ok(v.every(Number.isFinite));
    for(const f of meta[s.key][type].faces){const distance=f.indices.reduce((sum,id)=>sum+vertices[id].reduce((a,x,i)=>a+x*f.normal[i],0),0)/f.indices.length;
     assert.ok(v.reduce((a,x,i)=>a+x*f.normal[i],0)<=distance+.05,`${type}/${node.name} protrudes`);
    }
   }
  }
  assert.ok(j.meshes.flatMap(m=>m.primitives).length<=16,'draw calls stay bounded');
 }
});
test('reflective openwork and fractured steel have contrasting caps and dark letter sides in all ten dice',()=>{
 const proof=JSON.parse(fs.readFileSync(new URL('docs/v1.4.0-preservation.json',root)));assert.equal(Object.keys(proof.openworkGeometry).length,28);for(const row of Object.values(proof.openworkGeometry))assert.equal(row.before,row.after,'original font and cage geometry retained');
 for(const key of ['hollow-gold','hollow-copper','fracture'])for(const type of ['d2','dc','df',...types]){
  const {j}=glb(key,type),label=j.nodes.find(n=>/^(Numerals|AuxiliaryLabels)_/.test(n.name??'')),shadow=j.materials.find(m=>m.name.startsWith('Eda_InkShadow__'));
  const ink=j.materials[j.meshes[label.mesh].primitives.find(p=>j.materials[p.material]!==shadow).material];
  assert.ok(ink.pbrMetallicRoughness.baseColorFactor.slice(0,3).every(x=>x>.75));assert.ok(shadow.pbrMetallicRoughness.baseColorFactor.slice(0,3).every(x=>x<.04));
  if(key!=='fracture')assert.ok(j.materials.some(m=>m.name.startsWith('Eda_Accent__')&&m.pbrMetallicRoughness.metallicFactor>.7));
  assert.ok(j.meshes.some(m=>/^(Numerals|AuxiliaryLabels)_/.test(m.name)&&m.primitives.some(p=>p.material===j.materials.indexOf(shadow))));
 }
});
test('Molten Obsidian has separate raised crust and emissive lava, with light numbers',()=>{
 for(const type of ['d2','dc','df',...types]){const {j}=glb('obsidian',type);assert.ok(j.nodes.some(n=>n.name==='VolcanicCrust_obsidian'));assert.ok(j.nodes.some(n=>n.name==='MoltenChannels_obsidian'));assert.ok(!j.nodes.some(n=>n.name?.startsWith('Surface_')));
  const lava=j.materials.find(m=>m.name==='Eda_MoltenLava__obsidian'),crust=j.materials.find(m=>m.name==='Eda_Basalt__obsidian');assert.ok(lava.emissiveTexture);assert.ok(lava.emissiveFactor[0]>lava.emissiveFactor[2]*100);assert.ok(crust.normalTexture);assert.ok(crust.pbrMetallicRoughness.roughnessFactor>=.8);
 }
});
test('coin glitter rotates within the disc plane and uses a distinct shader cache key',()=>{
 const style=COLLECTION.find(s=>s.key==='moon'),mat=()=>({name:'Eda_CoreGlitter__moon',userData:{},color:{set(){}},isMeshPhysicalMaterial:true});
 const coin=mat(),solid=mat();processCrystalMaterial(style,'dc',coin,{});processCrystalMaterial(style,'d20',solid,{});assert.notEqual(coin.customProgramCacheKey(),solid.customProgramCacheKey());
 const shader={uniforms:{},vertexShader:'#include <beginnormal_vertex>\n#include <begin_vertex>',fragmentShader:'#include <lights_physical_fragment>'};compileCrystalMaterial(style,shader,coin);assert.ok(shader.vertexShader.includes('mat3(edaC,edaS,0.,-edaS,edaC,0.,0.,0.,1.)'));
 for(const angle of [0,.4,1,2,4,6]){const c=Math.cos(angle),s=Math.sin(angle),x=42,y=-19,z=3;const rotated=[c*x-s*y,s*x+c*y,z];assert.equal(rotated[2],z);assert.ok(Math.abs(Math.hypot(rotated[0],rotated[1])-Math.hypot(x,y))<1e-8);}
});
test('authored organic resin survives the runtime callback without losing its optical settings',()=>{
 const style=COLLECTION.find(s=>s.key==='midnight'),m=new T.MeshPhysicalMaterial({name:'Eda_ResinShell__midnight',transmission:.98,ior:1.47,roughness:.055,clearcoat:.65});processCrystalMaterial(style,'d20',m,{});assert.equal(m.transmission,.98);assert.equal(m.ior,1.47);assert.equal(m.roughness,.055);assert.equal(m.clearcoat,.65);
 const shader={uniforms:{},vertexShader:'original vertex',fragmentShader:'original fragment'};compileCrystalMaterial(style,shader,m);assert.equal(shader.fragmentShader,'original fragment');
});
test('optional high contrast keeps numbers light on lava and openwork, dark on pale opal',()=>{
 for(const key of ['obsidian','hollow-gold','hollow-copper','opal']){const s=COLLECTION.find(x=>x.key===key),m=new T.MeshPhysicalMaterial({name:'Eda_Ink__'+key});processArtisanMaterial(s,'d20',m,{systemSettings:{highContrast:true}});assert.equal(m.color.getHexString(),key==='opal'?'172031':'f7f1dc');}
});
