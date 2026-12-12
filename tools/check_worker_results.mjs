/** Exercise the actual upstream result-reading method on every collider face. */
import fs from 'node:fs';
import path from 'node:path';
import * as T from '../tools/vendor/three/build/three.module.js';
import {CRYSTAL_SHAPES} from '../scripts/crystal-shapes.js';
const source=fs.readFileSync(process.argv[2],'utf8');
const start=source.indexOf('getDiceValue(id){');if(start<0)throw Error('Upstream method not found');
let open=source.indexOf('{',start),depth=1,end=open+1;
for(;depth&&end<source.length;end++){if(source[end]==='{')depth++;else if(source[end]==='}')depth--;}
const getValue=new Function('Vector3','return function(id){'+source.slice(open+1,end-1)+'}')(T.Vector3);
const results=[];
for(const shape of CRYSTAL_SHAPES){
 const verts=shape.vertices.map(v=>new T.Vector3(...v));
 const normals=shape.faces.map(f=>verts[f[1]].clone().sub(verts[f[0]]).cross(verts[f[2]].clone().sub(verts[f[0]])).normalize());
 for(let i=0;i<normals.length;i++){
  const dice={diceShape:shape.name,shapes:[{faceNormals:normals}],quaternion:new T.Quaternion().setFromUnitVectors(normals[i],new T.Vector3(0,1,0))};
  const world={diceList:new Map([['test',dice]]),shapeDefs:new Map([[shape.name,shape]])};
  const value=getValue.call(world,'test');if(value!==shape.faceValues[i])throw Error(shape.name+' face '+i+' result mismatch');
  results.push({shape:shape.name,face:i,result:value});
 }
}
fs.writeFileSync(new URL('../docs/worker-result-checks.json',import.meta.url),JSON.stringify({upstreamVersion:'6.4.6',checkedFaces:results.length,method:'unmodified PhysicsWorker.getDiceValue',physicalSimulationTested:false,results},null,2)+'\n');
console.log('Actual worker result-reading checks passed for',results.length,'custom-collider faces.');
