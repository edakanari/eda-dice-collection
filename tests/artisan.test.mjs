import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {COLLECTION} from '../scripts/catalog.js';
import {CRYSTAL_SHAPES} from '../scripts/crystal-shapes.js';
import {shapeFor} from '../scripts/register.js';
import * as T from '../tools/vendor/three/build/three.module.js';
import {processArtisanMaterial} from '../scripts/artisan-materials.js';
const root=new URL('../',import.meta.url),meta=JSON.parse(fs.readFileSync(new URL('docs/artisan-models.json',root))),base=JSON.parse(fs.readFileSync(new URL('tools/alignment.json',root))).shapes;
const types=['d4','d6','d8','d10','d12','d20','d100'];
const artisan=COLLECTION.filter(s=>s.family==='artisan');
function model(style,type){const bytes=fs.readFileSync(new URL(`models/${style.key}/${type}.glb`,root));assert.equal(bytes.readUInt32LE(8),bytes.length);assert.equal(bytes.toString('ascii',0,4),'glTF');return JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)));}
test('27 active artisan sets retain the chosen families',()=>{
 assert.equal(artisan.length,27);assert.equal(artisan.filter(s=>s.source==='reference').length,13);assert.equal(artisan.filter(s=>s.source==='expansion').length,14);
 assert.deepEqual(artisan.slice(-14).map(s=>s.key),['rosequartz','malachite','elderwood','ivory','willow','nocturne','roseglass','terrarium','stormglass','obsidian','velvet','moonsteel','moonfire','spelllight']);
});
test('13 legacy styles have an exact baseline. Only Cathedral changes in this review',()=>{
 const p=JSON.parse(fs.readFileSync(new URL('docs/v1.4.0-preservation.json',root)));let count=0;
 assert.deepEqual(p.preservedStyles,['dragon','amethyst','lagoon','gear-gold','gear-prism','cathedral','mosaic','willow','nocturne','moonsteel','moonfire','spelllight','cheeky']);
 const current=JSON.parse(fs.readFileSync(new URL('docs/appearance-review.json',root)));
 for(const key of p.preservedStyles){assert.deepEqual(COLLECTION.find(s=>s.key===key),p.baselineCatalog.find(s=>s.key===key));for(const type of types){const file=`models/${key==='dragon'?'':key+'/'}${type}.glb`;const item=current.models[file];assert.equal(item.before,p.models[file].before,file);assert.equal(item.changed,key==='cathedral',file);assert.equal(createHash('sha256').update(fs.readFileSync(new URL(file,root))).digest('hex'),item.after,file);count++;}}
 assert.equal(count,91);
});

for(const style of artisan)for(const type of types){
 test(`${style.key}/${type}: complete portable mesh, embedded assets and mapped faces`,()=>{
  const j=model(style,type),node=j.nodes[j.scenes[j.scene??0].nodes[0]],info=meta[style.key][type];
  assert.equal(j.scenes[j.scene??0].nodes.length,1);assert.equal(node.extras.style,style.key);assert.equal(node.extras.dieType,type);
  assert.ok(j.nodes.some(n=>n.name===node.extras.glow));assert.ok(info.triangles>100);assert.ok(info.triangles<50000);
  assert.equal(j.meshes.length,info.meshes);assert.equal(node.children.length,info.meshes);
  for(const buffer of j.buffers)assert.equal(buffer.uri,undefined);
  for(const image of j.images??[])assert.ok(Number.isInteger(image.bufferView));
  const shape=shapeFor(style,type);const def=shape?CRYSTAL_SHAPES.find(s=>s.name===shape):base[type==='d100'?'d10':type];
  assert.equal(node.extras.physicsShape,shape??(type==='d100'?'d10':type));
  assert.deepEqual(JSON.parse(node.extras.faceValues),def.faceValues);assert.deepEqual(info.faces.map(f=>f.value),def.faceValues);
  for(const [i,f] of info.faces.entries()){
   assert.deepEqual(f.indices,def.faces[i].slice(0,-1));assert.ok(Math.abs(Math.hypot(...f.normal)-1)<1e-5);
   assert.ok(Math.abs(new T.Vector3(...f.right).dot(new T.Vector3(...f.up)))<1e-5);
  }
  if(type==='d100')assert.deepEqual(new Set(info.faces.map(f=>f.label)),new Set(['00','10','20','30','40','50','60','70','80','90']));
  if(type==='d4'&&!shape)for(const f of info.faces)for(const [vertex,value] of Object.entries(f.label))assert.equal(value,info.faces.find(g=>!g.indices.includes(+vertex)).value);
  if(style.design==='hollow'){assert.ok(!j.nodes.some(n=>n.name.startsWith('Surface_')));assert.ok(j.nodes.some(n=>n.name.startsWith('Relief_')));}
  if(style.design==='rose')assert.ok(j.nodes.some(n=>n.name.startsWith('PetalsOrCaps_'))&&j.nodes.some(n=>n.name.startsWith('LivingLeaves_')));
  if(style.design==='terrarium')assert.ok(j.nodes.some(n=>n.name.startsWith('MushroomSpots_')));
  if(style.design==='storm')assert.ok(j.nodes.some(n=>n.name.startsWith(style.organicRevision?'SpatialLightning_':'InternalLightning_')));
  if(style.design==='luminous')assert.ok(j.materials.some(m=>m.emissiveFactor?.some(v=>v>0)));
  if(['cathedral','mosaic'].includes(style.design))assert.ok(j.nodes.filter(n=>n.name.startsWith('Pane')).length>=3);
 });
}
for(const shape of CRYSTAL_SHAPES)test(`${shape.name}: convex collider, complete result swaps and rotation symmetries`,()=>{
 const verts=shape.vertices.map(p=>new T.Vector3(...p));
 const normals=shape.faces.map(f=>new T.Vector3().subVectors(verts[f[1]],verts[f[0]]).cross(new T.Vector3().subVectors(verts[f[2]],verts[f[0]])).normalize());
 const values=[...new Set(shape.faceValues)].sort((a,b)=>a-b);assert.equal(Object.keys(shape.rotationCombinations).length,values.length*(values.length-1)/2);
 for(let i=0;i<shape.faces.length;i++){
  const p=verts[shape.faces[i][0]],normal=normals[i];
  for(const v of verts)assert.ok(normal.dot(v.clone().sub(p))<1e-5,'convex outward face');
 }
 for(const [pair,degrees] of Object.entries(shape.rotationCombinations)){
  const [low,high]=pair.split(',').map(Number),matrix=new T.Matrix4().makeRotationFromEuler(new T.Euler(...degrees.map(d=>d*Math.PI/180),'XYZ'));
  for(const v of verts)assert.ok(Math.min(...verts.map(w=>v.clone().applyMatrix4(matrix).distanceTo(w)))<1e-5,'symmetry preserves hull');
  assert.ok(normals[shape.faceValues.indexOf(high)].clone().transformDirection(matrix).distanceTo(normals[shape.faceValues.indexOf(low)])<1e-5,'high-to-low result rotation');
 }
 if(shape.name.endsWith('.d4')){
  assert.equal(shape.faces.length,8);assert.deepEqual(values,[1,2,3,4]);
  for(let i=0;i<normals.length;i++){const other=normals.findIndex(n=>n.dot(normals[i])<-.99999);assert.equal(shape.faceValues[other],shape.faceValues[i]);}
 }
});
test('high contrast numbers are optional and do not recolour glass or decorations',()=>{
 const s=artisan.find(s=>s.key==='opal'),ink=new T.MeshPhysicalMaterial({name:'Eda_RainbowInk__opal',color:'#ccddee',metalness:1,iridescence:1});
 processArtisanMaterial(s,'d20',ink,{systemSettings:{highContrast:true}});assert.equal(ink.color.getHexString(),'172031');assert.equal(ink.iridescence,0);
 const glass=new T.MeshPhysicalMaterial({name:'Eda_Glass__opal',color:'#aaccdd'});processArtisanMaterial(s,'d20',glass,{systemSettings:{highContrast:true}});assert.equal(glass.color.getHexString(),'aaccdd');
});
