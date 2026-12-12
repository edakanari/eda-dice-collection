/** Check exported glyph placement against the real DsN D20 and result reader.
 * Args: upstream module directory, previous delivered cheeky D20 GLB.
 */
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import * as T from './vendor/three/build/three.module.js';
const root=new URL('../',import.meta.url),upstream=path.resolve(process.argv[2]);
const {DICE_SHAPE}=await import(pathToFileURL(path.join(upstream,'engine/DiceModels.js')));
const shape=DICE_SHAPE.d20;
function readModel(file){
 const bytes=fs.readFileSync(file),length=bytes.readUInt32LE(12),j=JSON.parse(bytes.subarray(20,20+length)),binary=bytes.subarray(28+length),matrices=new Map();
 function visit(id,parent){
  const n=j.nodes[id],m=n.matrix?new T.Matrix4().fromArray(n.matrix):new T.Matrix4().compose(new T.Vector3(...(n.translation??[0,0,0])),new T.Quaternion(...(n.rotation??[0,0,0,1])),new T.Vector3(...(n.scale??[1,1,1])));
  m.premultiply(parent);matrices.set(id,m);for(const child of n.children??[])visit(child,m);
 }
 for(const id of j.scenes[j.scene??0].nodes)visit(id,new T.Matrix4());
 function positions(prefix){
  const id=j.nodes.findIndex(n=>n.name?.startsWith(prefix));assert.ok(id>=0,prefix);const n=j.nodes[id],points=[];
  for(const p of j.meshes[n.mesh].primitives){
   const a=j.accessors[p.attributes.POSITION],v=j.bufferViews[a.bufferView];assert.equal(a.componentType,5126);const offset=(v.byteOffset??0)+(a.byteOffset??0),stride=v.byteStride??12;
   for(let i=0;i<a.count;i++)points.push(new T.Vector3(...[0,4,8].map(o=>binary.readFloatLE(offset+i*stride+o))).applyMatrix4(matrices.get(id)));
  }
  return points;
 }
 return {j,positions};
}
const styleKey=process.argv[4]??'cheeky';
const current=readModel(new URL(`models/${styleKey}/d20.glb`,root)),previous=readModel(path.resolve(process.argv[3]));
const radius=JSON.parse(fs.readFileSync(new URL('tools/alignment.json',root))).shapes.d20.scale*100;
const vertices=shape.vertices.map(v=>new T.Vector3(...v).normalize().multiplyScalar(radius));
const faces=shape.faces.map((f,i)=>{
 const p=f.slice(0,-1).map(k=>vertices[k]),normal=p[1].clone().sub(p[0]).cross(p[2].clone().sub(p[0])).normalize();return {value:shape.faceValues[i],normal,distance:normal.dot(p[0])};
});
function groups(points){
 const result=new Map();
 for(const v of points){const nearest=faces.reduce((best,f)=>v.dot(f.normal)-f.distance>v.dot(best.normal)-best.distance?f:best);result.set(nearest.value,(result.get(nearest.value)??0)+1);}
 return result;
}
const words=groups(current.positions('BoldStatements')),ordinary=groups(current.positions('RaisedNumerals'));
assert.deepEqual([...words.keys()].sort((a,b)=>a-b),[1,20]);
assert.deepEqual([...ordinary.keys()].sort((a,b)=>a-b),Array.from({length:18},(_,i)=>i+2));
const geometryKey=points=>createHash('sha256').update(points.map(v=>v.toArray().map(c=>Math.round(c*1e5)).join(',')).sort().join(';')).digest('hex');
const oldOrdinary=previous.positions('RaisedNumerals').filter(v=>![1,20].includes(faces.reduce((best,f)=>v.dot(f.normal)-f.distance>v.dot(best.normal)-best.distance?f:best).value));
const ordinaryNumberGeometryUnchanged=geometryKey(current.positions('RaisedNumerals'))===geometryKey(oldOrdinary);
const f1=faces.find(f=>f.value===1),f20=faces.find(f=>f.value===20);assert.ok(f1.normal.dot(f20.normal)<-.999999);
const source=fs.readFileSync(path.join(upstream,'web-workers/PhysicsWorker.js'),'utf8'),start=source.indexOf('getDiceValue(id){'),open=source.indexOf('{',start);assert.ok(start>=0);
let end=open+1,depth=1;for(;depth&&end<source.length;end++){if(source[end]==='{')depth++;else if(source[end]==='}')depth--;}
const method=source.slice(open+1,end-1),getValue=new Function('Vector3','return function(id){'+method+'}')(T.Vector3),results=[];
for(const f of faces){
 const dice={diceShape:'d20',shapes:[{faceNormals:faces.map(g=>g.normal)}],quaternion:new T.Quaternion().setFromUnitVectors(f.normal,new T.Vector3(0,1,0))};
 const value=getValue.call({diceList:new Map([['test',dice]]),shapeDefs:new Map([['d20',shape]])},'test');assert.equal(value,f.value);results.push({faceValue:f.value,result:value});
}
const report={date:'2026-12-11',upstreamVersion:'6.4.6',source:'actual DiceModels.d20 and unmodified PhysicsWorker.getDiceValue',methodSha256:createHash('sha256').update(method).digest('hex'),replacementFaceValues:[...words.keys()].sort((a,b)=>a-b),replacements:{1:'FUCK ME',20:'FUCK YOU'},replacementVertices:Object.fromEntries(words),ordinaryNumberGeometryUnchanged,style:styleKey,opposite1And20:true,all20WorkerResultsMatch:true,noAddedBackgroundPanel:!current.j.materials.some(m=>m.name.startsWith('Eda_StatementPanel')),dynamicRollingTested:false,results};
assert.equal(report.noAddedBackgroundPanel,true);
fs.writeFileSync(new URL(process.argv[5]??'docs/d20-face-placement.json',root),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify({...report,results:undefined},null,2));
