import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {processMaterial,beforeShaderCompile} from '../scripts/materials.js';
import {processCrystalMaterial,compileCrystalMaterial,setPreviewTime} from '../scripts/collection-materials.js';
import {processArtisanMaterial} from '../scripts/artisan-materials.js';
import {COLLECTION} from '../scripts/catalog.js';
const host=document.querySelector('#stage'),labelHost=document.querySelector('#labels');
const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.outputColorSpace=THREE.SRGBColorSpace;
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;host.prepend(renderer.domElement);
const scene=new THREE.Scene();scene.background=new THREE.Color('#11121a');
const pmrem=new THREE.PMREMGenerator(renderer),room=new RoomEnvironment();scene.environment=pmrem.fromScene(room,.04).texture;scene.environmentIntensity=1.05;
const camera=new THREE.PerspectiveCamera(34,1,1,5000);
const key=new THREE.DirectionalLight(0xfff1e9,1.1);key.position.set(-250,700,500);key.castShadow=true;key.shadow.mapSize.set(2048,2048);
Object.assign(key.shadow.camera,{left:-900,right:900,top:600,bottom:-600,far:2000});key.shadow.normalBias=.6;scene.add(key);
const fill=new THREE.DirectionalLight(0xd7eaff,.6);fill.position.set(400,350,-250);scene.add(fill);
const floor=new THREE.Mesh(new THREE.PlaneGeometry(4000,4000),new THREE.MeshStandardMaterial({color:'#15151d',metalness:0,roughness:.86}));floor.rotation.x=-Math.PI/2;floor.position.y=-126;floor.receiveShadow=true;scene.add(floor);
floor.material.envMap=scene.environment;floor.material.envMapIntensity=.06;floor.material.color.set('#0a0a10');
const group=new THREE.Group();scene.add(group);
const types=['d2','dc','d4','d6','df','d8','d10','d12','d20','d100'],models=new Map(),cache=new Map(),loader=new GLTFLoader();
const [dragonInfo,crystalInfo,artisanInfo,auxiliaryInfo]=await Promise.all(['model-metadata','collection-models','artisan-models','auxiliary-models'].map(n=>fetch('../docs/'+n+'.json').then(r=>r.json())));
let style=COLLECTION[0],modelInfo=dragonInfo,selected='set',spinning=false,motion=true,manualTime=false,drag=false,previous={x:0,y:0};
const labels=[];
let selectionVersion=0;
function disposeSet(loaded){
 const geometries=new Set(),materials=new Set(),textures=new Set();
 for(const root of loaded.values())root.traverse(o=>{if(o.isMesh){geometries.add(o.geometry);for(const m of Array.isArray(o.material)?o.material:[o.material]){materials.add(m);for(const value of Object.values(m))if(value?.isTexture)textures.add(value);}}});
 for(const t of textures)t.dispose();for(const m of materials)m.dispose();for(const g of geometries)g.dispose();
}
async function selectStyle(keyName){
  const request=++selectionVersion,chosen=COLLECTION.find(s=>s.key===keyName);
  window.previewReady=false;if(!chosen)throw Error('Unknown dice set');
  document.querySelector('#status').textContent='Loading '+chosen.name+'…';
  if(!cache.has(keyName)){
    const loaded=new Map();
    for(const type of types){
      const gltf=await loader.loadAsync(`../models/${chosen.family==='dragon'?'':chosen.key+'/'}${type}.glb`),root=gltf.scene.children[0];
      root.traverse(o=>{if(o.isMesh){o.castShadow=o.userData.castShadow!==false;o.receiveShadow=true;
        for(const mat of Array.isArray(o.material)?o.material:[o.material]){
          if(chosen.family==='dragon'){processMaterial(type,mat,{systemSettings:{colourShift:1}});mat.onBeforeCompile=function(shader){beforeShaderCompile(shader,this);};}
          else if(chosen.family==='artisan'){processArtisanMaterial(chosen,type,mat,{systemSettings:{highContrast:false}});}
          else{const ownedStyle=chosen;processCrystalMaterial(ownedStyle,type,mat,{systemSettings:{coreMotion:motion}});mat.onBeforeCompile=function(shader){compileCrystalMaterial(ownedStyle,shader,this);};}
        }
      }});loaded.set(type,root);
    }cache.set(keyName,loaded);
  }
  if(request!==selectionVersion)return;
  style=chosen;
  const owned=cache.get(keyName);cache.delete(keyName);cache.set(keyName,owned);
  while(cache.size>2){const oldest=cache.keys().next().value;disposeSet(cache.get(oldest));cache.delete(oldest);}
  models.clear();for(const [t,m] of cache.get(keyName))models.set(t,m);modelInfo={...(chosen.family==='dragon'?dragonInfo:chosen.family==='artisan'?artisanInfo[keyName]:crystalInfo[keyName]),...auxiliaryInfo[keyName]};
  setMotion(motion);
  document.querySelector('#style').value=keyName;document.querySelector('h1').textContent=chosen.name;document.querySelector('#description').textContent=chosen.description;
  layout(selected);window.previewReady=true;
}
function layout(type){
  selected=type;group.clear();labelHost.replaceChildren();labels.length=0;group.rotation.set(0,0,0);floor.visible=true;
  const show=type==='set'?types:[type];
  show.forEach((t,i)=>{
    const root=models.get(t).clone(true),info=modelInfo[t];
    const face=info.faces.find(f=>f.value===(t==='d4'?1:t==='d20'?20:t==='d6'?6:info.faces[0].value));
    const n=new THREE.Vector3(...face.normal),targetN=new THREE.Vector3(0,.53,.848).normalize();
    const original=new THREE.Matrix4().makeBasis(new THREE.Vector3(...face.right),new THREE.Vector3(...face.up),n);
    const target=new THREE.Matrix4().makeBasis(new THREE.Vector3(1,0,0),new THREE.Vector3(0,targetN.z,-targetN.y),targetN);
    root.quaternion.setFromRotationMatrix(target.multiply(original.transpose()));if(t==='d4'&&style.key!=='runic')root.quaternion.setFromUnitVectors(n,new THREE.Vector3(0,-1,0));
    const box=new THREE.Box3().setFromObject(root);root.position.y=-126-box.min.y;
    if(type==='set'){root.position.x=(i%5-2)*255;root.position.z=i<5?-170:180;}
    group.add(root);
    const label=document.createElement('span');label.className='label';label.textContent=({dc:'COIN',df:'FATE',d100:'PERCENTILE'}[t]??t.toUpperCase());labelHost.append(label);labels.push({label,position:new THREE.Vector3(root.position.x,type==='set'&&i<5?150:-126,root.position.z+(type==='set'&&i<5?-40:137))});
  });
  camera.position.set(0,type==='set'?850:410,type==='set'?1550:590);camera.lookAt(0,-15,0);
  document.querySelectorAll('[data-type]').forEach(b=>b.classList.toggle('active',b.dataset.type===type));
  document.querySelector('#status').textContent=type==='set'?'10 dice · '+style.name:`${type.toUpperCase()} · ${modelInfo[type].triangles.toLocaleString()} triangles`;
  render();
}
function resize(){renderer.setSize(host.clientWidth,host.clientHeight);camera.aspect=host.clientWidth/host.clientHeight;camera.updateProjectionMatrix();render();}
function render(){scene.updateMatrixWorld();for(const {label,position} of labels){const p=position.clone().applyMatrix4(group.matrixWorld).project(camera);label.style.left=`${(p.x*.5+.5)*host.clientWidth}px`;label.style.top=`${(-p.y*.5+.5)*host.clientHeight}px`;label.style.display=drag?'none':'';}renderer.render(scene,camera);}
function tick(seconds){setPreviewTime(seconds);render();}
function setMotion(enabled){motion=enabled;for(const model of models.values())model.traverse(o=>{if(o.isMesh)for(const mat of Array.isArray(o.material)?o.material:[o.material]){mat.userData.edaMotion=enabled?1:0;mat.needsUpdate=true;}});}
function backdrop(light){scene.background.set(light?'#d9dbe0':'#11121a');floor.material.color.set(light?'#c6c8d0':'#15151d');render();}
host.addEventListener('pointerdown',e=>{drag=true;previous={x:e.clientX,y:e.clientY};host.setPointerCapture(e.pointerId);});
host.addEventListener('pointermove',e=>{if(!drag)return;const dx=e.clientX-previous.x,dy=e.clientY-previous.y;for(const o of group.children){o.rotateOnWorldAxis(new THREE.Vector3(0,1,0),dx*.008);o.rotateOnWorldAxis(new THREE.Vector3(1,0,0),dy*.008);}previous={x:e.clientX,y:e.clientY};render();});
host.addEventListener('pointerup',()=>{drag=false;render();});host.addEventListener('pointercancel',()=>{drag=false;});
host.addEventListener('wheel',e=>{e.preventDefault();camera.position.multiplyScalar(e.deltaY>0?1.06:.94);camera.position.clampLength(280,2200);render();},{passive:false});
document.querySelectorAll('[data-type]').forEach(b=>b.onclick=()=>layout(b.dataset.type));
document.querySelector('#rotate').onclick=e=>{spinning=!spinning;e.target.textContent=spinning?'Pause rotation':'Start rotation';};
document.querySelector('#motion').onchange=e=>setMotion(e.target.checked);
document.querySelector('#backdrop').onchange=e=>backdrop(e.target.value==='light');
document.querySelector('#lighting').onchange=e=>{key.color.set(e.target.value==='warm'?0xffbc85:e.target.value==='cool'?0xb5d9ff:0xfff1e9);render();};
for(const s of COLLECTION){const option=document.createElement('option');option.value=s.key;option.textContent=s.name;document.querySelector('#style').append(option);}
document.querySelector('#style').onchange=e=>selectStyle(e.target.value).catch(e=>{document.querySelector('#status').textContent=e.message;});
window.addEventListener('resize',resize);await selectStyle('dragon');resize();
renderer.setAnimationLoop(time=>{if(spinning)for(const o of group.children)o.rotateOnWorldAxis(new THREE.Vector3(0,1,0),.008);if(!manualTime)setPreviewTime(time*.001);if(spinning||(motion&&!manualTime))render();});
window.dicePreview={renderer,scene,camera,group,models,layout,render,types,THREE,selectStyle,tick,setMotion,backdrop,floor,get style(){return style;},get metadata(){return modelInfo;},set manualTime(v){manualTime=v;}};
window.previewReady=true;
