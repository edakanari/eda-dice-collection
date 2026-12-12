/** Uses actual unmodified DsN 6.4.5/6.4.6 classes; game shell and hook bus are stubs.
 * This is an engine integration check, not a live Foundry/Forge world test.
 */
export async function verifyUpstream(upstream,publicAPI,view,upstreamVersion='6.4.6'){
 const T=view.THREE,read=async p=>{const r=await fetch(`${upstream}/${p}`);if(!r.ok)throw Error(p);return r.text();};
 const strip=s=>s.replace(/import\s+[\s\S]*?\s+from\s+['"][^'"]+['"];?/g,'').replace(/export\s+(?=const |class )/g,'');
 const {DiceSystem}=await import(publicAPI),{DICE_SHAPE}=await import(`${upstream}/engine/DiceModels.js`);
 const ShaderUtils=new Function('ShaderChunk','Vector2',strip(await read('engine/ShaderUtils.js'))+';return ShaderUtils;')(T.ShaderChunk,T.Vector2);
 const DicePreset=new Function('Group','ShaderUtils','AssetsLoader',strip(await read('engine/DicePreset.js'))+';return DicePreset;')(T.Group,ShaderUtils,{});
 const DiceShapeLibrary=new Function('DICE_SHAPE','Vector3',strip(await read('engine/DiceShapeLibrary.js'))+';return DiceShapeLibrary;')(DICE_SHAPE,T.Vector3);
 const presets=new Function('DicePreset',strip(await read('engine/DiceDefaultPresets.js'))+';return BASE_PRESETS_LIST;')(DicePreset);
 const DiceFactory=new Function('DicePreset','DiceShapeLibrary','DiceSystem','ShaderUtils',strip(await read('engine/DiceFactory.js'))+';return DiceFactory;')(DicePreset,DiceShapeLibrary,DiceSystem,ShaderUtils);
 const f=Object.create(DiceFactory.prototype),standard=new DiceSystem('standard','Standard');for(const p of presets)standard.dice.set(p.type,p);
 Object.assign(f,{systems:new Map([['standard',standard]]),baseMaterialCache:{},geometries:{},realisticLighting:true,showcaseScale:100,fontLoadingPromises:[]});
 const {GLTFLoader}=await import('../tools/vendor/three/examples/jsm/loaders/GLTFLoader.js');f._loaderGLTF=new GLTFLoader();
 const moduleRecord={};globalThis.game={user:{getFlag:()=>null},settings:{get:()=>({})},modules:new Map([['eda-dragon-scale-dice',moduleRecord]]),dice3d:{DiceFactory:f,box:{anisotropy:4},uniforms:{globalBloom:{value:0},time:{value:0}}}};
 let readyHook;globalThis.Hooks={once:(name,cb)=>{if(name==='diceSoNiceReady')readyHook=cb;},callAll:()=>{}};globalThis.foundry={utils:{getRoute:()=>publicAPI}};
 globalThis.ui={notifications:{error:m=>{throw Error(m);}}};
 const {DIE_TYPES,SYSTEM_ID,COLLECTION}=await import('../scripts/main.js');if(!readyHook)throw Error('Readiness hook missing');
 const hookResult=readyHook(f);
 if(hookResult instanceof Promise)throw Error('Registration hook must finish synchronously');
 if(moduleRecord.api?.systemId!==SYSTEM_ID||moduleRecord.api?.sets.length!==41)throw Error('Collection registration failed');
 const load=f._loaderGLTF.load.bind(f._loaderGLTF);f._loaderGLTF.load=(url,...args)=>load(url.replace('modules/eda-dragon-scale-dice/','../'),...args);
 const results=[];
 for(const style of COLLECTION){
  await view.selectStyle(style.key);
  for(const type of DIE_TYPES){
   const preset=f.systems.get(style.id).dice.get(type);if(preset?.shape!==(style.key==='runic'&&['d4','d6','d8','d10','d100'].includes(type)?`eda.crystal.${type==='d100'?'d10':type}`:type==='d100'?'d10':type))throw Error('Wrong physics shape: '+style.key+'/'+type);
   const mesh=await f.create({type:'showcase',textureCube:view.scene.environment},type,{system:style.id,systemSettings:{colourShift:1,coreMotion:true}});let materials=0;
   mesh.traverse(o=>{if(o.isMesh){materials++;if(o.material.userData.system!==style.id)throw Error('Material bypassed DiceSystem');}});
   const expected=style.family==='dragon'?2:view.metadata[type].meshes;if(materials!==expected)throw Error('Missing model components');
   view.models.set(type,mesh);results.push({style:style.key,type,shape:preset.shape,scale:preset.scale,values:preset.values,materials});
  }
  view.layout('set');view.render();
  if(view.renderer.info.programs.some(p=>p.diagnostics?.runnable===false))throw Error('Failed shader: '+style.key);
  console.log('ENGINE PASS',style.key);
 }
 // Pixel comparison for actual core motion, holding camera and die still.
 await view.selectStyle('moon');
 const moving=await f.create({type:'showcase',textureCube:view.scene.environment},'d20',{system:'eda-moonlit-galaxy',systemSettings:{coreMotion:true}});
 view.models.set('d20',moving);view.layout('d20');const clock=game.dice3d.uniforms.time;
 const sample=()=>{const gl=view.renderer.getContext(),pixel=new Uint8Array(view.renderer.domElement.width*view.renderer.domElement.height*4);view.render();gl.readPixels(0,0,view.renderer.domElement.width,view.renderer.domElement.height,gl.RGBA,gl.UNSIGNED_BYTE,pixel);return pixel;};
 clock.value=0;const a=sample();clock.value=7;const b=sample();let changed=0;for(let i=0;i<a.length;i+=4)if(Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2])>5)changed++;
 if(changed<10)throw Error('Core motion produced no visible pixel change');
 const frozen=await f.create({type:'showcase',textureCube:view.scene.environment},'d20',{system:'eda-moonlit-galaxy',systemSettings:{coreMotion:false}});view.models.set('d20',frozen);view.layout('d20');clock.value=0;const c=sample();clock.value=7;const d=sample();let frozenChanged=0;for(let i=0;i<c.length;i++)if(c[i]!==d[i])frozenChanged++;
 if(frozenChanged!==0)throw Error('Core off switch still animates');
 // Render the same production material at the engine's metre scale.
 f.showcaseScale=.016;
 const small=await f.create({type:'showcase',textureCube:view.scene.environment},'d6',{system:'eda-honeybee',systemSettings:{coreMotion:true}});
 const parent=new T.Group();parent.scale.setScalar(small.userData.modelScale);parent.add(small);small.rotation.set(.25,.4,0);
 const worldScene=new T.Scene();worldScene.background=new T.Color('#34343f');worldScene.environment=view.scene.environment;worldScene.add(parent,new T.HemisphereLight(0xffffff,0x303050,2));
 parent.updateMatrixWorld(true);const bb=new T.Box3();parent.traverse(o=>{if(o.isMesh)bb.expandByObject(o);});const center=bb.getCenter(new T.Vector3()),sphere=bb.getBoundingSphere(new T.Sphere());const cam=new T.PerspectiveCamera(34,view.camera.aspect,.00001,2);cam.position.copy(center).add(new T.Vector3(0,.4,1).normalize().multiplyScalar(sphere.radius/Math.sin(17*Math.PI/180)*1.25));cam.lookAt(center);view.renderer.render(worldScene,cam);
 if(sphere.radius<=0||sphere.radius>.1)throw Error('World model scale is incorrect');
 return {upstreamVersion,three:T.REVISION,readinessHookPassed:true,synchronousRegistration:true,registeredSets:moduleRecord.api.sets.length,presets:results,compiledPrograms:view.renderer.info.programs.length,motion:{changedPixels:changed,frozenChangedChannels:frozenChanged},worldScale:{modelScale:small.userData.modelScale,boundingRadius:sphere.radius},runnable:view.renderer.info.programs.every(p=>p.diagnostics?.runnable!==false)};
}
