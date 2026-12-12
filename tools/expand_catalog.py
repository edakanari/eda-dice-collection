"""The approved 29 additional styles: 15 photo looks and two per new family."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
existing=json.loads((ROOT/'tools/styles.json').read_text());styles=existing[:13];extras=[s for s in existing[13:] if s['key']=='cheeky']
rows=[
('opal','Rainbow Opalite','opal','#d7d9e5','#f5f0e2','#a8dbf1','Lustrous translucent opalite with broad pastel rainbow colour, a glossy pearl clearcoat and mirrored rainbow numerals.'),
('icefoil','Arctic Confetti','foil','#dceaf0','#b7e8f3','#439ec9','Clear ice-blue resin with silver, pink and violet foil inclusions.'),
('twilight','Twilight Crystal','glitter','#d0d9eb','#a8cce9','#b39bd9','Transparent aqua and lilac crystal with fine silver glitter and subtle numbers.'),
('cotton','Cotton Candy Clouds','cloud','#ec8fae','#a1e4f4','#cbb0e8','Swirled cyan, lilac and pearl clouds with rose-pink numbers.'),
('gear-gold','Clockwork — Antique Gold','gear','#e7c069','#6b4d28','#3b3026','Raised cogwork and rivets in antique gold over dark recessed metal.'),
('gear-blood','Clockwork — Silver and Crimson','gear','#e1e5ed','#737984','#b51f3c','Silver cogwork with scattered crimson enamel over blackened metal.'),
('gear-black','Clockwork — Black and Gold','gear','#efc73d','#292833','#111219','Blackened steel cogs, gold numerals and fine mechanical relief.'),
('gear-prism','Clockwork — Violet Prism','gear','#93d9ef','#785895','#344a81','Violet and teal spectral metal with raised cogwork.'),
('hollow-gold','Openwork — Antique Gold','hollow','#dfbf78','#ba8b44','#514229','A genuinely hollow gold framework with cogs, open faces and raised numbers.'),
('hollow-copper','Openwork — Rose Copper','hollow','#edb296','#b66d54','#4d3338','A hollow rose-copper cage with cog rings and fine metal spokes.'),
('astral','Astral Reverie','astral','#48d6e9','#754495','#2b3978','Purple cosmic resin, warm foil, moons and turquoise numerals.'),
('runic','Runes of Opal','runic','#b97c4b','#dff0f7','#9dcde8','Long crystal dice with opalite sheen, copper runic rings and a compass on 20.'),
('fracture','Shattered Moonsteel','fracture','#b7d8e5','#a8afb9','#292d37','Brushed silver plates split by irregular iridescent seams.'),
('cathedral','Midnight Cathedral','cathedral','#eee1f5','#382052','#187c8c','Deep violet and teal Gothic glass, pointed lancet windows, sculpted dark lead tracery, quatrefoils and pale silver numerals.'),
('mosaic','Aurora Mosaic','mosaic','#dce2f4','#894fae','#27a1be','Angular cyan, violet and magenta glass panes divided by fine dark leading.'),
('rosequartz','Rose Quartz Geode','quartz','#cfab73','#edbecb','#a466a2','Veined rose quartz with a halo of tiny faceted crystals and pale gold numbers.'),
('malachite','Malachite Crown','malachite','#e6c36b','#147657','#073c31','Deep green banded stone with polished golden numerals and fine edge inlay.'),
('elderwood','Elderwood Carving','wood','#ead1a2','#80523c','#38271f','Warm carved walnut grain, knot rings and cream numerals.'),
('ivory','Ivory Relic','bone','#58402e','#e6d5b4','#b6a383','Aged ivory, fine pores and hairline fissures with sepia numbers and relic marks.'),
('willow','Willow Porcelain','porcelain','#254c8b','#f4f4ec','#aec4df','White glazed porcelain painted with blue botanical sprigs and a fine gold rim.'),
('nocturne','Nocturne Porcelain','porcelain','#e2c580','#132642','#405075','Midnight-blue ceramic, pale painted flowers and antique-gold numerals.'),
('roseglass','Rose Reliquary','rose','#d7a1b6','#f7dce6','#eed0df','Clear blush glass around a sculpted rose, stem and tiny leaves.'),
('terrarium','Enchanted Terrarium','terrarium','#e6d69d','#d0eadf','#80baac','Clear forest glass enclosing moss, little mushrooms and amber spores.'),
('stormglass','Stormglass','storm','#d7f4ff','#55528d','#213e79','Blue-violet glass containing branching luminous lightning.'),
('obsidian','Molten Obsidian','lava','#ffd0a0','#252129','#0d101a','Black volcanic stone with vivid orange molten fractures and ember numerals.'),
('velvet','Velvet Amethyst','velvet','#e2bf73','#744b90','#382b54','Soft matte purple with a velvet sheen and restrained gold typography.'),
('moonsteel','Brushed Moonsteel','steel','#202835','#d5dce4','#8794a5','Clean brushed metal with blackened numerals and smoothly bevelled edges.'),
('moonfire','Moonfire Runes','luminous','#9cefff','#122737','#255167','Dark blue stone with cyan luminous glyphs, crescent marks and glowing edge inlay.'),
('spelllight','Violet Spelllight','luminous','#ffb5eb','#30203f','#5a2e69','Dark violet with magenta arcane geometry and softly luminous numbers.')]
for key,name,design,ink,a,b,description in rows:
 styles.append(dict(key=key,id='eda-'+key,name=name,family='artisan',design=design,ink=ink,bodyA=a,bodyB=b,description=description,source='reference' if len(styles)<28 else 'expansion'))
styles.extend(extras)
(ROOT/'tools/styles.json').write_text(json.dumps(styles,indent=2)+'\n')
(ROOT/'scripts/catalog.js').write_text('export const COLLECTION = Object.freeze('+json.dumps(styles,indent=2)+');\n')
for filename in ['module.json','package.json']:
 p=ROOT/filename;doc=json.loads(p.read_text());doc['version']='1.2.4'
 if filename=='module.json':doc['description']='43 complete custom dice styles: dragon scales, resin, opalite, clockwork, stained glass, stone, porcelain, miniature inclusions and luminous designs.'
 p.write_text(json.dumps(doc,indent=2)+'\n')
print('Catalog:',len(styles),'styles;',len(styles)*7,'models.')
