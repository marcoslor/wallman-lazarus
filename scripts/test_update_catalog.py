#!/usr/bin/env python3
"""Tests for scripts/update-catalog.py (PORTING_SPEC.md §B6).

Run from the repository root with::

    python3 -I -m unittest scripts/test_update_catalog.py -v

They build a throw-away checkout from the real catalog files plus a synthetic
``ported/manifest.json``, so the repository and WallManAssets are never touched.
"""

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest
import zipfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "update-catalog.py")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

KOTLIN_RELATIVE = (
    "common/wallpapers/api/src/commonMain/kotlin/com/colorata/wallman/wallpapers/"
    "WallpaperPacks.kt"
)
CONFIG_RELATIVE = (
    "common/core/data/src/commonMain/kotlin/com/colorata/wallman/core/data/AppConfiguration.kt"
)
ZIP_NAME = "wallpapers-api5.zip"

# file, package, minSdk — must agree with WallpaperPacks.kt on disk.
PACKS = {
    "P": ("P.apk", "com.google.pixel.livewallpaper.pulley", 28),
    "P1": ("P1.apk", "com.breel.geswallpapers", 29),
    "P2": ("P2.apk", "com.breel.wallpapers", 30),
    "P3": ("P3.apk", "com.breel.wallpapers18", 30),
    "P4": ("P4.apk", "com.breel.wallpapers19", 30),
    "P4a": ("P4a.apk", "com.breel.wallpapers20a", 30),
    "P5": ("P5.apk", "com.breel.wallpapers20", 30),
    "P6": ("P6.apk", "com.google.pixel6.livewallpaper", 28),
    "P6_EXT": ("P6_EXT.apk", "com.google.pixel7.livewallpaper", 31),
    "PFOLD": ("PFOLD.apk", "com.trzpro.pixelfold", 28),
}


def synthetic_manifest(sizes=None, shas=None, min_sdk=None):
    packs = {}
    for index, (key, (file_name, package, min_sdk_default)) in enumerate(PACKS.items()):
        packs[key] = {
            "file": file_name,
            "package": package,
            "versionCode": 100 + index,
            "minSdk": (min_sdk or {}).get(key, min_sdk_default),
            "targetSdk": 36,
            "size": (sizes or {}).get(key, 900000 + index),
            "sha256": (shas or {}).get(key, hashlib.sha256(key.encode()).hexdigest()),
        }
    return {
        "generated": "2026-12-08T00:00:00Z",
        "build_tools": "36.0.0",
        "apktool": "3.0.3",
        "release_tag": "v1.0-android16-snapdragon",
        "signer_cert_sha256": "0" * 64,
        "packs": packs,
    }


def load_module():
    spec = importlib.util.spec_from_file_location("update_catalog", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class UpdateCatalogTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="update-catalog-")
        self.addCleanup(shutil.rmtree, self.root)

        self.wallman = os.path.join(self.root, "wallman")
        self.assets = os.path.join(self.root, "assets")
        os.makedirs(os.path.dirname(os.path.join(self.wallman, KOTLIN_RELATIVE)))
        os.makedirs(os.path.dirname(os.path.join(self.wallman, CONFIG_RELATIVE)))
        os.makedirs(self.assets)

        for relative in (KOTLIN_RELATIVE, CONFIG_RELATIVE, "gradle.properties"):
            shutil.copyfile(
                os.path.join(REPO, relative), os.path.join(self.wallman, relative)
            )
        shutil.copyfile(
            os.path.join(os.path.dirname(REPO), "WallManAssets", ZIP_NAME),
            os.path.join(self.assets, ZIP_NAME),
        )

        self.manifest_path = os.path.join(self.root, "manifest.json")
        self.write_manifest(synthetic_manifest())
        self.module = load_module()

    # ------------------------------------------------------------------ helpers

    def write_manifest(self, manifest):
        with open(self.manifest_path, "w", encoding="utf-8") as handle:
            json.dump(manifest, handle, indent=2)

    def run_catalog(self, check=False):
        argv = [
            "--ported",
            self.manifest_path,
            "--wallman",
            self.wallman,
            "--assets",
            self.assets,
        ]
        if check:
            argv.append("--check")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return self.module.main(argv)

    def kotlin_text(self):
        with open(os.path.join(self.wallman, KOTLIN_RELATIVE), encoding="utf-8") as handle:
            return handle.read()

    def enum_block(self, name):
        text = self.kotlin_text()
        start = text.index(f"\n    {name}(\n")
        end = text.index("\n    ),", start)
        return text[start:end]

    def zip_entry(self, name):
        with zipfile.ZipFile(os.path.join(self.assets, ZIP_NAME)) as archive:
            return archive.read(name)

    def zip_metadata(self):
        with zipfile.ZipFile(os.path.join(self.assets, ZIP_NAME)) as archive:
            return [
                (info.filename, info.date_time, info.compress_type) for info in archive.infolist()
            ]

    # -------------------------------------------------------------------- tests

    def test_writes_sizes_digests_and_static_identities(self):
        manifest = synthetic_manifest()
        self.write_manifest(manifest)
        metadata_before = self.zip_metadata()

        self.assertEqual(0, self.run_catalog())

        p_block = self.enum_block("P")
        self.assertIn(f"checksum = {manifest['packs']['P']['size']}", p_block)
        self.assertIn(f'sha256 = "{manifest["packs"]["P"]["sha256"]}"', p_block)

        # P4A must read the manifest's P4a key.
        p4a_block = self.enum_block("P4A")
        self.assertIn(f"checksum = {manifest['packs']['P4a']['size']}", p4a_block)
        self.assertIn(f'sha256 = "{manifest["packs"]["P4a"]["sha256"]}"', p4a_block)

        # §B5.2 static-only identities.
        self.assertIn('packageName = "static.p6a"', self.enum_block("P6A"))
        self.assertIn('packageName = "static.p7"', self.enum_block("P7"))
        self.assertIn('url = "P7A.apk"', self.enum_block("P7A"))
        self.assertIn('packageName = "static.p7a"', self.enum_block("P7A"))
        self.assertIn('packageName = "static.p8"', self.enum_block("P8"))
        self.assertIn('packageName = "static.p8a"', self.enum_block("P8A"))

        configuration = json.loads(self.zip_entry("configuration.json"))
        self.assertEqual(
            ["https://raw.githubusercontent.com/marcoslor/WallManAssets/main/"],
            configuration["urls"],
        )

        packs = json.loads(self.zip_entry("packs.json"))
        by_id = {entry["id"]: entry for entry in packs}
        self.assertEqual(manifest["packs"]["P"]["size"], by_id[0]["checksum"])
        self.assertEqual(manifest["packs"]["P"]["sha256"], by_id[0]["sha256"])
        self.assertEqual("static.p6a", by_id[9]["packageName"])
        self.assertEqual("static.p7", by_id[10]["packageName"])

        # Entry order, names, timestamps and compression are preserved.
        self.assertEqual(metadata_before, self.zip_metadata())

        # Idempotent: a second --check finds nothing to do.
        self.assertEqual(0, self.run_catalog(check=True))

    def test_check_reports_drift_without_writing(self):
        kotlin_before = self.kotlin_text()
        with zipfile.ZipFile(os.path.join(self.assets, ZIP_NAME)) as archive:
            zip_before = {info.filename: archive.read(info.filename) for info in archive.infolist()}

        self.assertEqual(1, self.run_catalog(check=True))

        self.assertEqual(kotlin_before, self.kotlin_text())
        with zipfile.ZipFile(os.path.join(self.assets, ZIP_NAME)) as archive:
            zip_after = {info.filename: archive.read(info.filename) for info in archive.infolist()}
        self.assertEqual(zip_before, zip_after)

    def test_inserts_sha256_when_absent(self):
        path = os.path.join(self.wallman, KOTLIN_RELATIVE)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        lines = [line for line in text.split("\n") if not line.startswith("        sha256 = ")]
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines))

        manifest = synthetic_manifest()
        self.write_manifest(manifest)
        self.assertEqual(0, self.run_catalog())

        block_lines = self.enum_block("P").split("\n")
        checksum_index = next(
            index for index, line in enumerate(block_lines) if "checksum =" in line
        )
        self.assertIn("sha256 = ", block_lines[checksum_index + 1])

    def test_min_sdk_mismatch_writes_nothing(self):
        kotlin_before = self.kotlin_text()
        self.write_manifest(synthetic_manifest(min_sdk={"P": 21}))

        self.assertEqual(2, self.run_catalog())
        self.assertEqual(kotlin_before, self.kotlin_text())

    def test_version_mismatch_is_an_error(self):
        path = os.path.join(self.wallman, "gradle.properties")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace("app.versionCode=7", "app.versionCode=6"))

        self.assertEqual(2, self.run_catalog())

    def test_manifest_without_a_pack_fails(self):
        manifest = synthetic_manifest()
        del manifest["packs"]["PFOLD"]
        self.write_manifest(manifest)

        self.assertEqual(2, self.run_catalog())


if __name__ == "__main__":
    unittest.main()
