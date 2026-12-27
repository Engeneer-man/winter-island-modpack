"""Compile natively drawn textures, validate against local 1.21.1 and package."""
import json,os,subprocess,sys,zipfile
from pathlib import Path
from PIL import Image
here=Path(__file__).resolve().parent
ui=here.parent
pack=ui/'Pack'
for script in ('panels.mjs','widgets.mjs'):
    subprocess.run(['node',here/script],check=True)
subprocess.run([sys.executable,here/'grid.py','--verify'],check=True)
grid=json.loads((here/'grid.json').read_text(encoding="utf-8-sig"))
maps=0
slots=0
for p in (pack/'assets/minecraft/textures').rglob('*.png'):
    key=p.relative_to(pack/'assets/minecraft/textures').as_posix()
    g=grid[key]
    if g['meta']:
        assert json.loads(Path(str(p)+'.mcmeta').read_text())==g['meta'],key
    if not g['slots']:continue
    maps+=1
    with Image.open(p) as im:
        rgb=im.convert('RGB')
        coords=set()
        for x,y,n in g['slots']:
            # Test both inner bevels and the full rim, including the accent at the bottom right.
            assert (x,y) not in coords
            coords.add((x,y))
            for i in range(1,n-1):
                assert rgb.getpixel((x+i,y+1))==(33,14,23), (key,x,y,i)
                assert rgb.getpixel((x+1,y+i))==(33,14,23), (key,x,y,i)
                assert rgb.getpixel((x+i,y))!=rgb.getpixel((x+i,y+1)), (key,x,y,i)
                assert rgb.getpixel((x,y+i))!=rgb.getpixel((x+1,y+i)), (key,x,y,i)
                assert rgb.getpixel((x+n-1,y+i))==(101,41,33), (key,x,y,i)
                bottom=rgb.getpixel((x+i,y+n-1))
                assert bottom==(101,41,33) or (i==n-2 and bottom==(172,96,49)), (key,x,y,i)
        slots+=len(coords)
        if key.endswith('generic_54.png'):
            for rows in range(1,7):
                cut=17+18*rows
                joined={(x,y if y<cut else y-126+cut) for x,y in coords if y<cut or y>=126}
                rowYs=[17+18*i for i in range(rows)]+[cut+13+i for i in (0,18,36,58)]
                assert joined=={(7+18*i,y) for i in range(9) for y in rowYs}
assert (maps,slots)==(9,448)
print(f'Verified {maps} container maps, all {slots} slot boundaries and all six chest heights.')
target=ui/'Burgundy-Bronze-UI-1.21.1.zip'
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for f in sorted(pack.rglob('*')):
        if f.is_file() and f.suffix in ('.png','.mcmeta'):
            z.write(f,f.relative_to(pack).as_posix())
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    assert json.loads(z.read('pack.mcmeta'))['pack']['pack_format']==34
    assert len(set(z.namelist()))==len(z.namelist())
    for name in z.namelist():
        assert (name in ('pack.png','pack.mcmeta') or name.startswith('assets/minecraft/textures/'))
        assert z.read(name)==(pack/name).read_bytes()
    print(target.name,len(z.namelist()),'files, CRC OK')
