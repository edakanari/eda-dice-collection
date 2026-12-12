"""Compose the collection contact sheet from actual production-model renders."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
ROOT=Path(__file__).resolve().parents[1]
styles=json.loads((ROOT/'tools/styles.json').read_text());out=Image.new('RGB',(2560,2700),'#101119');d=ImageDraw.Draw(out)
regular='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
f=lambda n:ImageFont.truetype(regular,n);b=lambda n:ImageFont.truetype(bold,n)
d.text((70,55),"EDA'S DICE COLLECTION",font=b(58),fill='#f4e9eb');d.text((74,141),'13 selectable styles  ·  7 dice per set  ·  Foundry VTT 14 / Dice So Nice! 6.4.5',font=f(27),fill='#c3b6c8')
for i,s in enumerate(styles):
    x=40+(i%4)*630;y=230+(i//4)*590
    im=Image.open(ROOT/'previews'/f"{s['key']}-d20.png").convert('RGB').crop((145,165,755,775)).resize((550,550),Image.Resampling.LANCZOS);out.paste(im,(x+25,y))
    d.text((x+25,y+543),s['name'].replace('Midnight Galaxy — Cheeky D20','Midnight Galaxy · Cheeky'),font=f(25),fill='#eadce5')
x=735;y=2075
d.text((x,y),'EVERY STYLE IS A COMPLETE SET',font=b(30),fill='#d8ae92');d.text((x,y+62),'D4  ·  D6  ·  D8  ·  D10  ·  D12  ·  D20  ·  D100',font=f(29),fill='#eee4ec')
for j,line in enumerate(['Crescent, bee, crab and sun/pentagram symbols each mean 20.','Core glitter can move or remain still. Dragon scales and foil shift with the light.','These images show the production 3D models and material shaders.']):d.text((x,y+137+j*53),line,font=f(24),fill='#bcb0c5')
d.text((70,2630),'91 original models · Includes the source, artwork and interactive viewer · Digital interpretations of Eda’s references',font=f(24),fill='#9d91a8')
out.save(ROOT/'previews/eda-dice-collection-overview.png')
print('Overview composed from 13 rendered production models.')
