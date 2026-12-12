import {diceApiURL} from './paths.js';
import {MODULE_ID,SYSTEM_ID,DIE_TYPES,COLLECTION,registerDice} from './register.js';
export {MODULE_ID,SYSTEM_ID,DIE_TYPES,COLLECTION,registerDice,modelPath} from './register.js';

// Foundry does not await hook callbacks. Resolve the API while loading this
// ES module so registration finishes inside diceSoNiceReady, before DsN reads
// saved appearances and starts preloading models. Use the game origin on Forge.
let DiceSystem,dependencyError;
try{
  ({DiceSystem}=await import(diceApiURL(document.baseURI,foundry.utils.getRoute)));
}catch(error){
  dependencyError=error;
}
Hooks.once('diceSoNiceReady',dice3d=>{
  try{
    if(dependencyError)throw dependencyError;
    registerDice(dice3d,DiceSystem);
    const module=game.modules.get(MODULE_ID);
    if(module)module.api=Object.freeze({systemId:SYSTEM_ID,sets:COLLECTION.map(s=>({id:s.id,name:s.name})),dieTypes:DIE_TYPES,
      preload:(systemId=SYSTEM_ID)=>dice3d.preloadPresets(systemId)});
    console.info(`Eda's Dice Collection | ${COLLECTION.length} complete sets registered.`);
  }catch(error){
    console.error("Eda's Dice Collection | Registration failed",error);
    ui.notifications.error("Eda's Dice Collection could not load. Enable Dice So Nice 6.4.5 or later for Foundry VTT 14, then reload the world.");
  }
});
