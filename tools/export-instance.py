#!/usr/bin/env python3
"""Export an ElyPrism/Prism instance to a local, world-free backup ZIP."""

import argparse
import os
import stat
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, BadZipFile, ZipFile, ZipInfo


WORKSPACE = Path(__file__).resolve().parents[1]
PROFILE = Path("ElyPrismLauncher", "instances", "1.21.1")
METADATA = {"instance.cfg", "mmc-pack.json"}
GAME_DIR_NAMES = {"minecraft", ".minecraft"}
INSTANCE_RUNTIME_DIRS = {".minecraft", "minecraft", "natives"}
GAME_RUNTIME_DIRS = {
    ".mixin.out",
    ".pg-native",
    ".sable",
    "backups",
    "cache",
    "crash-reports",
    "downloads",
    "dynamic-data-pack-cache",
    "dynamic-resource-pack-cache",
    "logs",
    "screenshots",
    "server-resource-packs",
}
WORLD_DIRS = {"saves", "world", "worlds", "world_nether", "world_the_end"}
JOURNAL_DIRS = {".agents", ".codex", ".git", ".qwen", "__pycache__"}
CONFIG_RUNTIME_DIRS = {
    "config/ars_nouveau/search_index",
    "config/jei/server/world",
    "config/jei/world",
    "config/worldedit/.archive-unpack",
    "config/worldedit/sessions",
    "local/kubejs/export",
    "local/kubejs/exported_packs",
}
GAME_PRIVATE_FILES = {
    "command_history.txt",
    "config/sodium-fingerprint.json",
    "hotbar.nbt",
    "ops.json",
    "ponders_watched.json",
    "ponders_watched_azimuth.json",
    "servers.dat",
    "servers.dat_old",
    "usercache.json",
    "usernamecache.json",
    "whitelist.json",
}
PRIVATE_FILES = {
    "accounts.json",
    "auth.json",
    "credentials.json",
    "launcher_accounts.json",
    "launcher_profiles.json",
    "tokens.json",
}
WORLD_FILES = {"level.dat", "level.dat_old", "session.lock"}
INSTANCE_LOCAL_KEYS = {
    "automaticjava",
    "javapath",
    "lastlaunchtime",
    "lastplayed",
    "lasttimeplayed",
    "overridecommands",
    "overridejava",
    "overridejavalocation",
    "overridewindow",
    "postexitcommand",
    "prelaunchcommand",
    "totaltimeplayed",
    "uuid",
    "wrappercommand",
}
OPTIONS_LOCAL_KEYS = {"lastserver", "sounddevice"}
COMPRESSED_SUFFIXES = (".jar", ".jar.disabled", ".zip", ".png", ".jpg", ".jpeg", ".ogg")


def fail_on_walk_error(error):
    raise error


def is_link(path):
    info = path.stat(follow_symlinks=False)
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def excluded(relative, game_dir_name, *, directory):
    parts = relative.as_posix().casefold().split("/")
    name = parts[-1]
    if directory and name in JOURNAL_DIRS:
        return True

    if len(parts) == 1 and directory:
        return name in (INSTANCE_RUNTIME_DIRS - {game_dir_name}) | GAME_RUNTIME_DIRS | WORLD_DIRS

    if parts[0] == game_dir_name:
        game_path = "/".join(parts[1:])
        if directory:
            return game_path in (GAME_RUNTIME_DIRS | WORLD_DIRS | CONFIG_RUNTIME_DIRS)
        if game_path in GAME_PRIVATE_FILES:
            return True

    return not directory and (
        name in (PRIVATE_FILES | WORLD_FILES)
        or name == ".env"
        or name.startswith(".env.")
        or name.endswith((".log", ".log.gz", ".mca", ".mcr"))
        or name.startswith(("hs_err_pid", "replay_pid"))
    )


def find_game_dir(instance):
    game_dirs = [
        path for path in instance.iterdir()
        if path.name.casefold() in GAME_DIR_NAMES and path.is_dir() and not is_link(path)
    ]
    if len(game_dirs) != 1:
        raise ValueError("the instance must contain one minecraft or .minecraft folder")
    return game_dirs[0]


def instance_inventory(instance, game_dir):
    files = {}
    directories = set()
    game_dir_name = game_dir.name.casefold()
    for location, subdirs, names in os.walk(instance, onerror=fail_on_walk_error):
        folder = Path(location)
        relative_folder = folder.relative_to(instance)
        has_world_data = any(name.casefold() in {"level.dat", "level.dat_old"} for name in names)
        if relative_folder.parts and has_world_data:
            if folder == game_dir:
                raise ValueError("the Minecraft folder itself contains a world")
            subdirs.clear()
            directories.discard(relative_folder.as_posix() + "/")
            continue

        subdirs[:] = sorted(
            name for name in subdirs
            if not excluded(relative_folder / name, game_dir_name, directory=True)
        )
        for name in subdirs:
            path = folder / name
            if is_link(path):
                raise ValueError(f"linked folders cannot be exported: {path.relative_to(instance)}")
            directories.add(path.relative_to(instance).as_posix() + "/")

        for name in sorted(names):
            path = folder / name
            relative = path.relative_to(instance)
            if excluded(relative, game_dir_name, directory=False):
                continue
            info = path.stat(follow_symlinks=False)
            if not stat.S_ISREG(info.st_mode) or is_link(path):
                raise ValueError(f"only regular files can be exported: {relative}")
            files[relative.as_posix()] = (info.st_size, info.st_mtime_ns)

    if not METADATA.issubset(files):
        raise ValueError("instance.cfg and mmc-pack.json must be inside the instance folder")
    return files, directories


def filtered_settings(path, key_separator, local_keys):
    lines = path.read_bytes().splitlines(keepends=True)
    kept = []
    for line in lines:
        key, separator, _ = line.partition(key_separator)
        normalized_key = key.strip().removeprefix(b"\xef\xbb\xbf").decode("ascii", errors="replace").lower()
        if separator and normalized_key in local_keys:
            continue
        kept.append(line)
    return b"".join(kept)


def write_zip(path, instance, game_dir, files, directories):
    options_path = f"{game_dir.name}/options.txt"
    with ZipFile(path, "w", compression=ZIP_DEFLATED, strict_timestamps=False) as archive:
        for directory in sorted(directories):
            archive.write(instance / directory, arcname=directory)
        for name in sorted(files):
            source = instance / name
            if name == "instance.cfg":
                info = ZipInfo.from_file(source, name, strict_timestamps=False)
                archive.writestr(info, filtered_settings(source, b"=", INSTANCE_LOCAL_KEYS), ZIP_DEFLATED)
            elif name == options_path:
                info = ZipInfo.from_file(source, name, strict_timestamps=False)
                archive.writestr(info, filtered_settings(source, b":", OPTIONS_LOCAL_KEYS), ZIP_DEFLATED)
            else:
                compression = ZIP_STORED if name.casefold().endswith(COMPRESSED_SUFFIXES) else ZIP_DEFLATED
                archive.write(source, arcname=name, compress_type=compression)


def export_instance(instance, output):
    if output.suffix.casefold() != ".zip":
        raise ValueError("output must use the .zip extension")
    if output.is_relative_to(instance):
        raise ValueError("output must be outside the source instance")
    if output.exists():
        raise FileExistsError(f"archive already exists: {output}")

    game_dir = find_game_dir(instance)
    files, directories = instance_inventory(instance, game_dir)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".part", delete=False) as temporary:
        temporary_path = Path(temporary.name)

    try:
        write_zip(temporary_path, instance, game_dir, files, directories)
        if instance_inventory(instance, game_dir) != (files, directories):
            raise ValueError("instance files changed during export; close Minecraft and try again")
        with ZipFile(temporary_path) as archive:
            members = archive.namelist()
            if len(members) != len(files) + len(directories) or set(members) != files.keys() | directories:
                raise BadZipFile("archive inventory does not match the instance export")
            bad_member = archive.testzip()
            if bad_member:
                raise BadZipFile(f"corrupt archive entry: {bad_member}")

        if os.name == "nt":
            temporary_path.rename(output)
        else:
            os.link(temporary_path, output)
    finally:
        temporary_path.unlink(missing_ok=True)

    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    appdata = os.environ.get("APPDATA")
    parser.add_argument("--instance", type=Path, default=Path(appdata) / PROFILE if appdata else None,
                        help="instance directory containing instance.cfg (default: ElyPrism 1.21.1)")
    parser.add_argument("--output", type=Path,
                        help="ZIP path (default: dist/<profile>-<UTC timestamp>.zip)")
    args = parser.parse_args()
    if args.instance is None:
        parser.error("--instance is required when APPDATA is unavailable")

    instance = args.instance.resolve()
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output = (args.output or WORKSPACE / "dist" / f"{instance.name}-{timestamp}.zip").resolve()
    try:
        count = export_instance(instance, output)
    except (OSError, ValueError, BadZipFile) as error:
        parser.exit(1, f"Export failed: {error}\n")

    print(f"Exported {count} files to {output}")


if __name__ == "__main__":
    main()
