/** Authored physical surfaces for the 29 new sets. AGPL-3.0-or-later. */
export function processArtisanMaterial(style,type,material,appearance={}){
 const tag=material.name.split('__')[0];
 const contrast=appearance.systemSettings?.highContrast===true;
 if(!style.organicRevision&&!style.conceptRevision&&tag==='Eda_Glass'&&material.isMeshPhysicalMaterial){
  material.transmission=1;material.thickness=8;material.ior=1.46;
  material.attenuationDistance=500;material.envMapIntensity=.65;
 }
 if(!style.organicRevision&&!style.conceptRevision&&tag==='Eda_Opal'&&material.isMeshPhysicalMaterial){
  material.transmission=style.key==='opal'?.62:.7;material.roughness=style.key==='opal'?.12:.23;material.iridescence=1;
  if(style.key==='opal'){material.clearcoat=.82;material.clearcoatRoughness=.055;material.envMapIntensity=1.05;}
  material.iridescenceIOR=1.3;material.iridescenceThicknessRange=style.key==='opal'?[80,520]:[110,460];
 }
 if(!style.organicRevision&&!style.conceptRevision&&tag==='Eda_RainbowInk'&&material.isMeshPhysicalMaterial){
  material.metalness=1;material.roughness=style.key==='opal'?.12:.22;material.iridescence=1;
  material.iridescenceIOR=1.3;material.iridescenceThicknessRange=style.key==='opal'?[80,520]:[110,460];
 }
 if(contrast&&['Eda_Ink','Eda_RainbowInk'].includes(tag)){
  const light=['opal','twilight','cotton','runic','fracture','rosequartz','ivory','willow','roseglass','moonsteel'].includes(style.key);
  material.color.set(light?'#172031':'#f7f1dc');material.metalness=.08;material.roughness=.4;
  if(material.isMeshPhysicalMaterial)material.iridescence=0;
  material.emissive?.set('#000000');
 }
 material.customProgramCacheKey=()=>`eda-artisan-1.2.1:${style.key}:${tag}:${contrast}`;
}
