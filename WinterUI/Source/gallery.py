from pathlib import Path
import base64,json
from PIL import Image
src=Path(__file__).resolve().parent
ui=src.parent
pack=ui/'Pack'
grid=json.loads((src/'grid.json').read_text())
def datafile(file):
    return 'data:image/png;base64,'+base64.b64encode(file.read_bytes()).decode('ascii')
scenes=[]
for name,tex,label in [('inventory','inventory','Инвентарь'),('crafting','crafting_table','Верстак'),('furnace','furnace','Печь'),('chest','generic_54','Сундук')]:
    key='gui/container/'+tex+'.png'
    slots=grid[key]['slots']
    height=166
    if name=='chest':
        slots=[[x,y if y<71 else y-55,n] for x,y,n in slots if y<71 or y>=126]
        height=167
    path=ui/'Preview'/('sample-'+name+'.png')
    with Image.open(path) as im:
        assert im.width/176==im.height/height and im.width%176==0
    scenes.append(dict(label=label,h=height,slots=slots,raw=datafile(pack/'assets/minecraft/textures'/key),sample=datafile(path)))
template=(src/'preview.html').read_text(encoding='utf8')
out=ui/'Preview.html'
out.write_text(template.replace('__DATA__',json.dumps(dict(icon=datafile(pack/'pack.png'),scenes=scenes),ensure_ascii=False)),encoding='utf8')
print('Viewer',out.stat().st_size,'bytes', [len(s['slots']) for s in scenes])
