#!/usr/bin/env python3
"""Snapshot the ElyPrism Minecraft profile as a Packwiz pack and a binary lock."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tomllib
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "modpack"
DATA_DIRS = (
    "config", "coremods", "datapacks", "defaultconfigs", "kubejs",
    "moonlight-global-datapacks", "schematics", "texturepacks",
)
BINARY_DIRS = ("mods", "resourcepacks", "shaderpacks")
BINARY_SUFFIXES = {".jar", ".zip"}
SKIP = {
    ".archive-unpack", ".git", ".index", ".mixin.out", ".qwen", "accounts.json",
    "backups", "cache", "command_history.txt", "crash-reports", "logs",
    "servers.dat", "temp", "tmp", "usercache.json", "usernamecache.json",
}
WORLD_PATHS = {
    "dim-1", "dim1", "dimensions", "level.dat", "level.dat_new", "level.dat_old",
    "playerdata", "poi", "region", "saves", "session.lock", "world",
    "world_nether", "world_the_end",
}
SKIP_PATHS = {
    "config/ars_nouveau/search_index",
    "config/jei/server/world",
    "config/jei/world",
    "config/sodium-fingerprint.json",
    "config/worldedit/sessions",
}
LOCAL_SOURCES = {
    "mods/bellknight-0.1.0-neoforge-1.21.1.jar":
        "BellKnight/TestCharacter/dist/bellknight-0.1.0-neoforge-1.21.1.jar",
    "mods/bellknight-0.2.0-neoforge-1.21.1.jar":
        "BellKnight/TestCharacter/dist/bellknight-0.2.0-neoforge-1.21.1.jar",
    "mods/bellknight-0.3.0-neoforge-1.21.1.jar":
        "BellKnight/TestCharacter/dist/bellknight-0.3.0-neoforge-1.21.1.jar",
    "resourcepacks/Burgundy-Bronze-UI-1.21.1.zip":
        "WinterUI/Burgundy-Bronze-UI-1.21.1.zip",
}
RELEASE_BASE = "https://github.com/Engeneer-man/winter-island-modpack/releases/download"
BELL_KNIGHT_RELEASES = {
    "0.2.0": "cb975bdc2fdabbbd0e58dda2cde7552abedb9ceff4caff969e48c9ca980a4f3e509d5aa541dd7d7a2540881d74804da60c0688f0d1ad6be846eaed756d2a2c32",
    "0.3.0": "56e4def860803a6ae3da52bcdc193650ef0bdb67f7f32d3dda920fa80d8955887621925a409757d0b459ae150b77cab3fadc871576b35dfa040917066755343b",
}
# Official Modrinth archives whose bytes were verified against the installed copies.
PINNED_DOWNLOADS = {
    "resourcepacks/FreshAnimations_v1.11.3_1.20+.zip": (
        "Fresh Animations (1.20+)", "1.11.3", "50dA9Sha", "Mhvuk1Hn",
        "FreshAnimations_v1.11.3_1.20%2B.zip",
        "caf0f158dca509c5182156e2dfa8e959e302548062942982e1a4ba8b0f4813c3553c91ffcc8eda4dd2169db67ddc053a04237aeb1c4265de3fe0a3ca0d5fa23a",
    ),
    "shaderpacks/ComplementaryReimagined_r5.10.1.zip": (
        "Complementary Shaders - Reimagined", "r5.10.1", "HVnmMxH1", "fokAwHpM",
        "ComplementaryReimagined_r5.10.1.zip",
        "0dd864b05e7682b7321111ffce667b7599bf61f8e99a53790a5fd6911cd16809e4b8f381b5d6b316e930e14eafafe1eb8b6e69a99c51459f931078edb224321e",
    ),
}


def quote(value):
    return json.dumps(value, ensure_ascii=False)


def digest(path, algorithm="sha256"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def is_link(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    attributes = getattr(info, "st_file_attributes", 0)
    return stat.S_ISLNK(info.st_mode) or bool(attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def valid_pack_path(relative):
    if not relative or re.search(r'[\\:*?"<>|\x00-\x1f]', relative):
        return False
    parts = relative.casefold().split("/")
    return all(
        part not in {"", ".", ".."} | WORLD_PATHS
        and not part.endswith((".", " ", ".mca", ".mcr"))
        for part in parts
    )


def public_file(path):
    name = path.name.casefold()
    return (
        not is_link(path)
        and valid_pack_path(path.name)
        and name not in SKIP
        and not name.endswith((".log", ".lock", ".tmp"))
        and not (
            path.is_dir()
            and any(child.name.casefold() in {"level.dat", "level.dat_old"}
                    for child in path.iterdir())
        )
    )


def iter_files(directory, game):
    if directory.is_dir() and public_file(directory):
        for path in sorted(directory.iterdir()):
            if public_file(path) and path.relative_to(game).as_posix().lower() not in SKIP_PATHS:
                if path.is_dir():
                    yield from iter_files(path, game)
                elif path.is_file():
                    yield path


def read_metadata(directory):
    result = {}
    if is_link(directory) or is_link(directory.parent):
        raise ValueError(f"Metadata directory cannot be a link: {directory}")
    for path in sorted(directory.glob("*.pw.toml")):
        if not public_file(path):
            continue
        entry = tomllib.loads(path.read_text(encoding="utf-8-sig"))
        filename = entry["filename"]
        if "/" in filename or not valid_pack_path(filename):
            raise ValueError(f"Invalid target filename in {path.name}")
        if filename in result:
            raise ValueError(f"Duplicate launcher metadata for {directory.name}/{filename}")
        result[filename] = (path.name, entry)
    return result


def source_metadata(entry, path):
    download = entry["download"]
    algorithm = download["hash-format"]
    if digest(path, algorithm) != download["hash"].lower():
        raise ValueError(f"Launcher metadata hash mismatch: {path.parent.name}/{path.name}")

    update = entry.get("update", {})
    mode = download.get("mode", "url")
    if mode == "url":
        url = urlsplit(download["url"])
        if url.scheme != "https" or url.query or url.fragment:
            raise ValueError(f"Review download URL: {path.parent.name}/{path.name}")
        if url.netloc == "github.com" and re.fullmatch(r"/[^/]+/[^/]+/releases/download/[^/]+/[^/]+", url.path):
            return {"provider": "github", "url": download["url"]}
        if url.netloc != "cdn.modrinth.com" or not re.fullmatch(r"/data/[^/]+/versions/[^/]+/[^/]+", url.path):
            raise ValueError(f"Use a pinned Modrinth CDN or GitHub Releases URL for {path.name}")
        if "modrinth" in update:
            ids = update["modrinth"]
            return {"provider": "modrinth", "project": ids["mod-id"],
                    "version": ids["version"], "url": download["url"]}
        return {"provider": "direct", "url": download["url"]}
    if mode == "metadata:curseforge":
        ids = update["curseforge"]
        if any(type(ids[key]) is not int or ids[key] <= 0 for key in ("project-id", "file-id")):
            raise ValueError(f"Invalid CurseForge project or file ID for {path.name}")
        return {"provider": "curseforge", "project": ids["project-id"],
                "file": ids["file-id"]}
    raise ValueError(f"Unsupported download mode: {path.parent.name}/{path.name}")


def packwiz_metadata(entry, source):
    download = entry["download"]
    lines = [
        f'name = {quote(entry["name"])}',
        f'filename = {quote(entry["filename"])}',
        f'side = {quote(entry.get("side", "both"))}',
        "",
        "[download]",
        f'hash-format = {quote(download["hash-format"])}',
        f'hash = {quote(download["hash"])}',
    ]
    if source["provider"] == "curseforge":
        lines += ['mode = "metadata:curseforge"', "", "[update.curseforge]",
                  f'project-id = {source["project"]}', f'file-id = {source["file"]}']
    else:
        lines += [f'url = {quote(source["url"])}']
    if source["provider"] == "modrinth":
        lines += ["", "[update.modrinth]", f'mod-id = {quote(source["project"])}',
                  f'version = {quote(source["version"])}']
    return ("\n".join(lines) + "\n").encode()


def pinned_metadata(relative, filename):
    name, version, project, version_id, url_file, sha512 = PINNED_DOWNLOADS[relative]
    return f"{project}-{version_id}.pw.toml", {
        "filename": filename,
        "name": name,
        "side": "client",
        "x-prismlauncher-version-number": version,
        "download": {
            "mode": "url",
            "url": f"https://cdn.modrinth.com/data/{project}/versions/{version_id}/{url_file}",
            "hash-format": "sha512",
            "hash": sha512,
        },
        "update": {"modrinth": {"mod-id": project, "version": version_id}},
    }


def bell_knight_metadata(filename, version, sha512):
    return "bellknight.pw.toml", {
        "filename": filename,
        "name": "Bell Knight",
        "side": "both",
        "x-prismlauncher-version-number": version,
        "download": {
            "url": f"{RELEASE_BASE}/v{version}/{filename}",
            "hash-format": "sha512",
            "hash": sha512,
        },
    }


def build_snapshot(instance, custom_metadata):
    components = json.loads((instance / "mmc-pack.json").read_text(encoding="utf-8"))
    versions = {component["uid"]: component["version"]
                for component in components["components"]}
    minecraft, neoforge = versions["net.minecraft"], versions["net.neoforged"]
    game = instance / "minecraft"
    if not game.is_dir():
        game = instance / ".minecraft"
    if is_link(game) or not (game / "mods").is_dir():
        raise ValueError("No local Minecraft mods directory found")

    result = {}
    metadata_paths = set()
    binaries = []
    for folder in DATA_DIRS:
        for path in iter_files(game / folder, game):
            relative = path.relative_to(game).as_posix()
            if path.suffix.lower() not in BINARY_SUFFIXES:
                result[relative] = path.read_bytes()

    options = game / "options.txt"
    if options.is_file() and public_file(options):
        settings = options.read_text(encoding="utf-8")
        # Clear server history and machine-specific audio device names.
        lines = []
        for line in settings.splitlines():
            name, _, _ = line.partition(":")
            lines.append(f"{name}:" if name in {"lastServer", "soundDevice"} else line)
        result["options.txt"] = ("\n".join(lines) + "\n").encode()
    icon = game / "icon.png"
    if icon.is_file() and public_file(icon):
        result["icon.png"] = icon.read_bytes()
    kubejs_dev = game / "local/kubejs/dev.json"
    if kubejs_dev.is_file() and public_file(kubejs_dev):
        result[kubejs_dev.relative_to(game).as_posix()] = kubejs_dev.read_bytes()

    for folder in BINARY_DIRS:
        directory = game / folder
        metadata = read_metadata(directory / ".index")
        metadata.update(read_metadata(custom_metadata / folder))
        for path in iter_files(directory, game):
            relative = path.relative_to(game).as_posix()
            filename = path.name.removesuffix(".disabled")
            enabled = filename == path.name
            if Path(filename).suffix.lower() not in BINARY_SUFFIXES:
                if folder != "mods":
                    result[relative] = path.read_bytes()
                continue
            sha256 = digest(path)
            source = {"provider": "manual"}
            artifact = {"path": relative, "enabled": enabled, "sha256": sha256}
            match = metadata.get(filename) if path.parent == directory else None
            if match is None and relative in PINNED_DOWNLOADS:
                match = pinned_metadata(relative, filename)
            if match is None and folder == "mods" and path.parent == directory:
                release = re.fullmatch(r"bellknight-([\d.]+)-neoforge-1\.21\.1\.jar", filename)
                if release and release[1] in BELL_KNIGHT_RELEASES:
                    match = bell_knight_metadata(filename, release[1], BELL_KNIGHT_RELEASES[release[1]])
            if match:
                metafile, entry = match
                source = source_metadata(entry, path)
                artifact["name"] = entry["name"]
                artifact["version"] = str(entry.get("x-prismlauncher-version-number", ""))
                if enabled:
                    target = f"{folder}/{metafile}"
                    if target in result:
                        raise ValueError(f"Multiple enabled files use {target}")
                    metadata_paths.add(target)
                    result[target] = packwiz_metadata(entry, source)
            elif folder == "mods" and enabled:
                raise ValueError(
                    f"Missing download metadata for enabled mod {relative}. "
                    "Install the exact file through Prism or supply its pinned .pw.toml "
                    "under tools/packwiz-pins/mods (or --metadata <directory>)."
                )
            local = LOCAL_SOURCES.get(relative.removesuffix(".disabled"))
            if local:
                candidate = ROOT / local
                if source["provider"] == "manual":
                    source["provider"] = "local"
                if candidate.is_file() and digest(candidate) == sha256:
                    source["path"] = local
                    if folder == "resourcepacks":
                        result[relative] = path.read_bytes()
            artifact["source"] = source
            binaries.append(artifact)

    lock = {"minecraft": minecraft, "neoforge": neoforge, "files": binaries}
    result["files.lock.json"] = (json.dumps(lock, ensure_ascii=False, indent=2) + "\n").encode()
    result[".packwizignore"] = b"files.lock.json\n"
    sections = ['hash-format = "sha256"']
    for relative, content in sorted(result.items()):
        if relative in {".packwizignore", "files.lock.json"}:
            continue
        lines = ["[[files]]", f"file = {quote(relative)}",
                 f'hash = "{hashlib.sha256(content).hexdigest()}"']
        if relative in metadata_paths:
            lines.append("metafile = true")
        if relative == "options.txt":
            lines.append("preserve = true")
        sections.append("\n".join(lines))
    result["index.toml"] = ("\n\n".join(sections) + "\n").encode()
    return versions, result


def output_path(relative):
    if not valid_pack_path(relative):
        raise ValueError(f"Unsafe snapshot path: {relative}")
    path = PACK / relative
    if is_link(path) or any(is_link(parent) for parent in path.parents if parent.is_relative_to(PACK)):
        raise ValueError(f"Snapshot path must not use a symbolic link or junction: {relative}")
    return path


def write_pack(instance, version, custom_metadata, check):
    versions, content = build_snapshot(instance, custom_metadata)
    index_hash = hashlib.sha256(content["index.toml"]).hexdigest()
    content["pack.toml"] = (
        'name = "Winter Island"\n'
        f"version = {quote(version)}\n"
        'pack-format = "packwiz:1.1.0"\n\n'
        '[index]\nfile = "index.toml"\nhash-format = "sha256"\n'
        f'hash = "{index_hash}"\n\n'
        f'[versions]\nminecraft = {quote(versions["net.minecraft"])}\n'
        f'neoforge = {quote(versions["net.neoforged"])}\n'
    ).encode()

    expected_paths = {relative: output_path(relative) for relative in content}
    if len({relative.casefold() for relative in content}) != len(content):
        raise ValueError("Snapshot has paths that differ only by letter case")
    old_index = expected_paths["index.toml"]
    if old_index.is_file():
        prior = tomllib.loads(old_index.read_text(encoding="utf-8"))
        for entry in prior["files"]:
            relative = entry["file"]
            stale = output_path(relative)
            if relative not in content and stale.is_file():
                if check:
                    raise ValueError(f"Remove stale generated file: {relative}")
                if digest(stale) != entry["hash"]:
                    raise ValueError(f"Review changed stale file before removal: {relative}")
                stale.unlink()

    for relative, data in content.items():
        path = expected_paths[relative]
        if path.is_file() and path.read_bytes() == data:
            continue
        if check:
            raise ValueError(f"Snapshot differs: {relative}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"{'Verified' if check else 'Generated'} {len(content)} files in {PACK}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    appdata = Path(os.environ["APPDATA"]) if "APPDATA" in os.environ else None
    default_instance = appdata / "ElyPrismLauncher/instances/1.21.1" if appdata else None
    parser.add_argument("--instance", type=Path, default=default_instance,
                        help="Prism instance directory containing mmc-pack.json")
    parser.add_argument("--version", default="0.3.0", help="Packwiz version label")
    parser.add_argument("--metadata", type=Path, default=ROOT / "tools/packwiz-pins",
                        help="Directory with extra pinned .pw.toml files under mods, resourcepacks or shaderpacks")
    parser.add_argument("--check", action="store_true", help="Check the snapshot without writing")
    args = parser.parse_args()
    if args.instance is None:
        parser.error("--instance is required when APPDATA is unavailable")
    try:
        write_pack(args.instance, args.version, args.metadata, args.check)
    except (OSError, KeyError, TypeError, ValueError) as error:
        sys.exit(f"Pack snapshot failed: {error}")


if __name__ == "__main__":
    main()
