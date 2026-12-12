"""Contact sheet of the actual added models; no concept imagery is substituted."""
from pathlib import Path
import json,math
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
styles=json.loads((ROOT/'tools/styles.json').read_text())
numbers={s['key']:s['number'] for s in json.loads((ROOT/'docs/eda-decisions-v1.3.0.json').read_text())['styles']}
columns=4;width=530;tile_height=245;top=115;rows=math.ceil(len(styles)/columns)
sheet=Image.new('RGB',(columns*width,top+rows*tile_height+55),'#11121a');draw=ImageDraw.Draw(sheet)
font=str(ROOT/'tools/fonts/DejaVuSansCondensed-Bold.ttf')
title=ImageFont.truetype(font,38);body=ImageFont.truetype(font,19);small=ImageFont.truetype(font,16)
draw.text((24,15),"EDA’S DICE COLLECTION",font=title,fill='#f6eddf')
draw.text((26,66),'v1.3.1  ·  D2  ·  HEADS / TAILS COIN  ·  FATE (+ / BLANK / −)  ·  41 STYLES',font=body,fill='#cdb79a')
for i,style in enumerate(styles):
    x=(i%columns)*width;y=top+(i//columns)*tile_height
    image=Image.open(ROOT/'previews/actual'/(style['key']+'-auxiliary.png')).convert('RGB')
    image=image.crop((0,round(image.height*.12),image.width,round(image.height*.79)))
    image.thumbnail((width-12,tile_height-32),Image.Resampling.LANCZOS)
    sheet.paste(image,(x+(width-image.width)//2,y))
    draw.text((x+12,y+tile_height-29),f"{numbers[style['key']]:02d}  {style['name']}",font=body,fill='#eee8ed')
draw.text((24,sheet.height-35),'Actual exported models · All 287 previously approved dice remain unchanged',font=small,fill='#b8b3bf')
sheet.save(ROOT/'auxiliary-preview.jpg',quality=88,optimize=True)
print('Created actual-model overview for all 41 styles.')
