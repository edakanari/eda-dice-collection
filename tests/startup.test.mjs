import test from 'node:test';
import assert from 'node:assert/strict';

// A cold API import must complete before the hook is registered. Foundry's
// Hooks.call does not await promises returned by callbacks.
test('cold startup registers all presets before the ready hook returns',async t=>{
  const globals=['document','foundry','Hooks','game','ui'];
  const previous=new Map(globals.map(k=>[k,globalThis[k]]));
  t.after(()=>{for(const [key,value] of previous)value===undefined?delete globalThis[key]:globalThis[key]=value;});
  const api='data:text/javascript,'+encodeURIComponent(`
    export class DiceSystem {
      constructor(id,name){this.id=id;this.name=name;}
      addSettingRange(){} addSettingBoolean(){}
      registerProcessMaterialCallback(){} registerBeforeShaderCompileCallback(){}
    }
  `);
  let ready,requestedRoute;
  globalThis.document={baseURI:'https://game.example/table/game'};
  globalThis.foundry={utils:{getRoute:path=>{requestedRoute=path;return api;}}};
  globalThis.Hooks={once:(event,callback)=>{assert.equal(event,'diceSoNiceReady');ready=callback;}};
  const record={};globalThis.game={modules:new Map([['eda-dragon-scale-dice',record]])};
  globalThis.ui={notifications:{error:message=>assert.fail(message)}};
  const systems=[],presets=[],preloaded=[];
  const dice3d={addDiceShape:()=>{},addSystem:system=>systems.push(system),addDicePreset:preset=>presets.push(preset),preloadPresets:id=>preloaded.push(id)};
  await import('../scripts/main.js?cold-start');
  assert.equal(requestedRoute,'modules/dice-so-nice/api.js');
  assert.equal(typeof ready,'function');
  assert.equal(ready(dice3d),undefined,'no asynchronous work is left in the hook');
  assert.equal(systems.length,41);
  assert.equal(new Set(systems.map(s=>s.id)).size,41);
  assert.equal(presets.length,410);
  assert.equal(record.api.sets.length,41);
  for(const system of systems)assert.equal(presets.filter(p=>p.system===system.id).length,10);
  record.api.preload('eda-honeybee');assert.deepEqual(preloaded,['eda-honeybee']);
});

test('a missing dependency produces an actionable notification at startup',async t=>{
  const globals=['document','foundry','Hooks','ui'];
  const previous=new Map(globals.map(k=>[k,globalThis[k]]));
  const oldError=console.error;
  t.after(()=>{console.error=oldError;for(const [key,value] of previous)value===undefined?delete globalThis[key]:globalThis[key]=value;});
  console.error=()=>{};
  let ready,message;
  globalThis.document={baseURI:'https://game.example/game'};
  globalThis.foundry={utils:{getRoute:()=>"data:text/javascript,throw new Error('Dependency unavailable')"}};
  globalThis.Hooks={once:(_event,callback)=>{ready=callback;}};
  globalThis.ui={notifications:{error:text=>{message=text;}}};
  await import('../scripts/main.js?missing-dependency');
  assert.equal(ready({}),undefined);
  assert.match(message,/Enable Dice So Nice 6\.4\.5 or later/);
});
