#!/usr/bin/env python3
"""Sync the WallMan wallpaper-pack catalog from ported APK metadata.

Reads ``ported/manifest.json`` (PORTING_SPEC.md §A8.5) and updates, in place:

* ``WallpaperPacks.kt`` — per-pack ``checksum`` (byte size) and ``sha256``.
* ``WallManAssets/wallpapers-api5.zip`` — ``configuration.json`` mirror URL and
  ``packs.json`` sizes/digests, keeping entry order, timestamps and compression.

With ``--check`` nothing is written and the script exits non-zero when any of the
two would change, or when an invariant (version, package name, URL, minSdk) does
not hold.

Usage::

    python3 -I scripts/update-catalog.py \\
        --ported /Users/marcos/dev/wallman-apks/ported/manifest.json \\
        --wallman /Users/marcos/dev/wallman \\
        --assets /Users/marcos/dev/WallManAssets [--check]
"""

import argparse
import json
import os
import re
import stat
import sys
import tempfile
import zipfile

ASSET_MIRROR = "https://raw.githubusercontent.com/marcoslor/WallManAssets/main/"

# Manifest keys of the packs whose APKs ship in the release.
DYNAMIC_MANIFEST_KEYS = ("P", "P1", "P2", "P3", "P4", "P4a", "P5", "P6", "P6_EXT", "PFOLD")

# Kotlin enum name -> manifest key (§B6.1).
ENUM_TO_MANIFEST = {
    ("P4A" if key == "P4a" else key): key for key in DYNAMIC_MANIFEST_KEYS
}

# §B5.2: static-only packs are never installed or queried, so they must not claim a
# shipped package name or share an APK URL with a dynamic pack.
STATIC_IDENTITIES = {
    "P6A": {"packageName": "static.p6a"},
    "P7": {"packageName": "static.p7"},
    "P7A": {"url": "P7A.apk", "packageName": "static.p7a"},
    "P8": {"packageName": "static.p8"},
    "P8A": {"packageName": "static.p8a"},
}

# packs.json has no P7A/P8/P8A entries; match the static fixes by numeric id.
STATIC_PACK_BY_ID = {9: "P6A", 10: "P7", 11: "P7A", 13: "P8", 14: "P8A"}

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
ENUM_BLOCK_START_RE = re.compile(r"^    ([A-Za-z0-9_]+)\($")
ENUM_BLOCK_END_RE = re.compile(r"^    \),?$")
FIELD_RE = re.compile(r"^        ([A-Za-z0-9_]+) = (.+?),?$")


class CatalogError(Exception):
    pass


def fail(message):
    raise CatalogError(message)


# --------------------------------------------------------------------------- inputs


def load_manifest(path):
    with open(path, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    packs = manifest.get("packs")
    if not isinstance(packs, dict):
        fail("manifest has no 'packs' object")
    missing = [key for key in DYNAMIC_MANIFEST_KEYS if key not in packs]
    if missing:
        fail("manifest is missing packs: " + ", ".join(missing))
    extra = sorted(set(packs) - set(DYNAMIC_MANIFEST_KEYS))
    if extra:
        print("note: ignoring unexpected manifest packs: " + ", ".join(extra), file=sys.stderr)
    for key in DYNAMIC_MANIFEST_KEYS:
        pack = packs[key]
        for field in ("file", "package", "versionCode", "minSdk", "targetSdk", "size", "sha256"):
            if field not in pack:
                fail(f"manifest pack {key} has no '{field}'")
        if not SHA256_RE.match(pack["sha256"]):
            fail(f"manifest pack {key} has a malformed sha256")
        if not isinstance(pack["size"], int) or pack["size"] <= 0:
            fail(f"manifest pack {key} has a malformed size")
    return manifest


def read_text(path):
    with open(path, "r", encoding="utf-8", newline="") as handle:
        return handle.read()


def write_text(path, text):
    directory = os.path.dirname(os.path.abspath(path))
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="", dir=directory, delete=False
    ) as handle:
        handle.write(text)
        temporary = handle.name
    os.chmod(temporary, stat.S_IMODE(os.stat(path).st_mode))
    os.replace(temporary, path)


# ----------------------------------------------------------------- WallpaperPacks.kt


def find_enum_block(lines, name):
    start = None
    for index, line in enumerate(lines):
        match = ENUM_BLOCK_START_RE.match(line)
        if match and match.group(1) == name:
            start = index
            break
    if start is None:
        fail(f"WallpaperPacks.kt has no enum entry '{name}'")
    for index in range(start + 1, len(lines)):
        if ENUM_BLOCK_END_RE.match(lines[index]):
            return start, index
    fail(f"WallpaperPacks.kt enum entry '{name}' has no closing line")


def field_line(lines, start, end, field):
    for index in range(start + 1, end):
        match = FIELD_RE.match(lines[index])
        if match and match.group(1) == field:
            return index, match.group(2)
    return None, None


def update_wallpaper_packs(path, packs, changes, errors):
    """Returns (new text, {enum name: old checksum literal})."""
    lines = read_text(path).split("\n")
    old_sizes = {}

    for enum_name in sorted(STATIC_IDENTITIES):
        start, end = find_enum_block(lines, enum_name)
        for field, expected in STATIC_IDENTITIES[enum_name].items():
            literal = f'"{expected}"'
            index, current = field_line(lines, start, end, field)
            if index is None:
                errors.append(f"{path}: {enum_name}.{field} is missing")
            elif current != literal:
                changes.append(f"{enum_name}.{field}: {current} -> {literal}")
                lines[index] = f"        {field} = {literal},"

    for enum_name, manifest_key in sorted(ENUM_TO_MANIFEST.items()):
        pack = packs[manifest_key]
        start, end = find_enum_block(lines, enum_name)

        for field, expected in (
            ("packageName", f'"{pack["package"]}"'),
            ("url", f'"{pack["file"]}"'),
            ("minSdk", str(pack["minSdk"])),
        ):
            _, current = field_line(lines, start, end, field)
            if current != expected:
                errors.append(
                    f"{path}: {enum_name}.{field} is {current}, manifest says {expected}"
                )

        checksum_index, old_size = field_line(lines, start, end, "checksum")
        old_sizes[enum_name] = old_size
        wanted_size = str(pack["size"])
        if checksum_index is None:
            errors.append(f"{path}: {enum_name}.checksum is missing")
        elif old_size != wanted_size:
            changes.append(f"{enum_name}.checksum: {old_size} -> {wanted_size}")
            lines[checksum_index] = f"        checksum = {wanted_size},"

        sha_index, old_sha = field_line(lines, start, end, "sha256")
        wanted_sha = f'"{pack["sha256"]}"'
        if sha_index is None:
            anchor = checksum_index if checksum_index is not None else start
            lines.insert(anchor + 1, f"        sha256 = {wanted_sha},")
            changes.append(f"{enum_name}.sha256 inserted -> {pack['sha256'][:12]}…")
        elif old_sha != wanted_sha:
            changes.append(f"{enum_name}.sha256: {old_sha[:14]}… -> {pack['sha256'][:12]}…")
            lines[sha_index] = f"        sha256 = {wanted_sha},"

    return "\n".join(lines), old_sizes


# ------------------------------------------------------------------------ zip file


def update_configuration_json(raw, changes, check_only):
    data = json.loads(raw)
    if data.get("urls") != [ASSET_MIRROR]:
        changes.append(f"configuration.json urls -> [{ASSET_MIRROR}]")
        data["urls"] = [ASSET_MIRROR]
    elif check_only:
        return raw
    return json.dumps(data, indent=4, ensure_ascii=False).encode("utf-8")


def update_packs_json(raw, packs_by_url, changes, check_only):
    data = json.loads(raw)
    touched = False
    for entry in data:
        static_name = STATIC_PACK_BY_ID.get(entry.get("id"))
        if static_name is not None:
            for field, expected in STATIC_IDENTITIES[static_name].items():
                if entry.get(field) != expected:
                    changes.append(
                        f"packs.json[{static_name}].{field}: {entry.get(field)} -> {expected}"
                    )
                    entry[field] = expected
                    touched = True
        pack = packs_by_url.get(entry.get("url"))
        if pack is None:
            continue
        if entry.get("checksum") != pack["size"]:
            changes.append(
                f"packs.json[{entry.get('urlPart')}].checksum: "
                f"{entry.get('checksum')} -> {pack['size']}"
            )
            entry["checksum"] = pack["size"]
            touched = True
        if entry.get("sha256") != pack["sha256"]:
            changes.append(f"packs.json[{entry.get('urlPart')}].sha256 -> {pack['sha256'][:12]}…")
            entry["sha256"] = pack["sha256"]
            touched = True
    if not touched and check_only:
        return raw
    return json.dumps(data, indent=4, ensure_ascii=False).encode("utf-8")


def process_archive(path, packs_by_url, write, check_only):
    """Returns the list of changes; rewrites atomically when asked and non-empty."""
    with zipfile.ZipFile(path) as source:
        infos = source.infolist()
        contents = [source.read(info.filename) for info in infos]
        comment = source.comment

    changes = []
    updated = []
    for info, raw in zip(infos, contents):
        new = raw
        if info.filename == "configuration.json":
            new = update_configuration_json(raw, changes, check_only)
        elif info.filename == "packs.json":
            new = update_packs_json(raw, packs_by_url, changes, check_only)
        updated.append((info, new))

    if not changes or not write:
        return changes

    directory = os.path.dirname(os.path.abspath(path))
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as handle:
        temporary = handle.name
    try:
        with zipfile.ZipFile(temporary, "w") as target:
            target.comment = comment
            for info, data in updated:
                # Same name, order, timestamp and compress_type as the source entry.
                target.writestr(info, data)
        os.chmod(temporary, stat.S_IMODE(os.stat(path).st_mode))
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.remove(temporary)
        raise
    return changes


# ------------------------------------------------------------------------ versions


def read_gradle_properties(path):
    values = {}
    for line in read_text(path).splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip()
    return values


def check_versions(wallman, manifest, errors):
    gradle = read_gradle_properties(os.path.join(wallman, "gradle.properties"))
    config_path = os.path.join(
        wallman,
        "common/core/data/src/commonMain/kotlin/com/colorata/wallman/core/data/AppConfiguration.kt",
    )
    config = read_text(config_path)

    code = re.search(r"const val VERSION_CODE\s*=\s*(\d+)", config)
    name = re.search(r'const val VERSION_NAME\s*=\s*"([^"]*)"', config)
    base_url = re.search(r'const val APK_BASE_URL\s*=\s*"([^"]*)"', config)
    if not code or not name:
        errors.append(f"{config_path}: missing VERSION_CODE/VERSION_NAME")
        return
    if gradle.get("app.versionCode") != code.group(1):
        errors.append(
            f"gradle.properties app.versionCode={gradle.get('app.versionCode')} "
            f"!= AppConfiguration.VERSION_CODE={code.group(1)}"
        )
    if gradle.get("app.versionName") != name.group(1):
        errors.append(
            f"gradle.properties app.versionName={gradle.get('app.versionName')} "
            f"!= AppConfiguration.VERSION_NAME={name.group(1)}"
        )
    release_tag = manifest.get("release_tag")
    if not base_url:
        errors.append(f"{config_path}: missing APK_BASE_URL")
    elif release_tag and not base_url.group(1).endswith(release_tag + "/"):
        errors.append(
            f"AppConfiguration.APK_BASE_URL does not end with release tag '{release_tag}/'"
        )


# ---------------------------------------------------------------------------- main


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ported", required=True, help="path to ported/manifest.json")
    parser.add_argument("--wallman", required=True, help="path to the WallMan checkout")
    parser.add_argument("--assets", required=True, help="path to the WallManAssets checkout")
    parser.add_argument(
        "--check",
        action="store_true",
        help="write nothing; exit non-zero when the catalog would change",
    )
    args = parser.parse_args(argv)

    try:
        manifest = load_manifest(args.ported)
        packs = manifest["packs"]
        kotlin_path = os.path.join(
            args.wallman,
            "common/wallpapers/api/src/commonMain/kotlin/com/colorata/wallman/wallpapers/"
            "WallpaperPacks.kt",
        )
        zip_path = os.path.join(args.assets, "wallpapers-api5.zip")

        errors = []
        changes = []

        original_kotlin = read_text(kotlin_path)
        check_versions(args.wallman, manifest, errors)
        new_kotlin, old_sizes = update_wallpaper_packs(kotlin_path, packs, changes, errors)
        if new_kotlin != original_kotlin:
            changes.insert(0, "WallpaperPacks.kt rewritten")

        if errors:
            for error in errors:
                print(f"error: {error}", file=sys.stderr)
            print("nothing written", file=sys.stderr)
            return 2

        if not args.check and new_kotlin != original_kotlin:
            write_text(kotlin_path, new_kotlin)

        packs_by_url = {pack["file"]: pack for pack in packs.values()}
        changes.extend(process_archive(zip_path, packs_by_url, not args.check, args.check))

        for change in changes:
            print(("drift: " if args.check else "updated: ") + change)

        print(f"{'pack':<7} {'old size':>12} -> {'new size':>12}  sha256")
        for enum_name, manifest_key in sorted(ENUM_TO_MANIFEST.items()):
            pack = packs[manifest_key]
            print(
                f"{enum_name:<7} {str(old_sizes.get(enum_name)):>12} -> "
                f"{pack['size']:>12}  {pack['sha256'][:12]}"
            )

        if args.check and changes:
            print("catalog is out of date", file=sys.stderr)
            return 1
        return 0
    except CatalogError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
