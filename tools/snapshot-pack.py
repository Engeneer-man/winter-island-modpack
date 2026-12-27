#!/usr/bin/env python3
"""Snapshot the ElyPrism Minecraft profile as a Packwiz pack and a binary lock."""

import argparse
import hashlib
import json
import os
from pathlib import Path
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
    "backups", "cache", "command_history.txt", "crash-reports", "dimensions",
    "level.dat", "level.dat_old", "logs", "playerdata", "region", "saves",
    "servers.dat", "session.lock", "usercache.json", "usernamecache.json",
}
SKIP_PATHS = {
    "config/ars_nouveau/search_index",
    "config/jei/server/world",
    "config/jei/world",
    "config/sodium-fingerprint.json",
    "config/worldedit/sessions",
}
LOCAL_SOURCES = {
    "mods/bellknight-0.1.0-neoforge-1.21.1.jar.disabled":
        "BellKnight/TestCharacter/dist/bellknight-0.1.0-neoforge-1.21.1.jar",
    "mods/bellknight-0.2.0-neoforge-1.21.1.jar":
        "BellKnight/TestCharacter/dist/bellknight-0.2.0-neoforge-1.21.1.jar",
    "resourcepacks/Burgundy-Bronze-UI-1.21.1.zip":
        "WinterUI/Burgundy-Bronze-UI-1.21.1.zip",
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


def public_file(path):
    return (
        not path.is_symlink()
        and not getattr(path, "is_junction", lambda: False)()
        and path.name.lower() not in SKIP
        and not path.name.lower().endswith((".log", ".lock", ".mca", ".mcr"))
        and not (path.is_dir() and (path / "level.dat").is_file())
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
    for path in sorted((directory / ".index").glob("*.pw.toml")):
        if not public_file(path):
            continue
        entry = tomllib.loads(path.read_text(encoding="utf-8-sig"))
        filename = entry["filename"]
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
    if download["mode"] == "url":
        url = urlsplit(download["url"])
        if url.scheme != "https" or url.hostname != "cdn.modrinth.com" or url.username or url.query:
            raise ValueError(f"Review download URL: {path.parent.name}/{path.name}")
        if "modrinth" in update:
            ids = update["modrinth"]
            return {"provider": "modrinth", "project": ids["mod-id"],
                    "version": ids["version"], "url": download["url"]}
        return {"provider": "direct", "url": download["url"]}
    if download["mode"] == "metadata:curseforge":
        ids = update["curseforge"]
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


def build_snapshot(instance):
    components = json.loads((instance / "mmc-pack.json").read_text(encoding="utf-8"))
    versions = {component["uid"]: component["version"]
                for component in components["components"]}
    minecraft, neoforge = versions["net.minecraft"], versions["net.neoforged"]
    game = instance / "minecraft"
    if not game.is_dir():
        game = instance / ".minecraft"
    if not (game / "mods").is_dir():
        raise ValueError("No Minecraft mods directory found")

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
        metadata = read_metadata(directory)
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
            if match:
                metafile, entry = match
                source = source_metadata(entry, path)
                artifact["name"] = entry["name"]
                artifact["version"] = str(entry.get("x-prismlauncher-version-number", ""))
                if enabled:
                    target = f"{folder}/{metafile}"
                    metadata_paths.add(target)
                    result[target] = packwiz_metadata(entry, source)
            elif relative in LOCAL_SOURCES:
                local = LOCAL_SOURCES[relative]
                candidate = ROOT / local
                source = {"provider": "local"}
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


def write_pack(instance, version, check):
    versions, content = build_snapshot(instance)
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

    old_index = PACK / "index.toml"
    if old_index.is_file():
        prior = tomllib.loads(old_index.read_text(encoding="utf-8"))
        for entry in prior["files"]:
            relative = entry["file"]
            stale = PACK / relative
            if relative not in content and stale.is_file() and stale.resolve().is_relative_to(PACK):
                if check:
                    raise ValueError(f"Remove stale generated file: {relative}")
                if digest(stale) != entry["hash"]:
                    raise ValueError(f"Review changed stale file before removal: {relative}")
                stale.unlink()

    for relative, data in content.items():
        path = PACK / relative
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
    parser.add_argument("--version", default="0.2.0", help="Packwiz version label")
    parser.add_argument("--check", action="store_true", help="Check the snapshot without writing")
    args = parser.parse_args()
    if args.instance is None:
        parser.error("--instance is required when APPDATA is unavailable")
    try:
        write_pack(args.instance, args.version, args.check)
    except (OSError, KeyError, ValueError) as error:
        sys.exit(f"Pack snapshot failed: {error}")


if __name__ == "__main__":
    main()
