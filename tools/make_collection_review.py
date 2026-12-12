"""Compose review artefacts from the actual exported-model renders."""
from pathlib import Path
import base64,hashlib,html,io,json,math
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
VERSION=json.loads((ROOT/'module.json').read_text())['version']
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,bold=False):return ImageFont.truetype(BOLD if bold else FONT,n)
def data_image(path):
 im=Image.open(path).convert('RGB');out=io.BytesIO();im.save(out,format='JPEG',quality=92,optimize=True)
 return 'data:image/jpeg;base64,'+base64.b64encode(out.getvalue()).decode()
def rows():return json.loads((ROOT/'docs/organic-overhaul-plan.json').read_text())['styles']

def full_path(key):return ROOT/'previews/actual'/f'{key}-full-set-v{VERSION}.png'

def build_auxiliary_sheet():
 items=rows();columns=4;width=530;tile=235;top=110
 sheet=Image.new('RGB',(columns*width,top+math.ceil(len(items)/columns)*tile+50),'#11121a');d=ImageDraw.Draw(sheet)
 d.text((24,15),"EDA’S DICE COLLECTION",font=font(36,True),fill='#f4ece6')
 d.text((26,64),f'v{VERSION} · D2 · HEADS / TAILS COIN · FATE (+ / BLANK / −) · 41 STYLES',font=font(19),fill='#cdb79a')
 for i,s in enumerate(items):
  im=Image.open(full_path(s['key'])).convert('RGB');w,h=im.size;crops=[]
  for column in [0,1,4]:
   centre=.5+(column-2)*2.45/13.3
   crops.append(im.crop((round((centre-.095)*w),round(h*.12),round((centre+.095)*w),round(h*.58))))
  trip=Image.new('RGB',(sum(c.width for c in crops),max(c.height for c in crops)),'#161720');x=0
  for c in crops:trip.paste(c,(x,0));x+=c.width
  trip.save(ROOT/'previews/actual'/(s['key']+'-auxiliary.png'))
  source_meta=json.loads(full_path(s['key']).with_suffix('.json').read_text())
  (ROOT/'previews/actual'/(s['key']+'-auxiliary.json')).write_text(json.dumps({'style':s['key'],'version':VERSION,'renderer':'Blender Cycles; crops from complete-set render','source_full_set':str(full_path(s['key']).relative_to(ROOT)),'source_hashes':{p:h for p,h in source_meta['source_hashes'].items() if Path(p).stem in ['d2','dc','df']}},indent=2)+'\n')
  trip.thumbnail((width-14,tile-36),Image.Resampling.LANCZOS);x=(i%columns)*width;y=top+(i//columns)*tile;sheet.paste(trip,(x+(width-trip.width)//2,y))
  d.text((x+12,y+tile-30),f"{s['number']:02} {s['name']}",font=font(18),fill='#eee8ed')
 d.text((24,sheet.height-34),'Actual exported models · Each added die uses its style’s current authored finish',font=font(17),fill='#b8b3bf')
 sheet.save(ROOT/'auxiliary-preview.jpg',quality=90,optimize=True)

def main():
 items=rows();columns=5;tile_w=500;tile_h=490;top=170
 sheet=Image.new('RGB',(columns*tile_w,top+math.ceil(len(items)/columns)*tile_h+80),'#11121a');d=ImageDraw.Draw(sheet)
 d.text((34,28),"EDA’S DICE COLLECTION",font=font(54,True),fill='#f4ece6')
 d.text((36,101),f'v{VERSION} · 41 styles · 10 dice per set · 410 models · Actual-model previews',font=font(27),fill='#cdb79a')
 cards=[];proofs=[]
 for i,s in enumerate(items):
  hero=ROOT/'previews/actual'/(s['key']+'-d20.png');full=full_path(s['key']);metadata=json.loads(full.with_suffix('.json').read_text())
  assert metadata['version']==VERSION and metadata['full_set']
  assert len(metadata['source_hashes'])==10
  for name,digest in metadata['source_hashes'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,(s['key'],name,'stale full-set render')
  proofs.append({'number':s['number'],'key':s['key'],'preview':str(full.relative_to(ROOT)),'source_hashes':metadata['source_hashes']})
  im=Image.open(hero).convert('RGB');w,h=im.size;im=im.crop((round(w*.12),round(h*.10),round(w*.88),round(h*.84))).resize((465,445),Image.Resampling.LANCZOS)
  x=(i%columns)*tile_w;y=top+(i//columns)*tile_h;sheet.paste(im,(x+17,y));d.text((x+14,y+448),f"{s['number']:02} {s['name']}",font=font(20),fill='#eee8ed')
  key=html.escape(s['key']);name=html.escape(s['name']);note=html.escape(s['review']);decision='Refined' if s['action']=='refine' else 'Approved model preserved'
  extra=''
  for suffix,title in [('-d20-yaw45','Another angle'),('-d20-face1','Actual natural 1 face')]:
   path=ROOT/'previews/actual'/(s['key']+suffix+'.png');meta=path.with_suffix('.json')
   if not path.exists():continue
   approved=s['key']=='cheeky' and suffix=='-d20-face1'
   if not approved:
    if not meta.exists():continue
    source=json.loads(meta.read_text()).get('source_hashes',{})
    if not source or any(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h for p,h in source.items()):continue
   extra+=f'<details><summary>{title}</summary><img style="max-width:650px;width:100%" loading="lazy" src="{data_image(path)}" alt="{title}, {name}"></details>'
  cards.append(f'<article id="set-{s["number"]}" data-search="{s["number"]} {name.lower()}"><h2>{s["number"]:02} · {name}</h2><p class="badge">{decision}</p><div class="hero"><img loading="lazy" src="{data_image(hero)}" alt="Actual {name} D20 model"><p>{note}</p></div>{extra}<p class="order">Top: D2 · Coin · D4 · D6 · Fate &nbsp; / &nbsp; Bottom: D8 · D10 · D12 · D20 · D100</p><img class="set" loading="lazy" src="{data_image(full)}" alt="All ten {name} dice"><label for="notes-{key}">My changes for No. {s["number"]}</label><textarea id="notes-{key}" data-number="{s["number"]}" data-name="{name}" placeholder="Write any changes you want for this numbered style…"></textarea></article>')
 d.text((35,sheet.height-57),'Blender Cycles renders of exported GLBs · Glass, foil and glow vary with live Foundry lighting',font=font(22),fill='#b8b3bf')
 sheet.save(ROOT/'collection-preview.png',optimize=True);sheet.save(ROOT/'collection-preview.jpg',quality=91,optimize=True)
 build_auxiliary_sheet()
 head='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Eda’s dice · 41-style review</title><style>
 body{margin:0;background:#11121a;color:#eee8ef;font:17px/1.55 system-ui,sans-serif}main{max-width:1340px;margin:auto;padding:24px}h1{font-size:42px;line-height:1.1}h2{margin-bottom:4px}p{max-width:85ch}.toolbar{position:sticky;top:0;z-index:1;background:#171924;padding:12px;display:flex;gap:10px;flex-wrap:wrap}input,button,textarea{font:inherit;border:1px solid #62616c;background:#242633;color:#fff;border-radius:6px;padding:9px}input{flex:1}button{cursor:pointer}article{padding:22px 0 34px;border-top:1px solid #55505b}.hero{display:grid;grid-template-columns:minmax(240px,470px) 1fr;align-items:center;gap:24px}.hero img{width:100%;border-radius:8px}.set{display:block;width:100%;height:auto}.badge,.order{color:#d5bf9f}.order{font-size:15px}label{display:block;margin-top:12px}textarea{box-sizing:border-box;width:100%;min-height:75px}.meta{color:#bcb9c5;font-size:15px}footer{padding:24px 0}@media(max-width:700px){.hero{display:block}h1{font-size:30px}}@media print{.toolbar,textarea,label{display:none}article{break-inside:avoid}body{background:white;color:black}}</style><main>'''
 intro=f'<h1>Eda’s Dice Collection</h1><p><b>41 styles · 10 dice per set · v{VERSION}</b></p><p>Actual exported models, reviewed for natural materials, depth, sculpted details and number contrast. Original concept numbers stay the same; 19 and 20 remain retired. Feywild Bloom stays extra 43.</p><p class="meta">These previews use Blender Cycles. Live Foundry lighting, foil, iridescence and glow can differ. The technical checks load all 410 models through Dice So Nice; they do not test a live Foundry scene or GPU shader compilation.</p><div class="toolbar"><input id="filter" aria-label="Find a style" placeholder="Find a style by name or number"><button id="save">Save my change notes</button><button onclick="window.print()">Print / save PDF</button></div>'
 script='''<footer>Both cheeky D20s: FUCK YOU is on the actual 20 face; FUCK ME is on the opposite actual 1 face.</footer></main><script>
 const cards=[...document.querySelectorAll('article')];document.querySelector('#filter').addEventListener('input',e=>{const q=e.target.value.toLowerCase().trim();cards.forEach(c=>c.hidden=q&&!c.dataset.search.includes(q))});
 document.querySelector('#save').addEventListener('click',()=>{const notes=[...document.querySelectorAll('textarea')].filter(t=>t.value.trim()).map(t=>({number:Number(t.dataset.number),style:t.dataset.name,changes:t.value.trim()}));const url=URL.createObjectURL(new Blob([JSON.stringify({collection:"Eda's Dice Collection",version:"VERSION",notes},null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='eda-dice-my-change-notes.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
 </script></html>'''.replace('VERSION',VERSION)
 (ROOT/f'eda-dice-review-v{VERSION}.html').write_text(head+intro+'\n'.join(cards)+script)
 (ROOT/'docs/render-source-proof.json').write_text(json.dumps({'version':VERSION,'styles':proofs},indent=2)+'\n')
 print('Created 41-style overview, matching added-dice overview and standalone visual review.')

if __name__=='__main__':main()
