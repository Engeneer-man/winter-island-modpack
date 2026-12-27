#!/usr/bin/env python3
"""Build an auto-updating Prism import or enable updates in an existing profile."""

import argparse
import hashlib
import json
import os
import stat
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


WORKSPACE = Path(__file__).resolve().parents[1]
PACK_URL = "https://raw.githubusercontent.com/Engeneer-man/winter-island-modpack/main/modpack/pack.toml"
BOOTSTRAP_NAME = "packwiz-installer-bootstrap.jar"
BOOTSTRAP_URL = (
    "https://github.com/packwiz/packwiz-installer-bootstrap/releases/download/v0.0.3/"
    + BOOTSTRAP_NAME
)
BOOTSTRAP_HASH = "a8fbb24dc604278e97f4688e82d3d91a318b98efc08d5dbfcbcbcab6443d116c"
LICENSE_URL = "https://raw.githubusercontent.com/packwiz/packwiz-installer-bootstrap/v0.0.3/LICENSE"
LICENSE_HASH = "feb87a2e0c305de3464cc44077da5393c52d8ca6362d37427157d04ec6f4510d"
PRELAUNCH = f'"$INST_JAVA" -jar {BOOTSTRAP_NAME} -s both {PACK_URL}'
# Prism stores literal quotes in custom commands escaped in instance.cfg.
PRELAUNCH_VALUE = PRELAUNCH.replace('"', r'\"')
COMMAND_KEYS = {
    b"preloadcommand", b"prelaunchcommand", b"wrappercommand", b"postexitcommand",
}
OVERRIDE_KEYS = {b"overridecommands", b"overridelaunchcmd"}
MINECRAFT = "1.21.1"
NEOFORGE = "21.1.268"
OLD_MOD = "bellknight-0.2.0-neoforge-1.21.1.jar"
OLD_MOD_HASH = "b95e7a351a16fb56ac2deb8c04ce546c484ed6fc5947ab77b8a43df6fba535d3"
CURRENT_MOD = "bellknight-0.3.0-neoforge-1.21.1.jar"
CURRENT_MOD_HASH = "42d369e504ea86e2358d72096f2e6310ccdb3340c289925f6a5df8ad6b2cb9f6"
COMPONENTS = {"net.minecraft": MINECRAFT, "net.neoforged": NEOFORGE}


def verified_bytes(source, url, expected_hash):
    if source is None:
        request = Request(url, headers={"User-Agent": "Winter-Island-Prism-Setup"})
        with urlopen(request, timeout=30) as response:
            data = response.read(1024 * 1024)
    else:
        data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected_hash:
        raise ValueError(f"SHA-256 mismatch for {source or url}")
    return data


def is_link(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def file_exists(path):
    if not os.path.lexists(path):
        return False
    if is_link(path) or not path.is_file():
        raise ValueError(f"Expected a regular file: {path}")
    return True


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_new_file(temp_path, target):
    if os.name == "nt":
        temp_path.rename(target)
    else:
        os.link(temp_path, target)


def write_file(path, data, original=None):
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_bytes(data)
        if original is None:
            write_new_file(temporary, path)
        else:
            if not file_exists(path) or path.read_bytes() != original:
                raise ValueError(f"{path.name} changed during setup; close Prism and retry")
            temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def build_zip(output, bootstrap_path, license_path):
    if output.suffix.lower() != ".zip":
        raise ValueError("The output must have a .zip extension")
    if os.path.lexists(output):
        raise FileExistsError(f"Archive already exists: {output}")
    bootstrap = verified_bytes(bootstrap_path, BOOTSTRAP_URL, BOOTSTRAP_HASH)
    notice = verified_bytes(license_path, LICENSE_URL, LICENSE_HASH)
    instance_cfg = (
        "ConfigVersion=1.2\n"
        "InstanceType=OneSix\n"
        "name=Winter Island\n"
        "OverrideCommands=true\n"
        f"PreLaunchCommand={PRELAUNCH_VALUE}\n"
    )
    pack = {
        "formatVersion": 1,
        "components": [
            {"uid": "net.minecraft", "version": MINECRAFT, "important": True},
            {"uid": "net.neoforged", "version": NEOFORGE},
        ],
    }
    files = {
        "instance.cfg": instance_cfg,
        "mmc-pack.json": json.dumps(pack, indent=2) + "\n",
        f"minecraft/{BOOTSTRAP_NAME}": bootstrap,
        "minecraft/packwiz-installer-bootstrap-LICENSE.txt": notice,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".part", delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with ZipFile(temporary, "w") as archive:
            for name, content in files.items():
                archive.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)
        with ZipFile(temporary) as archive:
            if archive.testzip() is not None or archive.namelist() != list(files):
                raise ValueError("The Prism import ZIP did not pass verification")
        write_new_file(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Built Prism import: {output}")


def read_settings(content):
    settings = {}
    for line in content.splitlines():
        key, equals, value = line.partition(b"=")
        key = key.strip().removeprefix(b"\xef\xbb\xbf").lower()
        if equals and key in COMMAND_KEYS | OVERRIDE_KEYS:
            if key in settings:
                raise ValueError(f"Duplicate launcher setting: {key.decode()}")
            settings[key] = value.strip()
    return settings


def has_command(settings):
    return any(settings.get(key, b"") not in (b"", b'""') for key in COMMAND_KEYS)


def updated_config(content, instance):
    settings = read_settings(content)
    prelaunch = settings.get(b"prelaunchcommand", b"")
    if prelaunch not in (b"", b'""', PRELAUNCH_VALUE.encode()):
        raise ValueError("The profile already has a different pre-launch command")
    override = settings.get(b"overridecommands", settings.get(b"overridelaunchcmd", b"false"))
    if override.lower() not in (b"true", b"1"):
        if has_command({key: value for key, value in settings.items() if key != b"prelaunchcommand"}):
            raise ValueError("Enabling command overrides would activate previously inactive commands")
        # A profile-level override replaces all inherited custom commands.
        if instance.parent.name.casefold() == "instances":
            for name in ("elyprismlauncher.cfg", "prismlauncher.cfg", "multimc.cfg"):
                global_cfg = instance.parent.parent / name
                if file_exists(global_cfg) and has_command(read_settings(global_cfg.read_bytes())):
                    raise ValueError(f"The profile inherits custom commands from {name}")

    replacement = {
        b"overridecommands": b"OverrideCommands=true",
        b"prelaunchcommand": b"PreLaunchCommand=" + PRELAUNCH_VALUE.encode(),
    }
    newline = b"\r\n" if b"\r\n" in content else b"\n"
    lines = []
    for line in content.splitlines(keepends=True):
        key, equals, _ = line.partition(b"=")
        key = key.strip().removeprefix(b"\xef\xbb\xbf").lower()
        if equals and key in replacement:
            bom = b"\xef\xbb\xbf" if line.startswith(b"\xef\xbb\xbf") else b""
            lines.append(bom + replacement.pop(key) + newline)
        else:
            lines.append(line)
    result = b"".join(lines)
    if replacement:
        if result and not result.endswith((b"\n", b"\r")):
            result += newline
        result += newline.join(replacement.values()) + newline
    return result


def read_instance(instance):
    cfg = instance / "instance.cfg"
    metadata = instance / "mmc-pack.json"
    if not file_exists(cfg) or not file_exists(metadata):
        raise ValueError("Choose a Prism profile folder containing instance.cfg and mmc-pack.json")
    components = json.loads(metadata.read_text(encoding="utf-8-sig"))["components"]
    versions = {component["uid"]: component.get("version") for component in components}
    if any(versions.get(uid) != version for uid, version in COMPONENTS.items()):
        raise ValueError(f"This profile must use Minecraft {MINECRAFT} and NeoForge {NEOFORGE}")
    game_paths = [instance / name for name in ("minecraft", ".minecraft")]
    game_dirs = [path for path in game_paths if path.is_dir() and not is_link(path)]
    if len(game_dirs) != 1:
        raise ValueError("Expected one regular minecraft or .minecraft folder")
    return cfg, game_dirs[0]


def enable_updates(instance, bootstrap_path):
    cfg, game = read_instance(instance)
    orig = cfg.read_bytes()
    updated = updated_config(orig, instance)
    bootstrap = game / BOOTSTRAP_NAME
    has_bootstrap = file_exists(bootstrap)
    if has_bootstrap and file_hash(bootstrap) != BOOTSTRAP_HASH:
        raise ValueError(f"An unrecognized Packwiz bootstrap already exists: {bootstrap}")

    mods = game / "mods"
    if os.path.lexists(mods) and (is_link(mods) or not mods.is_dir()):
        raise ValueError(f"Expected a regular mods folder: {mods}")
    old_mod = mods / OLD_MOD
    old_disabled = mods / f"{OLD_MOD}.disabled"
    current_mod = mods / CURRENT_MOD
    has_old_mod = file_exists(old_mod)
    if has_old_mod:
        if file_hash(old_mod) != OLD_MOD_HASH:
            raise ValueError(f"The existing {OLD_MOD} does not match the official previous Winter Island build")
        if os.path.lexists(old_disabled):
            raise ValueError(f"An existing disabled file prevents the safe rename of {OLD_MOD}")
    if file_exists(current_mod) and file_hash(current_mod) != CURRENT_MOD_HASH:
        raise ValueError(f"The existing {CURRENT_MOD} differs from the published build")

    if not has_bootstrap:
        data = verified_bytes(bootstrap_path, BOOTSTRAP_URL, BOOTSTRAP_HASH)
        write_file(bootstrap, data)

    disabled = False
    try:
        if cfg.read_bytes() != orig:
            raise ValueError("instance.cfg changed during setup; close Prism and retry")
        if has_old_mod:
            if file_hash(old_mod) != OLD_MOD_HASH:
                raise ValueError(f"{OLD_MOD} changed during setup")
            write_new_file(old_mod, old_disabled)
            if os.name != "nt":
                old_mod.unlink()
            disabled = True
        if updated != orig:
            write_file(cfg, updated, original=orig)
    except Exception:
        if disabled:
            old_disabled.rename(old_mod)
        raise
    if disabled:
        print(f"Disabled the previous Winter Island mod: {OLD_MOD}")
    print(f"Enabled Packwiz pre-launch updates in {instance}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="Build a new importable Prism ZIP")
    build.add_argument("--output", type=Path, default=WORKSPACE / "dist" / "Winter-Island-Prism-AutoUpdate.zip")
    build.add_argument("--bootstrap", type=Path, help="Reuse a local copy of the exact official bootstrap")
    build.add_argument("--license", type=Path, help="Reuse a local copy of the official upstream license")
    enable = commands.add_parser("enable", help="Prepare a single existing Prism profile with the launcher closed")
    enable.add_argument("--instance", type=Path, required=True, help="Prism profile folder containing instance.cfg")
    enable.add_argument("--bootstrap", type=Path, help="Reuse a local copy of the exact official bootstrap")
    options = parser.parse_args()
    try:
        if options.command == "build":
            build_zip(options.output.absolute(), options.bootstrap, options.license)
        else:
            enable_updates(options.instance.resolve(), options.bootstrap)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Prism setup failed: {error}\n")


if __name__ == "__main__":
    main()
