import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {COLLECTION} from '../scripts/catalog.js';
import {DIE_TYPES,modelPath,shapeFor,registerDice} from '../scripts/register.js';
const root=new URL('../',import.meta.url);
const metadata=JSON.parse(fs.readFileSync(new URL('docs/auxiliary-models.json',root)));
const digest=b=>createHash('sha256').update(b).digest('hex');
function glb(name){const bytes=fs.readFileSync(new URL(name,root));assert.equal(bytes.readUInt32LE(8),bytes.length);const n=bytes.readUInt32LE(12);return {doc:JSON.parse(bytes.subarray(20,20+n)),bin:bytes.subarray(28+n)};}
test('all 41 styles register all ten native dice types, including coins and Fate',()=>{
 assert.deepEqual(new Set(DIE_TYPES),new Set(['d2','dc','d4','d6','df','d8','d10','d12','d20','d100']));
 const registered=[];
 class System{constructor(id){this.id=id;}addSettingRange(){}addSettingBoolean(){}registerProcessMaterialCallback(){}registerBeforeShaderCompileCallback(){}}
 registerDice({addDiceShape(){},addSystem(){},addDicePreset(p,shape){registered.push({...p,shape});}},System);
 assert.equal(registered.length,410);
 for(const style of COLLECTION)for(const type of DIE_TYPES){
  const p=registered.find(p=>p.system===style.id&&p.type===type);assert.ok(p,style.key+'/'+type);
  assert.ok(fs.existsSync(new URL(modelPath(style,type),root)));
 }
 assert.equal(shapeFor(COLLECTION.find(s=>s.key==='runic'),'df'),'eda.crystal.d6');
});
test('v1.4.0 has 91 protected native hashes and the approved revision protects all 180 chosen models',()=>{
 const p=JSON.parse(fs.readFileSync(new URL('docs/v1.4.0-preservation.json',root)));
 assert.equal(p.originalModels,287);assert.equal(p.changedModels,196);assert.equal(p.preservedModels,91);assert.equal(p.refinedStyles.length,28);assert.equal(p.preservedStyles.length,13);
 const study=JSON.parse(fs.readFileSync(new URL('docs/appearance-review.json',root)));
 assert.deepEqual(study.revised,[2,4,5,6,7,8,9,10,11,13,14,15,16,17,26,27,30,31,32,36,37,38,39]);
 assert.equal(Object.keys(study.models).length,410);
 assert.equal(Object.values(study.models).filter(row=>row.after===row.before).length,180);
 for(const [name,row] of Object.entries(study.models)){assert.equal(digest(fs.readFileSync(new URL(name,root))),row.after,name);assert.equal(row.before!==row.after,study.revised.includes(row.number),name);}
 for(const [name,row] of Object.entries(p.models)){assert.equal(study.models[name].before,row.after,name);assert.equal(row.before!==row.after,row.changed);assert.equal(row.changed,p.refinedStyles.includes(name.split('/')[1]));}
});
test('all 410 added faces agree with the actual upstream collider result reader',()=>{
 const report=JSON.parse(fs.readFileSync(new URL('docs/auxiliary-physics.json',root)));
 assert.equal(report.checkedFaces,410);assert.equal(report.results.length,410);
 for(const row of report.results){
  const expected=metadata[row.style][row.type].faces[row.face];
  assert.equal(row.result,expected.value);assert.equal(row.colliderValue,expected.colliderValue);assert.equal(row.label,expected.label);
 }
});
for(const style of COLLECTION)for(const type of ['d2','dc','df'])test(`${style.key}/${type}: matching authored finish, complete model and native result labels`,()=>{
 const meta=metadata[style.key][type],{doc,bin}=glb(modelPath(style,type)),{doc:source,bin:sourceBin}=glb(meta.sourceModel);
 assert.equal(meta.sourceSHA256,digest(fs.readFileSync(new URL(meta.sourceModel,root))));
 assert.deepEqual(doc.materials,source.materials,'the exact approved materials are reused');
 assert.equal(doc.images?.length??0,source.images?.length??0);
 for(let i=0;i<(doc.images?.length??0);i++){
  const a=doc.bufferViews[doc.images[i].bufferView],b=source.bufferViews[source.images[i].bufferView];
  assert.equal(digest(bin.subarray(a.byteOffset??0,(a.byteOffset??0)+a.byteLength)),digest(sourceBin.subarray(b.byteOffset??0,(b.byteOffset??0)+b.byteLength)),'embedded artwork retained');
 }
 const node=doc.nodes[doc.scenes[doc.scene??0].nodes[0]];
 assert.equal(node.extras.dieType,type);assert.equal(node.extras.style,style.key);assert.equal(node.children.length,doc.meshes.length);
 assert.ok(node.children.some(i=>doc.nodes[i].name===node.extras.glow));
 assert.ok(meta.triangles<100000);assert.ok(meta.materialsCopiedExactly);
 for(const mesh of doc.meshes)for(const primitive of mesh.primitives){
  const accessor=doc.accessors[primitive.attributes.POSITION],limit=type==='df'?175:125;
  assert.ok(accessor.min.every(v=>v>=-limit)&&accessor.max.every(v=>v<=limit),'model fits the native hull scale');
  if(type!=='df')assert.ok(accessor.min[2]>=-20&&accessor.max[2]<=20,'coin stays a thin disc');
 }
 for(const image of doc.images??[])assert.ok(Number.isInteger(image.bufferView));
 const counts=new Map();for(const f of meta.faces)counts.set(f.label,(counts.get(f.label)??0)+1);
 if(type==='df')assert.deepEqual(counts,new Map([['+',2],['',2],['−',2]]));
 if(type==='dc')assert.deepEqual(new Set(counts.keys()),new Set(['HEADS','TAILS']));
 if(type==='d2')assert.deepEqual(new Set(counts.keys()),new Set(['1','2']));
 if(type!=='df')for(const f of meta.faces){assert.equal(f.colliderValue,f.normal[2]>0?2:1);assert.equal(f.value,type==='dc'?f.colliderValue-1:f.colliderValue);}
 assert.ok(!doc.nodes.some(n=>n.name?.startsWith('Numerals_')||n.name?.startsWith('RaisedNumerals_')),'old numeric face mesh removed');
});
