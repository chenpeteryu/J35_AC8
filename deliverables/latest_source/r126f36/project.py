from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
d=Path(__file__).parent
rows=json.loads((d/'projection.json').read_text())
im=Image.new('RGB',(1200,1050),'#101e30')
draw=ImageDraw.Draw(im)
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',18)
lo=min(v[1] for _,_,p,_ in rows for v in p)
hi=max(v[2] for _,_,p,_ in rows for v in p)
print(lo,hi,max(v[1] for _,_,p,_ in rows for v in p))
for j,(f,a,p,t) in enumerate(rows):
 x=400*(j%3); y=262*(j//3)
 draw.text((x+14,y+8),f'F{f:03}   {f/60:.3f}s   {a:.3f} deg',fill='#98eee4',font=font)
 def xy(v):return (x+30+82*(v[1]-lo),y+35+82*(hi-v[2]))
 for tri in sorted(t,key=lambda tri:sum(p[i][0] for i in tri)):
  draw.polygon([xy(p[i]) for i in tri],fill='#77b0c8',outline='#386587')
im.save(d/'lid.png')
