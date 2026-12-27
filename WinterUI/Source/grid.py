"""Read Minecraft 1.21.1 geometry, or check a resource pack against the client."""
import argparse
import json
import os
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from PIL import Image

HERE = Path(__file__).resolve().parent
TEXTURES = "assets/minecraft/textures/"
PACK = HERE.parent / "Pack" / TEXTURES
GRID = HERE / "grid.json"
CONTAINERS = {
    "inventory": 46, "crafting_table": 46, "generic_54": 90, "shulker_box": 63,
    "dispenser": 45, "hopper": 41, "smoker": 39, "blast_furnace": 39, "furnace": 39,
}
SPRITES = {"widget", "hud", "recipe_book", "container/inventory", "container/furnace",
           "container/smoker", "container/blast_furnace"}


def included(name):
    p = PurePosixPath(name)
    return (name == "gui/recipe_book.png"
            or (str(p.parent) == "gui/container" and p.stem in CONTAINERS)
            or str(p.parent).removeprefix("gui/sprites/") in SPRITES
            or name.startswith("item/empty_armor_slot_"))


def spans(image):
    """Run lengths of all nontransparent pixels as [start, end) intervals."""
    data = image.getchannel("A").tobytes()
    result = []
    for y in range(image.height):
        row = data[y * image.width:(y + 1) * image.width]
        edges = [i for i, (a, b) in enumerate(zip(b"\0" + row, row + b"\0"))
                 if bool(a) != bool(b)]
        result.append([[a, b] for a, b in zip(edges[::2], edges[1::2])])
    return result


def slots(image, expected):
    """Match the vanilla dark top/left lip, light lower lip and flat grey interior."""
    pix = image.load()
    dark, grey, white = (55, 55, 55, 255), (139, 139, 139, 255), (255,) * 4
    result = []
    for y in range(image.height - 17):
        for x in range(image.width - 17):
            if (pix[x, y] != dark or pix[x + 1, y + 1] != grey or
                    pix[x + 1, y] != dark or pix[x, y + 1] != dark):
                continue
            for n in (18, 26):
                if x + n > image.width or y + n > image.height:
                    continue
                if (pix[x + n - 1, y + n - 1] == white
                        and all(pix[x + i, y] == pix[x, y + i] == dark and
                                pix[x + i, y + n - 1] == pix[x + n - 1, y + i] == white
                                for i in range(1, n - 1))
                        and all(pix[x + i, y + j] == grey
                                for j in range(1, n - 1) for i in range(1, n - 1))):
                    result.append([x, y, n])
                    break
    if len(result) != expected:
        raise ValueError(f"Expected {expected} vanilla slots, found {len(result)}")
    return result


def extract(jar, name):
    path = TEXTURES + name
    with Image.open(BytesIO(jar.read(path))) as png:
        image = png.convert("RGBA")
    n = CONTAINERS.get(PurePosixPath(name).stem) if name.startswith("gui/container/") else None
    meta = path + ".mcmeta"
    # Sparse third values describe partially translucent texels, not their colour.
    translucent = [[i, a] for i, a in enumerate(image.getchannel("A").tobytes()) if 0 < a < 255]
    return dict(w=image.width, h=image.height, spans=spans(image),
                translucent=translucent,
                slots=slots(image, n) if n else [],
                meta=json.loads(jar.read(meta)) if meta in jar.NameToInfo else None)


def verify(jar):
    errors = 0
    paths = sorted(PACK.rglob("*.png"))
    if not paths:
        raise SystemExit(f"No PNG files under {PACK}")
    for file in paths:
        name = file.relative_to(PACK).as_posix()
        if TEXTURES + name not in jar.NameToInfo:
            print(f"UNKNOWN {name}")
            errors += 1
            continue
        ref = extract(jar, name)
        with Image.open(file) as png:
            image = png.convert("RGBA")
        if image.size != (ref["w"], ref["h"]):
            print(f"SIZE {name}: {image.size} vs {(ref['w'], ref['h'])}")
            errors += 1
        elif (rows := spans(image)) != ref["spans"]:
            diff = [y for y, row in enumerate(rows) if row != ref["spans"][y]]
            print(f"MASK {name}: {len(diff)} rows differ, first at y={diff[0]}")
            errors += 1
        elif [[i, a] for i, a in enumerate(image.getchannel("A").tobytes()) if 0 < a < 255] != ref["translucent"]:
            print(f"ALPHA {name}: translucency differs")
            errors += 1
    print(f"Dimensions and exact alpha checked on {len(paths)} PNGs, {errors} errors")
    return int(bool(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    base = Path(os.environ["APPDATA"]) / "ElyPrismLauncher/libraries/net/minecraft/client/1.21.1-20240808.144430"
    with ZipFile(next(base.glob("*-extra.jar"))) as jar:
        if json.loads(jar.read("version.json"))["id"] != "1.21.1":
            raise ValueError("Wrong client version")
        if args.verify:
            return verify(jar)
        mapping = {}
        for f in sorted(jar.namelist()):
            if f.startswith(TEXTURES) and f.endswith(".png") and included(key := f[len(TEXTURES):]):
                mapping[key] = extract(jar, key)
        GRID.write_text(json.dumps(mapping, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"{len(mapping)} layouts, {sum(len(v['slots']) for v in mapping.values())} slots")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
