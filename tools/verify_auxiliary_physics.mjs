/** Check all added face orientations with DsN's actual reader and cannon-es.
 * node tools/verify_auxiliary_physics.mjs /path/to/dsn/module /path/to/cannon-es.js
 */
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import * as T from './vendor/three/build/three.module.js';
import {CRYSTAL_SHAPES} from '../scripts/crystal-shapes.js';
const [upstream,cannonPath]=process.argv.slice(2);
const C=await import(pathToFileURL(path.resolve(cannonPath)).href);
const {DICE_SHAPE}=await import(pathToFileURL(path.resolve(upstream,'engine/DiceModels.js')).href);
const source=fs.readFileSync(path.join(upstream,'web-workers/PhysicsWorker.js'),'utf8');
const start=source.indexOf('getDiceValue(id){'),open=source.indexOf('{',start);let depth=1,end=open+1;
for(;depth&&end<source.length;end++){if(source[end]==='{')depth++;else if(source[end]==='}')depth--;}
assert.ok(start>=0&&depth===0);
const reader=new Function('Vector3','return function(id){'+source.slice(open+1,end-1)+'}')(T.Vector3);
const metadata=JSON.parse(fs.readFileSync(new URL('../docs/auxiliary-models.json',import.meta.url)));
const coinOrientation=new T.Quaternion().setFromAxisAngle(new T.Vector3(1,0,0),Math.PI/2);
const results=[];
for(const [style,types] of Object.entries(metadata))for(const [type,info] of Object.entries(types)){
 const def=type==='df'?(style==='runic'?CRYSTAL_SHAPES.find(s=>s.name==='eda.crystal.d6'):DICE_SHAPE.d6):DICE_SHAPE.d2;
 const shape=type==='df'?new C.ConvexPolyhedron({vertices:def.vertices.map(v=>new C.Vec3(...v)),faces:def.faces.map(f=>def.skipLastFaceIndex?f.slice(0,-1):f)}):new C.Cylinder(1,1,.1,8);
 for(const [faceIndex,face] of info.faces.entries()){
  const normal=new T.Vector3(...face.normal);if(type!=='df')normal.applyQuaternion(coinOrientation);
  const dice={diceShape:info.physicsShape,shapes:[shape],quaternion:new T.Quaternion().setFromUnitVectors(normal,new T.Vector3(0,1,0))};
  const raw=reader.call({diceList:new Map([['test',dice]]),shapeDefs:new Map([[info.physicsShape,def]])},'test');
  assert.equal(raw,face.colliderValue,style+'/'+type+' native collider orientation');
  const value=type==='df'?(raw-1)%3-1:type==='dc'?raw-1:raw;
  assert.equal(value,face.value,style+'/'+type+' displayed result');
  results.push({style,type,face:faceIndex,colliderValue:raw,result:value,label:face.label});
 }
}
assert.equal(results.length,410);
const report={upstreamVersion:'6.4.6',cannonVersion:'0.20.0',checkedFaces:results.length,method:'unmodified PhysicsWorker.getDiceValue with actual cannon-es collider normals; native Coin/Fate value mapping',dynamicThrowsTested:false,results};
fs.writeFileSync(new URL('../docs/auxiliary-physics.json',import.meta.url),JSON.stringify(report,null,2)+'\n');
console.log('Verified all',results.length,'new face orientations.');
