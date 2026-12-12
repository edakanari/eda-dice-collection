import {processMaterial,beforeShaderCompile} from './materials.js';
import {processCrystalMaterial,compileCrystalMaterial} from './collection-materials.js';
import {COLLECTION} from './catalog.js';
import {processArtisanMaterial} from './artisan-materials.js';
import {CRYSTAL_SHAPES} from './crystal-shapes.js';

// Stable IDs and original model paths preserve existing dragon-dice selections.
export const MODULE_ID='eda-dragon-scale-dice';
export const SYSTEM_ID='eda-dragon-scale';
export const DIE_TYPES=Object.freeze(['d2','dc','d4','d6','df','d8','d10','d12','d20','d100']);
export {COLLECTION};
export function modelPath(style,type){return `models/${style.family==='dragon'?'':style.key+'/'}${type}.glb`;}
export function shapeFor(style,type){return style.key==='runic'&&['d4','d6','df','d8','d10','d100'].includes(type)?`eda.crystal.${type==='d100'?'d10':type==='df'?'d6':type}`:null;}
export function registerDice(dice3d,DiceSystem){
  const systems=[];
  for(const shape of CRYSTAL_SHAPES)dice3d.addDiceShape(shape);
  for(const style of COLLECTION){
    const system=new DiceSystem(style.id,`Eda — ${style.name}`,'default',"Eda's Dice Collection");
    if(style.family==='dragon'){
      system.addSettingRange({id:'colourShift',name:'Angle-dependent colour shift',defaultValue:1,min:0,max:1,step:.05});
      system.registerProcessMaterialCallback(processMaterial);
      system.registerBeforeShaderCompileCallback(beforeShaderCompile);
    }else if(style.family==='artisan'){
      system.addSettingBoolean({id:'highContrast',name:'High-contrast numbers',defaultValue:false});
      system.registerProcessMaterialCallback((type,material,appearance)=>processArtisanMaterial(style,type,material,appearance));
    }else{
      if(style.family==='core')system.addSettingBoolean({id:'coreMotion',name:'Moving core glitter',defaultValue:true});
      system.registerProcessMaterialCallback((type,material,appearance)=>processCrystalMaterial(style,type,material,appearance));
      system.registerBeforeShaderCompileCallback((shader,material)=>compileCrystalMaterial(style,shader,material));
    }
    dice3d.addSystem(system);
    for(const type of DIE_TYPES)dice3d.addDicePreset({type,system:style.id,modelFile:`modules/${MODULE_ID}/${modelPath(style,type)}`},shapeFor(style,type));
    systems.push(system);
  }
  return systems;
}
