#!/usr/bin/env python3
"""Verify the public Packwiz snapshot without accessing a launcher or the network."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import sys
import tomllib
from urllib.parse import unquote, urlsplit


PACK_ROOT = Path(__file__).absolute().parents[1] / "modpack"
CONTROL_FILES = {".packwizignore", "files.lock.json", "index.toml", "pack.toml"}
GAME_DIRECTORIES = {
    "config", "coremods", "datapacks", "defaultconfigs", "kubejs", "mods",
    "moonlight-global-datapacks", "resourcepacks", "schematics", "shaderpacks",
    "texturepacks",
}
GAME_FILES = {"icon.png", "local/kubejs/dev.json", "options.txt"}
CONTENT_DIRECTORIES = {
    "datapacks", "moonlight-global-datapacks", "resourcepacks", "texturepacks",
}
WORLD_DIRECTORIES = {
    "advancements", "data", "dim-1", "dim1", "dimensions", "entities", "playerdata",
    "poi", "region", "saves", "stats", "world", "world_nether", "world_the_end", "worlds",
}
RUNTIME_DIRECTORIES = {
    ".cache", ".git", ".index", ".mixin.out", ".qwen", ".temp", ".tmp", "backups",
    "cache", "crash-reports", "logs", "temp", "tmp",
}
LOCAL_FILES = {
    "accounts.json", "command_history.txt", "launcher_accounts.json", "level.dat",
    "level.dat_new", "level.dat_old", "servers.dat", "servers.dat_old", "session.lock", "uid.dat",
    "usercache.json", "usernamecache.json",
}
NON_PACK_SUFFIXES = (".linear", ".lock", ".log", ".log.gz", ".mca", ".mcr", ".temp", ".tmp")
WINDOWS_FORBIDDEN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
HASH_LENGTHS = {"md5": 32, "sha1": 40, "sha256": 64, "sha512": 128}


def safe_parts(value):
    if not isinstance(value, str):
        raise ValueError(f"Expected a relative Packwiz path, found {value!r}")

    parts = value.split("/")
    for part in parts:
        for name in {part, unquote(part)}:
            if (
                not name or name in {".", ".."} or name.endswith((".", " "))
                or WINDOWS_FORBIDDEN.search(name) or PureWindowsPath(name).is_reserved()
            ):
                raise ValueError(f"Invalid Packwiz path: {value!r}")
    return parts


def game_path(value):
    raw_parts = safe_parts(value)
    if value not in GAME_FILES and (len(raw_parts) < 2 or raw_parts[0] not in GAME_DIRECTORIES):
        raise ValueError(f"Path outside the supported pack directories: {value}")

    parts = [unquote(part).casefold() for part in raw_parts]
    directories = parts[:-1]
    filename = parts[-1]
    # Resource and data payloads can use ordinary names such as data and entities.
    section = parts[0]
    if section == "kubejs" and directories[1:2] in (["assets"], ["data"]):
        directories = directories[:1]
    elif section in CONTENT_DIRECTORIES and directories[2:3] in (["assets"], ["data"]):
        directories = directories[:1]
    if (
        RUNTIME_DIRECTORIES.intersection(directories)
        or WORLD_DIRECTORIES.intersection(directories)
        or filename in LOCAL_FILES or filename.endswith(NON_PACK_SUFFIXES)
    ):
        raise ValueError(f"World or runtime data in the pack: {value}")
    return value


def checked_file(path, *, directory=False):
    item = path.lstat()
    reparse = getattr(item, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    expected_type = stat.S_ISDIR if directory else stat.S_ISREG
    if reparse or not expected_type(item.st_mode):
        raise ValueError(f"Expected a regular {'directory' if directory else 'file'}: {path}")


def read_toml(path):
    return tomllib.loads(path.read_text(encoding="utf-8"))


def normalized_hash(value, algorithm, context):
    if isinstance(value, str):
        if algorithm == "murmur2" and value.isascii() and value.isdecimal():
            if len(value) <= 10 and int(value) <= 4294967295:
                return value
        if len(value) == HASH_LENGTHS.get(algorithm) and re.fullmatch(r"[a-fA-F0-9]+", value):
            return value.lower()
    raise ValueError(f"Invalid {algorithm} hash for {context}")


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_sha256(path, value):
    expected = normalized_hash(value, "sha256", path.name)
    if sha256(path) != expected:
        raise ValueError(f"SHA-256 mismatch: {path}")
    return expected


def delivery_path(source, filename):
    if len(safe_parts(filename)) != 1:
        raise ValueError(f"Expected a download filename in {source}, found {filename!r}")
    parent, separator, _ = source.rpartition("/")
    return game_path(f"{parent}{separator}{filename}")


def metadata_delivery(relative, metadata):
    if metadata.get("side", "both") not in {"both", "client", "server"}:
        raise ValueError(f"Invalid installation side: {relative}")
    target = delivery_path(relative, metadata.get("filename"))
    download = metadata["download"]
    algorithm = download["hash-format"]
    checksum = normalized_hash(download["hash"], algorithm, relative)
    mode = download.get("mode", "url")
    if mode == "url":
        url = urlsplit(download["url"])
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError(f"Expected a public HTTPS download URL: {relative}")
    elif mode == "metadata:curseforge":
        source = metadata["update"]["curseforge"]
        if any(type(source.get(key)) is not int or source[key] <= 0 for key in ("project-id", "file-id")):
            raise ValueError(f"Invalid CurseForge project or file ID: {relative}")
    else:
        raise ValueError(f"Unsupported download mode for {relative}: {mode}")
    return target, (algorithm, checksum, metadata)


def verify_pack(root):
    checked_file(root, directory=True)
    files = set()
    for folder, directories, filenames in os.walk(root, followlinks=False):
        folder = Path(folder)
        for directory in directories:
            checked_file(folder / directory, directory=True)
        for filename in filenames:
            path = folder / filename
            checked_file(path)
            relative = path.relative_to(root).as_posix()
            if relative not in CONTROL_FILES:
                game_path(relative)
            files.add(relative)
    if missing := CONTROL_FILES - files:
        raise ValueError(f"Missing pack control files: {', '.join(sorted(missing))}")

    pack = read_toml(root / "pack.toml")
    index_ref = pack["index"]
    if index_ref["file"] != "index.toml" or index_ref["hash-format"] != "sha256":
        raise ValueError("pack.toml must reference index.toml by SHA-256")
    check_sha256(root / "index.toml", index_ref["hash"])
    index = read_toml(root / "index.toml")
    if index["hash-format"] != "sha256":
        raise ValueError("The Packwiz index must use SHA-256")

    indexed = set()
    deliveries = {}
    for entry in index["files"]:
        relative = game_path(entry["file"])
        if relative not in files:
            raise ValueError(f"Missing indexed file: {relative}")
        if relative in indexed:
            raise ValueError(f"Duplicate Packwiz index entry: {relative}")
        indexed.add(relative)
        if entry.get("hash-format", "sha256") != "sha256":
            raise ValueError(f"Expected a SHA-256 index entry: {relative}")
        checksum = check_sha256(root / relative, entry["hash"])
        metafile = entry.get("metafile", False)
        if not isinstance(metafile, bool) or not isinstance(entry.get("preserve", False), bool):
            raise ValueError(f"Expected boolean Packwiz flags: {relative}")
        if metafile:
            if "alias" in entry:
                raise ValueError(f"Packwiz metadata cannot use an index alias: {relative}")
            target, delivery = metadata_delivery(relative, read_toml(root / relative))
        else:
            target = delivery_path(relative, entry["alias"]) if "alias" in entry else relative
            delivery = ("sha256", checksum, None)
        if target == "options.txt" and (entry.get("preserve") is not True or metafile):
            raise ValueError("options.txt must be indexed as a regular file with preserve = true")
        key = target.casefold()
        if key in deliveries:
            raise ValueError(f"Conflicting Packwiz installation path: {target}")
        deliveries[key] = (target, delivery)

    for installed in deliveries:
        parent, _, _ = installed.rpartition("/")
        while parent:
            if parent in deliveries:
                raise ValueError(f"Packwiz file also used as an installation directory: {parent}")
            parent, _, _ = parent.rpartition("/")

    if unindexed := (files - CONTROL_FILES - indexed):
        raise ValueError(f"Files missing from the Packwiz index: {', '.join(sorted(unindexed))}")
    if len(indexed) != len({name.casefold() for name in indexed}):
        raise ValueError("Packwiz index contains names that collide on Windows")

    lock = json.loads((root / "files.lock.json").read_text(encoding="utf-8"))
    for component in ("minecraft", "neoforge"):
        if lock[component] != pack["versions"][component]:
            raise ValueError(f"Lock and pack disagree on {component}")
    seen = set()
    active = 0
    for artifact in lock["files"]:
        target = game_path(artifact["path"])
        key = target.casefold()
        if key in seen:
            raise ValueError(f"Duplicate locked artifact: {target}")
        seen.add(key)
        expected = normalized_hash(artifact["sha256"], "sha256", target)
        enabled = artifact["enabled"]
        if not isinstance(enabled, bool):
            raise ValueError(f"Expected an enabled boolean in the lock: {target}")
        if not enabled:
            if key in deliveries:
                raise ValueError(f"Disabled artifact is included in Packwiz: {target}")
            continue
        if key not in deliveries or deliveries[key][0] != target:
            raise ValueError(f"Enabled artifact lacks an exact Packwiz delivery: {target}")
        algorithm, checksum, metadata = deliveries[key][1]
        if algorithm == "sha256" and checksum != expected:
            raise ValueError(f"Packwiz delivery hash differs from the lock: {target}")
        source = artifact["source"]
        if "url" in source and (metadata is None or metadata["download"].get("url") != source["url"]):
            raise ValueError(f"Packwiz download URL differs from the lock: {target}")
        if source["provider"] == "curseforge":
            ids = metadata and metadata.get("update", {}).get("curseforge", {})
            if (
                not ids or metadata["download"].get("mode") != "metadata:curseforge"
                or (ids.get("project-id"), ids.get("file-id")) != (source["project"], source["file"])
            ):
                raise ValueError(f"Packwiz CurseForge IDs differ from the lock: {target}")
        active += 1
    return len(indexed), active


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack-dir", type=Path, default=PACK_ROOT)
    args = parser.parse_args()
    try:
        indexed, active = verify_pack(args.pack_dir)
    except (OSError, KeyError, TypeError, ValueError) as error:
        print(f"Packwiz verification failed: {error}", file=sys.stderr)
        return 1
    print(f"Verified {indexed} Packwiz files and {active} enabled lock artifacts.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
