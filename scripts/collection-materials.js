/** Physical resin, animated core glitter and holographic foil. AGPL-3.0-or-later. */
const PREVIEW_TIME={value:0};
export function setPreviewTime(seconds){PREVIEW_TIME.value=seconds;}
export function linearColour(hex){
  return [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255).map(v=>v<=.04045?v/12.92:Math.pow((v+.055)/1.055,2.4));
}
const tagOf=material=>material.name.split('__')[0];
export function processCrystalMaterial(style,type,material,appearance={}){
  const tag=tagOf(material);
  material.userData.edaStyle=style.key;
  material.userData.edaMotion=appearance.systemSettings?.coreMotion===false?0:1;
  material.userData.edaCoin=['d2','dc'].includes(type);
  if(style.organicRevision&&tag==='Eda_ResinShell'){
    material.envMapIntensity=1;
    material.customProgramCacheKey=()=>`eda-organic:${style.key}:${tag}`;return;
  }
  if(style.conceptRevision&&tag==='Eda_ResinShell'){
    material.roughness=.10;material.envMapIntensity=.65;
    if(material.isMeshPhysicalMaterial){material.transmission=.94;material.thickness=2;material.ior=1.25;material.specularIntensity=.20;material.clearcoat=.12;material.clearcoatRoughness=.09;material.attenuationDistance=900;}
    material.customProgramCacheKey=()=>`eda-refined:${style.key}:${tag}`;return;
  }
  if(tag==='Eda_ResinShell'){
    material.color.set('#ffffff');material.metalness=0;material.roughness=.08;material.envMapIntensity=.25;
    if(material.isMeshPhysicalMaterial){material.transmission=1;material.thickness=12;material.ior=1.48;material.specularIntensity=.25;material.clearcoat=.08;material.clearcoatRoughness=.08;material.attenuationDistance=350;material.attenuationColor.set('#f7fbff');}
  }else if(tag==='Eda_Core'){
    material.color.set('#ffffff');material.metalness=.08;material.roughness=.32;material.envMapIntensity=.8;
    if(material.isMeshPhysicalMaterial)material.clearcoat=.05;
    if(style.design==='fairy-bloom'){material.metalness=0;material.roughness=.28;if(material.isMeshPhysicalMaterial)material.transmission=.35;}
  }else if(tag==='Eda_CoreGlitter'){
    material.color.set('#ffffff');material.metalness=.88;material.roughness=.15;
  }else if(tag==='Eda_HoloFoil'){
    material.metalness=.85;material.roughness=.15;
    if(material.isMeshPhysicalMaterial){material.iridescence=1;material.iridescenceIOR=1.3;material.iridescenceThicknessRange=[100,390];}
  }else if(tag==='Eda_Ink'||tag==='Eda_Emblem'){
    if(material.isMeshPhysicalMaterial){material.clearcoat=.02;material.specularIntensity=.1;}
    material.roughness=.32;
  }
  material.customProgramCacheKey=()=>`eda-collection-1.5.0:${style.key}:${tag}:${material.userData.edaCoin?'coin':'solid'}`;
}
export function compileCrystalMaterial(style,shader,material){
  const tag=tagOf(material);
  if((style.conceptRevision||style.organicRevision)&&['Eda_ResinShell','Eda_Core'].includes(tag))return;
  if(!['Eda_ResinShell','Eda_Core','Eda_CoreGlitter','Eda_HoloFoil'].includes(tag))return;
  shader.uniforms.edaTime=globalThis.game?.dice3d?.uniforms?.time??PREVIEW_TIME;
  shader.uniforms.edaMotion={value:material.userData.edaMotion??1};
  shader.uniforms.edaA={value:linearColour(tag==='Eda_ResinShell'?style.bodyA:style.coreA??style.bodyA)};
  shader.uniforms.edaB={value:linearColour(tag==='Eda_ResinShell'?style.bodyB:style.coreB??style.bodyB)};
  const declaration=`varying vec3 vEdaLocal;\nuniform float edaTime;\nuniform float edaMotion;\n`;
  shader.vertexShader=declaration+shader.vertexShader;
  let begin='#include <begin_vertex>\nvEdaLocal=position*0.01;';
  if(tag==='Eda_CoreGlitter'){
    const coin=material.userData.edaCoin;
    const rotation=(c,s)=>coin?`mat3(${c},${s},0.,-${s},${c},0.,0.,0.,1.)`:`mat3(${c},0.,${s},0.,1.,0.,-${s},0.,${c})`;
    const rot=`float edaAngle=edaTime*0.24*edaMotion;float edaC=cos(edaAngle);float edaS=sin(edaAngle);mat3 edaRotation=${rotation('edaC','edaS')};`;
    begin=`#include <begin_vertex>\n${rot}\ntransformed=edaRotation*transformed;vEdaLocal=transformed*0.01;`;
    shader.vertexShader=shader.vertexShader.replace('#include <beginnormal_vertex>',`#include <beginnormal_vertex>\nfloat edaNA=edaTime*0.24*edaMotion;objectNormal=${rotation('cos(edaNA)','sin(edaNA)')}*objectNormal;`);
  }
  shader.vertexShader=shader.vertexShader.replace('#include <begin_vertex>',begin);
  shader.fragmentShader=declaration+'uniform vec3 edaA;\nuniform vec3 edaB;\n'+shader.fragmentShader;
  let finish='';
  if(tag==='Eda_ResinShell'&&style.design!=='fairy-bloom')finish=`float edaBlend=${style.key==='emberfrost'?'smoothstep(-.18,.18,-vEdaLocal.z)':'smoothstep(-.55,.55,vEdaLocal.x)'};diffuseColor.rgb*=mix(edaA,edaB,edaBlend);`;
  else if(tag==='Eda_Core'&&style.design!=='fairy-bloom')finish=`float edaCloud=.5+.5*sin(vEdaLocal.x*15.+sin(vEdaLocal.y*12.)+cos(vEdaLocal.z*11.));vec3 edaCloudColour=mix(edaA,edaB,edaCloud*.72);diffuseColor.rgb*=edaCloudColour;`;
  else if(tag==='Eda_CoreGlitter')finish=`float edaGlint=pow(clamp(dot(normal,normalize(vViewPosition)),0.,1.),9.);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(1.),edaGlint*.6);`;
  else if(tag==='Eda_HoloFoil')finish=`float edaFacing=clamp(dot(normal,normalize(vViewPosition)),0.,1.);vec3 edaFoil=mix(vec3(.14,.85,1.),vec3(.95,.13,.65),smoothstep(.1,.9,edaFacing));diffuseColor.rgb*=mix(vec3(1.),edaFoil,.38);`;
  shader.fragmentShader=shader.fragmentShader.replace('#include <lights_physical_fragment>',`${finish}\n#include <lights_physical_fragment>`);
}
