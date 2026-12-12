/** Actual DsN loader/material checks without a browser or GPU.
 * Usage: node tests/offline-integration.mjs /path/to/dsn/module /path/to/release/api.js
 * Pillow decodes the embedded PNGs. Shader callbacks run; GPU compilation is not tested.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {registerHooks} from 'node:module';
import * as T from '../tools/vendor/three/build/three.module.js';
registerHooks({resolve(specifier,context,nextResolve){
 if(specifier==='three')return {url:new URL('../tools/vendor/three/build/three.module.js',import.meta.url).href,shortCircuit:true};
 return nextResolve(specifier,context);
}});
const {GLTFLoader}=await import('../tools/vendor/three/examples/jsm/loaders/GLTFLoader.js');
const root=fileURLToPath(new URL('../',import.meta.url));
const [sourceArg,apiArg]=process.argv.slice(2);
if(!sourceArg||!apiArg)throw Error('Supply the tagged DsN module source and released api.js paths.');
const source=path.resolve(sourceArg),apiURL=pathToFileURL(path.resolve(apiArg)).href;
const read=name=>fs.readFile(path.join(source,name),'utf8');
const strip=s=>s.replace(/import\s+[\s\S]*?\s+from\s+['"][^'"]+['"];?/g,'').replace(/export\s+(?=const |class )/g,'');
const {DiceSystem}=await import(apiURL);
const {DICE_SHAPE}=await import(pathToFileURL(path.join(source,'engine/DiceModels.js')).href);
const ShaderUtils=new Function('ShaderChunk','Vector2',strip(await read('engine/ShaderUtils.js'))+';return ShaderUtils;')(T.ShaderChunk,T.Vector2);
const DicePreset=new Function('Group','ShaderUtils','AssetsLoader',strip(await read('engine/DicePreset.js'))+';return DicePreset;')(T.Group,ShaderUtils,{});
const DiceShapeLibrary=new Function('DICE_SHAPE','Vector3',strip(await read('engine/DiceShapeLibrary.js'))+';return DiceShapeLibrary;')(DICE_SHAPE,T.Vector3);
const presets=new Function('DicePreset',strip(await read('engine/DiceDefaultPresets.js'))+';return BASE_PRESETS_LIST;')(DicePreset);
const diceScaleLiteral=(await read('engine/DiceColors.js')).match(/export const DICE_SCALE\s*=\s*(\{[\s\S]*?\n\});/)[1];
const DICE_SCALE=new Function('return ('+diceScaleLiteral+')')();
const DiceFactory=new Function('DicePreset','DiceShapeLibrary','DiceSystem','ShaderUtils','DICE_SCALE',strip(await read('engine/DiceFactory.js'))+';return DiceFactory;')(DicePreset,DiceShapeLibrary,DiceSystem,ShaderUtils,DICE_SCALE);
const factory=Object.create(DiceFactory.prototype),standard=new DiceSystem('standard','Standard');
for(const preset of presets)standard.dice.set(preset.type,preset);
Object.assign(factory,{systems:new Map([['standard',standard]]),baseMaterialCache:{},geometries:{},realisticLighting:true,showcaseScale:100,fontLoadingPromises:[]});
const record={};
globalThis.game={user:{getFlag:()=>null},settings:{get:()=>({})},modules:new Map([['eda-dragon-scale-dice',record]]),dice3d:{DiceFactory:factory,box:{anisotropy:4},uniforms:{globalBloom:{value:0},time:{value:0}}}};
let ready;
globalThis.Hooks={once:(name,callback)=>{if(name==='diceSoNiceReady')ready=callback;},callAll:()=>{}};
globalThis.document={baseURI:pathToFileURL(root+path.sep).href};
globalThis.foundry={utils:{getRoute:()=>apiURL}};
globalThis.ui={notifications:{error:message=>{throw Error(message);}}};
globalThis.CONFIG={Dice:{terms:{c:{name:'Coin'},f:{name:'FateDie'}}}};
const {DIE_TYPES,SYSTEM_ID,COLLECTION}=await import('../scripts/main.js');
assert.equal(typeof ready,'function');assert.equal(ready(factory),undefined);
assert.equal(record.api.systemId,SYSTEM_ID);assert.equal(record.api.sets.length,41);
// Only embedded blobs are fetched. Decoded RGBA data replaces ImageBitmap,
// which is sufficient for loading/material checks without a canvas or GPU.
globalThis.self=globalThis;
globalThis.ProgressEvent=class{constructor(type,props={}){this.type=type;Object.assign(this,props);}};
const decoded=new Map();
globalThis.createImageBitmap=async blob=>{
 const png=Buffer.from(await blob.arrayBuffer()),hash=createHash('sha256').update(png).digest('hex');
 if(!decoded.has(hash)){
  const result=spawnSync('python3',['-c','import sys,struct,io;from PIL import Image;im=Image.open(io.BytesIO(sys.stdin.buffer.read())).convert("RGBA");sys.stdout.buffer.write(struct.pack("<II",*im.size)+im.tobytes())'],{input:png,maxBuffer:16*1024*1024});
  if(result.status!==0)throw Error(result.stderr.toString());
  decoded.set(hash,{width:result.stdout.readUInt32LE(0),height:result.stdout.readUInt32LE(4),data:new Uint8ClampedArray(result.stdout.subarray(8)),close(){}});
 }
 return decoded.get(hash);
};
const gltfLoader=new GLTFLoader();
factory._loaderGLTF={load(url,onLoad,onProgress,onError){
 const name=url.replace('modules/eda-dragon-scale-dice/','');
 fs.readFile(path.join(root,name)).then(bytes=>gltfLoader.parse(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'',onLoad,onError)).catch(onError??(error=>{throw error;}));
}};
const results=[];let materialCount=0;
for(const style of COLLECTION){
 for(const type of DIE_TYPES){
  const preset=factory.systems.get(style.id).dice.get(type);
  assert.equal(preset.shape,style.key==='runic'&&['d4','d6','df','d8','d10','d100'].includes(type)?`eda.crystal.${type==='d100'?'d10':type==='df'?'d6':type}`:['d100','dc','df'].includes(type)?({d100:'d10',dc:'d2',df:'d6'}[type]):type);
  const mesh=await factory.create({type:'showcase',textureCube:null},type,{system:style.id,systemSettings:{colourShift:1,coreMotion:true}});
  assert.ok(mesh?.isObject3D);let materials=0;
  mesh.traverse(child=>{
   if(!child.isMesh)return;
   const material=child.material;
   assert.equal(material.userData.system,style.id);
   const shader={vertexShader:T.ShaderLib.physical.vertexShader,fragmentShader:T.ShaderLib.physical.fragmentShader,uniforms:{}};
   ShaderUtils.applyDiceSoNiceShader.call(material,shader);
   if(material.name.startsWith('Eda_CoreGlitter')){
    assert.equal(shader.uniforms.edaMotion.value,1);
    assert.equal(shader.uniforms.edaTime,game.dice3d.uniforms.time);
   }
   if(material.name==='Eda_DragonScales')assert.equal(shader.uniforms.edaColourShift.value,1);
   assert.ok(shader.uniforms.dsnModelScale);
   materials++;materialCount++;
  });
  assert.ok(materials>=2);
  const expected=type==='d100'?[10,20,30,40,50,60,70,80,90,100]:type==='dc'?[0,1]:type==='df'?[-1,0,1]:Array.from({length:Number(type.slice(1))},(_,i)=>i+1);
  assert.deepEqual(preset.values,expected);
  results.push({style:style.key,type,shape:preset.shape,values:preset.values,materials});
 }
 console.log('LOADER PASS',style.key);
}
const frozen=await factory.create({type:'showcase',textureCube:null},'d20',{system:'eda-moonlit-galaxy',systemSettings:{coreMotion:false}});
let frozenMaterials=0;
frozen.traverse(child=>{
 if(!child.isMesh||!child.material.name.startsWith('Eda_CoreGlitter'))return;
 const shader={vertexShader:T.ShaderLib.physical.vertexShader,fragmentShader:T.ShaderLib.physical.fragmentShader,uniforms:{}};
 ShaderUtils.applyDiceSoNiceShader.call(child.material,shader);
 assert.equal(shader.uniforms.edaMotion.value,0);frozenMaterials++;
});
assert.equal(frozenMaterials,1);
const result={date:'2026-12-12',upstreamVersion:'6.4.6',three:T.REVISION,synchronousRegistration:true,sets:record.api.sets.length,models:results.length,processedMaterials:materialCount,decodedEmbeddedTextures:decoded.size,frozenMotionUniform:0,gpuRenderingTested:false,presets:results};
await fs.writeFile(path.join(root,'docs/offline-integration-results.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify({...result,presets:undefined},null,2));
