"""Read local GUI and item atlases for the stand-alone design proof. No assets are added to the pack."""
from pathlib import Path
from io import BytesIO
from PIL import Image
from zipfile import ZipFile
import os,json,subprocess
from base64 import b64encode
src=Path(__file__).resolve().parent
game=Path(os.environ["APPDATA"])/'ElyPrismLauncher'
bundle={}
def atlas(name,raw):
    with Image.open(BytesIO(raw)) as im:
        bundle[name]=dict(w=im.width,h=im.height,bytes=b64encode(im.convert("RGBA").tobytes()).decode("ascii"))
for path in (src.parent/"Pack/assets/minecraft/textures/gui").rglob("*.png"):
    atlas(path.relative_to(src.parent/"Pack/assets/minecraft/textures/gui").as_posix()[:-4],path.read_bytes())
capture=src.parents[1]/'.work/uicheck/isolated/inventory.png'
if capture.is_file():
    # Read only the live-rendered model viewport and gear layers, never the old decorations.
    with Image.open(capture) as src_image:
        if src_image.size==(1440,960):
            texels=src_image.load()
            def read_zone(x,y,w,h,scale):
                return dict(w=w*scale,h=h*scale,bytes=b64encode(b''.join(
                    bytes(texels[280+x*5+i*5//scale,65+y*5+j*5//scale])
                    for j in range(h*scale) for i in range(w*scale))).decode('ascii'))
            bundle['player']=read_zone(26,8,49,70,5)
            for i in range(4):bundle['gear'+str(i)]=read_zone(8,8+18*i,16,16,1)
            original=capture.parent/'resourcepacks/WinterIsland-UI-v0.1.zip'
            with ZipFile(original if original.is_file() else src.parent/'Burgundy-Bronze-UI-1.21.1.zip') as h:
                atlas('equipmentBase',h.read('assets/minecraft/textures/gui/container/inventory.png'))
with ZipFile(next((game/'libraries/net/minecraft/client/1.21.1-20240808.144430').glob('*-extra.jar'))) as jar:
    for font in json.loads(jar.read('assets/minecraft/font/include/default.json'))['providers']:
        if font.get('type')=='bitmap' and font['ascent']==7:
            file=font['file'].split(':')[1]
            atlas(file,jar.read('assets/minecraft/textures/'+file))
            bundle[file]['chars']=font['chars']
    for item in """iron_axe iron_pickaxe iron_shovel iron_ingot torch lantern coal stick bread spruce_sapling
                sweet_berries compass_16 clock_00 golden_helmet gold_ingot raw_gold iron_nugget emerald leather
                shears book spyglass salmon apple campfire redstone copper_ingot string feather snowball
                fishing_rod crossbow_standby golden_carrot wheat beetroot cooked_salmon rabbit_stew carrot
                honey_bottle flint_and_steel bell chain amethyst_shard minecart baked_potato red_candle spruce_boat""".split():
        for group in ('item','block'):
            path=f'assets/minecraft/textures/{group}/{item}.png'
            if path in jar.NameToInfo:
                atlas(item,jar.read(path))
                break
        else: raise KeyError(item)
subprocess.run(['node',src/'samples.mjs'],input=json.dumps(bundle,ensure_ascii=True).encode('ascii'),check=True)
