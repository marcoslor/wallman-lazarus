#!/usr/bin/env python3
"""Unit tests for the port-apks patch primitives and error assertions.

Run with::

    python3 -m unittest discover -s scripts/port-apks/tests
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import common  # noqa: E402

MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="test.pkg">
    <uses-feature android:glEsVersion="0x20000" android:required="true"/>
    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION"/>
    <uses-permission android:name="android.permission.INTERNET"/>
    <application android:label="test">
        <service android:name="a.Service">
            <intent-filter>
                <action android:name="android.service.wallpaper.WallpaperService"/>
            </intent-filter>
        </service>
        <service android:name="b.Service" android:exported="true">
            <intent-filter>
                <action android:name="android.service.wallpaper.WallpaperService"/>
            </intent-filter>
        </service>
        <receiver android:name="c.Receiver"/>
        <meta-data android:name="com.android.vending.splits.required" android:value="true"/>
    </application>
</manifest>
"""

APKTOOL_YML = """!!brut.androlib.meta.MetaInfo
apkFileName: test.apk
sdkInfo:
  minSdkVersion: 30
  targetSdkVersion: 30
versionInfo:
  versionCode: 30
  versionName: 11
"""


class WorkdirTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text):
        path = os.path.join(self.work, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        return path

    def read(self, rel):
        with open(os.path.join(self.work, rel), encoding="utf-8") as fh:
            return fh.read()


class RegexPatchTest(WorkdirTest):
    def test_replaces_all_sites(self):
        self.write(
            "smali/a.smali",
            "invoke-static {p1}, Landroid/os/SystemProperties;->get("
            "Ljava/lang/String;)Ljava/lang/String;\n"
            "invoke-static {p2}, Landroid/os/SystemProperties;->get("
            "Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;\n",
        )
        counts = common.apply_smali(self.work, [common.sysprop_patch(2)])
        self.assertEqual(counts, {"sysprop": 2})
        text = self.read("smali/a.smali")
        self.assertNotIn("android/os/SystemProperties", text)
        self.assertEqual(text.count("Lwallman/compat/WallmanCompat;->getSystemProperty"), 2)

    def test_count_mismatch_raises(self):
        self.write(
            "smali/a.smali",
            "invoke-static {p1}, Landroid/os/SystemProperties;->get("
            "Ljava/lang/String;)Ljava/lang/String;\n",
        )
        with self.assertRaises(common.PatchCountError) as ctx:
            common.apply_smali(self.work, [common.sysprop_patch(5)])
        self.assertEqual(ctx.exception.patch_id, "sysprop")
        self.assertEqual(ctx.exception.expected, 5)
        self.assertEqual(ctx.exception.actual, 1)

    def test_pending_intent_rewrite_leaves_no_raw_call(self):
        self.write(
            "smali/a.smali",
            "invoke-static {p1, p3, p2, p4}, Landroid/app/PendingIntent;->"
            "getActivity(Landroid/content/Context;ILandroid/content/Intent;I)"
            "Landroid/app/PendingIntent;\n",
        )
        counts = common.apply_smali(self.work, [*common.pi_patches(1)])
        self.assertEqual(counts["pi"], 1)
        self.assertNotIn("android/app/PendingIntent;->getActivity", self.read("smali/a.smali"))
        common.assert_pending_intents_clean(self.work)

    def test_pending_intent_invariant_flags_leftover(self):
        self.write(
            "smali/a.smali",
            "invoke-static {p1}, Landroid/app/PendingIntent;->getBroadcast("
            "Landroid/content/Context;ILandroid/content/Intent;I)"
            "Landroid/app/PendingIntent;\n",
        )
        with self.assertRaises(common.PatchCountError):
            common.assert_pending_intents_clean(self.work)


class ExactLineTest(WorkdirTest):
    OLD = (
        "invoke-virtual {p1, p2, p3}, Landroid/content/Context;->registerReceiver("
        "Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;)"
        "Landroid/content/Intent;"
    )
    NEW = (
        "invoke-static {p1, p2, p3}, Lwallman/compat/WallmanCompat;->"
        "registerReceiverNotExported(Landroid/content/Context;"
        "Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;)"
        "Landroid/content/Intent;"
    )

    def test_replaces_trimmed_whole_line(self):
        self.write("smali/a.smali", "    " + self.OLD + "\n")
        counts = common.apply_smali(
            self.work, [common.rr2_site("smali/a.smali", "p1, p2, p3", "NotExported")]
        )
        self.assertEqual(counts, {"rr2": 1})
        self.assertEqual(self.read("smali/a.smali"), "    " + self.NEW + "\n")

    def test_missing_line_raises(self):
        self.write("smali/a.smali", "nothing here\n")
        with self.assertRaises(common.PatchCountError):
            common.apply_smali(
                self.work,
                [common.rr2_site("smali/a.smali", "p1, p2, p3", "NotExported")],
            )


class MethodReplaceTest(WorkdirTest):
    def test_replaces_method(self):
        self.write(
            "smali/a.smali",
            ".method public foo()V\n    .locals 1\n    return-void\n.end method\n",
        )
        body = ".method public foo()V\n    .locals 0\n    return-void\n.end method"
        counts = common.apply_smali(
            self.work,
            [common.MethodReplace("foo", "smali/a.smali", "public foo()V", body)],
        )
        self.assertEqual(counts, {"foo": 1})
        self.assertIn(".locals 0", self.read("smali/a.smali"))

    def test_precondition_missing_raises(self):
        self.write(
            "smali/a.smali",
            ".method public foo()V\n    .locals 1\n    return-void\n.end method\n",
        )
        patch = common.MethodReplace(
            "foo",
            "smali/a.smali",
            "public foo()V",
            ".method public foo()V\n.end method",
            (("smali/a.smali", ".field missing:J"),),
        )
        with self.assertRaises(common.PatchCountError):
            common.apply_smali(self.work, [patch])


class ManifestTest(WorkdirTest):
    def test_add_exported_only_when_missing(self):
        self.write("AndroidManifest.xml", MANIFEST)
        counts = common.apply_manifest(self.work, [common.exported_op(1)])
        self.assertEqual(counts["exported"], 1)
        text = self.read("AndroidManifest.xml")
        self.assertIn(
            '<service android:exported="true" android:name="a.Service">', text
        )
        self.assertEqual(text.count('android:exported="true"'), 2)  # b.Service too

    def test_add_exported_count_mismatch_raises(self):
        self.write("AndroidManifest.xml", MANIFEST)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.apply_manifest(self.work, [common.exported_op(3)])
        self.assertEqual(ctx.exception.actual, 1)

    def test_remove_element_body_and_children(self):
        self.write("AndroidManifest.xml", MANIFEST)
        common.apply_manifest(
            self.work,
            [common.ManifestOp("remove_element", "a.Service", 1)],
        )
        text = self.read("AndroidManifest.xml")
        self.assertNotIn("a.Service", text)
        self.assertIn("b.Service", text)

    def test_remove_meta_and_permission(self):
        self.write("AndroidManifest.xml", MANIFEST)
        common.apply_manifest(
            self.work,
            [
                common.remove_meta("com.android.vending.splits.required"),
                common.remove_permission("android.permission.INTERNET"),
            ],
        )
        text = self.read("AndroidManifest.xml")
        self.assertNotIn("splits.required", text)
        self.assertNotIn("android.permission.INTERNET", text)

    def test_add_application_attr_insert_then_assert(self):
        self.write("AndroidManifest.xml", MANIFEST)
        counts = common.apply_manifest(self.work, [common.extract_libs_op(1)])
        self.assertEqual(counts["extract"], 1)
        self.assertIn('android:extractNativeLibs="true"', self.read("AndroidManifest.xml"))
        counts = common.apply_manifest(self.work, [common.extract_libs_op(0)])
        self.assertEqual(counts["extract"], 0)

    def test_add_application_attr_assert_missing_raises(self):
        self.write("AndroidManifest.xml", MANIFEST)
        with self.assertRaises(common.PatchCountError):
            common.apply_manifest(self.work, [common.extract_libs_op(0)])

    def test_add_permission_after(self):
        self.write("AndroidManifest.xml", MANIFEST)
        counts = common.apply_manifest(self.work, [common.coarse_op(1)])
        self.assertEqual(counts["coarse_permission"], 1)
        text = self.read("AndroidManifest.xml")
        fine = text.index("ACCESS_FINE_LOCATION")
        coarse = text.index("ACCESS_COARSE_LOCATION")
        self.assertLess(fine, coarse)
        counts = common.apply_manifest(self.work, [common.coarse_op(0)])
        self.assertEqual(counts["coarse_permission"], 0)

    def test_rename_and_set_attr(self):
        self.write("AndroidManifest.xml", MANIFEST)
        common.apply_manifest(
            self.work,
            [
                common.rename_component("c.Receiver", "d.Receiver"),
                common.set_attr_on_element(
                    "d.Receiver", "permission", "test.APPLY_SETTINGS"
                ),
            ],
        )
        text = self.read("AndroidManifest.xml")
        self.assertIn('android:name="d.Receiver"', text)
        self.assertIn('android:permission="test.APPLY_SETTINGS"', text)

    def test_set_gles_replaces_single_value(self):
        self.write("AndroidManifest.xml", MANIFEST)
        counts = common.apply_manifest(
            self.work, [common.ManifestOp("set_gles", "0x30001", 1)]
        )
        self.assertEqual(counts["gles"], 1)
        self.assertIn('android:glEsVersion="0x30001"', self.read("AndroidManifest.xml"))

    def test_add_gles_before_application(self):
        self.write(
            "AndroidManifest.xml",
            '<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n'
            '    <application android:label="x">\n    </application>\n</manifest>\n',
        )
        counts = common.apply_manifest(
            self.work, [common.ManifestOp("add_gles", "0x30000", 1)]
        )
        self.assertEqual(counts["gles"], 1)
        text = self.read("AndroidManifest.xml")
        self.assertLess(
            text.index('android:glEsVersion="0x30000"'), text.index("<application")
        )


class NetinfoAndKillTest(WorkdirTest):
    SNIPPET = (
        "    invoke-virtual {v1, v2}, Landroid/net/ConnectivityManager;->"
        "getNetworkInfo(Landroid/net/Network;)Landroid/net/NetworkInfo;\n\n"
        "    move-result-object v3\n\n"
        "    invoke-virtual {v3}, Landroid/net/NetworkInfo;->isConnected()Z\n\n"
        "    move-result v4\n\n"
        "    if-eqz v4, :cond_0\n"
    )

    def test_netinfo_guard_inserted_and_invariant_passes(self):
        self.write("smali/a.smali", self.SNIPPET)
        counts = common.apply_smali(self.work, [common.netinfo_patch(1)])
        self.assertEqual(counts, {"netinfo": 1})
        text = self.read("smali/a.smali")
        self.assertIn("if-eqz v3, :cond_0", text)
        common.assert_netinfo_guarded(self.work, 1)

    def test_kill_patch_only_touches_anchored_files(self):
        kill = (
            "\n    invoke-static {v0}, Landroid/os/Process;->"
            "killProcess(I)V\n"
        )
        self.write(
            "smali/anchored.smali",
            "// assuming deadlock and killing\n    invoke-static {}, "
            "Landroid/os/Process;->myPid()I\n    move-result v0" + kill,
        )
        self.write(
            "smali/other.smali",
            "// split install flow\n    invoke-static {v0}, "
            "Landroid/os/Process;->killProcess(I)V\n",
        )
        counts = common.apply_smali(self.work, [common.kill_patch(1)])
        self.assertEqual(counts, {"kill": 1})
        self.assertNotIn("killProcess", self.read("smali/anchored.smali"))
        self.assertIn("killProcess", self.read("smali/other.smali"))
        common.assert_kill_removed(self.work)

    def test_loc_patch(self):
        self.write(
            "smali/a.smali",
            "    const-string v0, \"android.permission.ACCESS_FINE_LOCATION\"\n\n"
            "    filled-new-array {v0}, [Ljava/lang/String;\n\n"
            "    move-result-object v0\n",
        )
        counts = common.apply_smali(
            self.work, [common.loc_patch("smali/a.smali")]
        )
        self.assertEqual(counts, {"loc": 1})
        text = self.read("smali/a.smali")
        self.assertIn("WallmanCompat;->locationPermissions", text)
        self.assertNotIn("filled-new-array", text)


class ResWriteTest(WorkdirTest):
    XML = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<wallpaper android:thumbnail="@drawable/preview"\n'
        '  xmlns:android="http://schemas.android.com/apk/res/android" />\n'
    )

    def test_strings_append(self):
        self.write("res/values/strings.xml", "<resources>\n</resources>\n")
        counts = common.apply_res(self.work, [COMMON_STRINGS_PATCH], {})
        self.assertEqual(counts, {"strings": 1})
        self.assertIn("wallpaper_author", self.read("res/values/strings.xml"))

    def test_thumbnail_assertion_passes(self):
        self.write("res/xml/wallpaper.xml", self.XML)
        new = self.XML.replace(
            'android:thumbnail="@drawable/preview"',
            'android:thumbnail="@drawable/preview"\n    android:author="x"',
        )
        common.apply_res(self.work, [], {"res/xml/wallpaper.xml": new})
        self.assertIn("android:author", self.read("res/xml/wallpaper.xml"))

    def test_thumbnail_assertion_fails(self):
        self.write("res/xml/wallpaper.xml", self.XML)
        new = self.XML.replace("preview", "other")
        with self.assertRaises(common.PatchCountError):
            common.apply_res(self.work, [], {"res/xml/wallpaper.xml": new})


COMMON_STRINGS_PATCH = common.RegexPatch(
    "strings",
    "res/values/strings.xml",
    r"</resources>",
    '    <string name="wallpaper_author">trzpro</string>\n</resources>',
    expect=1,
)


class SdkVersionTest(WorkdirTest):
    def test_sets_target_min_version_and_name(self):
        self.write("apktool.yml", APKTOOL_YML)
        min_sdk, name = common.set_sdk_and_version(self.work, 28, 31)
        self.assertEqual(min_sdk, 28)
        self.assertEqual(name, "11 wallman.1")
        text = self.read("apktool.yml")
        self.assertIn("targetSdkVersion: '36'", text)
        self.assertIn("minSdkVersion: '28'", text)
        self.assertIn("versionCode: 31", text)
        self.assertIn("versionName: '11 wallman.1'", text)

    def test_wrong_version_code_raises(self):
        self.write("apktool.yml", APKTOOL_YML)
        with self.assertRaises(common.PatchCountError):
            common.set_sdk_and_version(self.work, None, 40)

    def test_parenthesised_name_is_quoted(self):
        self.write(
            "apktool.yml",
            "sdkInfo:\n  minSdkVersion: 28\n  targetSdkVersion: 29\n"
            "versionInfo:\n  versionCode: 5\n  versionName: 1.4 (6811420)\n",
        )
        _min, name = common.set_sdk_and_version(self.work, None, 6)
        self.assertEqual(name, "1.4 (6811420) wallman.1")
        self.assertIn("versionName: '1.4 (6811420) wallman.1'", self.read("apktool.yml"))


class FilesAndErrorsTest(WorkdirTest):
    def test_iter_files_sorted(self):
        self.write("smali/b.smali", "")
        self.write("smali/a.smali", "")
        self.write("smali_classes2/c.smali", "")
        self.write("res/x.xml", "")
        files = common.iter_files(self.work, "smali*/**/*.smali")
        rels = [os.path.relpath(path, self.work) for path in files]
        self.assertEqual(rels, sorted(rels))
        self.assertIn("smali/a.smali", rels)
        self.assertIn("smali_classes2/c.smali", rels)

    def test_patch_count_error_attributes(self):
        error = common.PatchCountError("pi", 7, 5, {"smali/a.smali": 5})
        self.assertEqual(error.patch_id, "pi")
        self.assertEqual(error.expected, 7)
        self.assertEqual(error.actual, 5)
        self.assertIn("smali/a.smali", str(error))

    def test_verify_error_attributes(self):
        error = common.VerifyError("1 zipalign -c", "P")
        self.assertEqual(error.step, "1 zipalign -c")
        self.assertEqual(error.pack, "P")

    def test_sha256(self):
        path = self.write("x.bin", "abc")
        self.assertEqual(
            common.file_sha256(path),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )


SHADER_REL = "smali_classes2/com/badlogic/gdx/graphics/glutils/ShaderProgram.smali"
SP = "Lcom/badlogic/gdx/graphics/glutils/ShaderProgram;"

# Shape of libGDX ShaderProgram as decoded from P1-P5: <clinit> sets pedantic from v0,
# then reuses v0 (== 1) as the size of intbuf.
SHADER_SMALI = (
    ".class public " + SP + "\n"
    ".super Ljava/lang/Object;\n\n"
    ".field public static pedantic:Z\n\n"
    ".method static constructor <clinit>()V\n"
    "    .locals 2\n\n"
    "    .line 86\n"
    "    const/4 v0, 0x1\n\n"
    "    sput-boolean v0, " + SP + "->pedantic:Z\n\n"
    "    .line 90\n"
    '    const-string v1, ""\n\n'
    "    .line 263\n"
    "    invoke-static {v0}, Lcom/badlogic/gdx/utils/BufferUtils;->newIntBuffer(I)Ljava/nio/IntBuffer;\n\n"
    "    return-void\n"
    ".end method\n\n"
    ".method private fetchUniformLocation(Ljava/lang/String;)I\n"
    "    .locals 1\n\n"
    "    .line 298\n"
    "    sget-boolean v0, " + SP + "->pedantic:Z\n\n"
    "    invoke-virtual {p0, p1, v0}, " + SP + "->fetchUniformLocation(Ljava/lang/String;Z)I\n\n"
    "    move-result v0\n\n"
    "    return v0\n"
    ".end method\n\n"
    ".method public fetchUniformLocation(Ljava/lang/String;Z)I\n"
    "    .locals 5\n"
    "    const-string v4, \"no uniform with name \\'\"\n"
    "    return v3\n"
    ".end method\n"
)

# Shape of the R8-obfuscated copy in P (smali/vy.smali): encoded `= true` initialiser.
OBF_SHADER_SMALI = (
    ".class public Lvy;\n"
    ".super Ljava/lang/Object;\n\n"
    ".field public static a:Z = true\n\n"
    ".field public static b:Ljava/lang/String; = \"\"\n\n"
    ".method private d(Ljava/lang/String;)I\n"
    "    .locals 1\n\n"
    "    .line 298\n"
    "    sget-boolean v0, Lvy;->a:Z\n\n"
    "    invoke-virtual {p0, p1, v0}, Lvy;->a(Ljava/lang/String;Z)I\n\n"
    "    move-result p1\n\n"
    "    return p1\n"
    ".end method\n\n"
    ".method public a(Ljava/lang/String;Z)I\n"
    "    .locals 3\n"
    "    const-string v1, \"no uniform with name \\'\"\n"
    "    return v1\n"
    ".end method\n"
)


class PedanticTest(WorkdirTest):
    """Adreno 830 dead-uniform crash: ShaderProgram.pedantic must be false."""

    def test_clinit_form_sets_false_and_restores_register(self):
        self.write(SHADER_REL, SHADER_SMALI)
        counts = common.apply_smali(self.work, common.pedantic_patch())
        self.assertEqual(counts, {"pedantic": 1})
        text = self.read(SHADER_REL)
        self.assertIn(
            "    const/4 v0, 0x0\n\n    sput-boolean v0, " + SP + "->pedantic:Z\n\n"
            "    const/4 v0, 0x1\n",
            text,
        )
        # v0 is still 1 when <clinit> sizes intbuf.
        before_buffer = text.split("BufferUtils;->newIntBuffer")[0]
        self.assertEqual(re.findall(r"const/4 v0, (0x\d)", before_buffer)[-1], "0x1")
        common.assert_pedantic_off(self.work)

    def test_field_form_rewrites_obfuscated_initialiser(self):
        self.write("smali/vy.smali", OBF_SHADER_SMALI)
        counts = common.apply_smali(
            self.work, common.pedantic_patch(clinit=0, field_init=1)
        )
        self.assertEqual(counts, {"pedantic": 1})
        text = self.read("smali/vy.smali")
        self.assertIn(".field public static a:Z = false\n", text)
        self.assertIn('.field public static b:Ljava/lang/String; = ""\n', text)
        common.assert_pedantic_off(self.work)

    def test_count_mismatch_raises(self):
        self.write(SHADER_REL, SHADER_SMALI)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.apply_smali(self.work, common.pedantic_patch(clinit=0, field_init=1))
        self.assertEqual(ctx.exception.patch_id, "pedantic")
        self.assertEqual(ctx.exception.expected, 0)
        self.assertEqual(ctx.exception.actual, 1)

    def test_missing_shader_program_raises(self):
        self.write("smali/a.smali", ".class public La;\n")
        with self.assertRaises(common.PatchCountError):
            common.apply_smali(self.work, common.pedantic_patch())
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_pedantic_off(self.work)
        self.assertEqual(ctx.exception.patch_id, "post:pedantic")

    def test_invariant_flags_unpatched_clinit(self):
        self.write(SHADER_REL, SHADER_SMALI)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_pedantic_off(self.work)
        self.assertEqual(ctx.exception.patch_id, "post:pedantic")

    def test_invariant_flags_unpatched_field_initialiser(self):
        self.write("smali/vy.smali", OBF_SHADER_SMALI)
        with self.assertRaises(common.PatchCountError):
            common.assert_pedantic_off(self.work)

    def test_invariant_flags_runtime_override_elsewhere(self):
        self.write(SHADER_REL, SHADER_SMALI)
        common.apply_smali(self.work, common.pedantic_patch())
        self.write(
            "smali_classes2/com/example/Wallpaper.smali",
            ".class public Lcom/example/Wallpaper;\n"
            ".method public create()V\n"
            "    .locals 1\n"
            "    const/4 v0, 0x1\n"
            "    sput-boolean v0, " + SP + "->pedantic:Z\n"
            "    return-void\n"
            ".end method\n",
        )
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_pedantic_off(self.work)
        self.assertIn("smali_classes2/com/example/Wallpaper.smali", ctx.exception.files)

    def test_invariant_flags_label_between_const_and_store(self):
        self.write(SHADER_REL, SHADER_SMALI)
        common.apply_smali(self.work, common.pedantic_patch())
        text = self.read(SHADER_REL).replace(
            "    const/4 v0, 0x0\n\n    sput-boolean",
            "    const/4 v0, 0x0\n\n    :cond_0\n    sput-boolean",
        )
        self.write(SHADER_REL, text)
        with self.assertRaises(common.PatchCountError):
            common.assert_pedantic_off(self.work)

    def test_every_libgdx_pack_runs_the_patch_and_invariant(self):
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import port_group1
        import port_group2

        by_name = {cfg.name: cfg for cfg in port_group1.PACKS + port_group2.PACKS}
        self.assertEqual(set(common.LIBGDX_PACKS), {"P", "P1", "P2", "P3", "P4", "P4a", "P5"})
        for name, cfg in by_name.items():
            ids = [getattr(patch, "id", None) for patch in cfg.smali]
            if name in common.LIBGDX_PACKS:
                self.assertEqual(cfg.expect.get("pedantic"), 1, name)
                self.assertEqual(ids.count("pedantic"), 2, name)
            else:
                self.assertNotIn("pedantic", cfg.expect, name)
                self.assertNotIn("pedantic", ids, name)


class ManifestJsonTest(WorkdirTest):
    META = {"generated": "now", "signer_cert_sha256": "ab"}

    def entry(self, name, size):
        return {name: {"file": name + ".apk", "size": size, "sha256": "x" * 64}}

    def test_subset_run_keeps_other_packs(self):
        path = os.path.join(self.work, "ported", "manifest.json")
        everything = {}
        for name in common.CATALOGUE_PACKS:
            everything.update(self.entry(name, 1))
        common.merge_manifest_json(path, everything, self.META, full_run=True)
        payload = common.merge_manifest_json(
            path, self.entry("P2", 2), {"generated": "later"}, full_run=False
        )
        self.assertEqual(set(payload["packs"]), set(common.CATALOGUE_PACKS))
        self.assertEqual(payload["packs"]["P2"]["size"], 2)
        self.assertEqual(payload["packs"]["P6_EXT"]["size"], 1)
        self.assertEqual(payload["signer_cert_sha256"], "ab")
        self.assertEqual(payload["generated"], "later")

    def test_full_run_needs_the_whole_catalogue(self):
        self.assertEqual(len(common.CATALOGUE_PACKS), 10)
        self.assertTrue(common.is_full_run(list(common.CATALOGUE_PACKS)))
        # A group script run without --packs builds only its own packs.
        self.assertFalse(common.is_full_run(["P", "P1", "P2", "P3"]))
        self.assertFalse(common.is_full_run(["P4", "P4a", "P5", "P6", "P6_EXT", "PFOLD"]))
        self.assertFalse(common.is_full_run(["P", "P1", "P2", "P3", "P4", "P4a", "P5"]))

    def test_full_run_drops_stale_entries(self):
        path = os.path.join(self.work, "ported", "manifest.json")
        common.merge_manifest_json(path, self.entry("OLD", 1), self.META, full_run=False)
        payload = common.merge_manifest_json(path, self.entry("P", 3), self.META, full_run=True)
        self.assertEqual(set(payload["packs"]), {"P"})


class BadgingTest(unittest.TestCase):
    def test_parses_badging_fields(self):
        text = (
            "package: name='com.trzpro.pixelfold' versionCode='2098181' "
            "versionName='1.0 wallman.1' platformBuildVersionName='6.0'\n"
            "minSdkVersion:'28'\n"
            "targetSdkVersion:'36'\n"
            "uses-permission: name='android.permission.INTERNET'\n"
        )
        info = common._parse_badging(text)
        self.assertEqual(info["package"], "com.trzpro.pixelfold")
        self.assertEqual(info["versionCode"], 2098181)
        self.assertEqual(info["minSdk"], 28)
        self.assertEqual(info["targetSdk"], 36)
        self.assertIn("android.permission.INTERNET", info["permissions"])


# --------------------------------------------------------------------------------------
# §A5.12 P4 GPSTracker 60 s / 100 m
# --------------------------------------------------------------------------------------

GPS_REL = "smali_classes3/com/breel/wallpapers19/compass/sensors/GPSTracker.smali"

GPS_RAW = (
    "    const-wide/16 v2, 0x1\n"
    "\n"
    "    const/4 v4, 0x0\n"
    "\n"
    '    const-string v1, "gps"\n'
    "\n"
    "    move-object v5, p0\n"
    "\n"
    "    invoke-virtual/range {v0 .. v5}, Landroid/location/LocationManager;->"
    "requestLocationUpdates(Ljava/lang/String;JFLandroid/location/LocationListener;)V\n"
)


class GpsIntervalTest(WorkdirTest):
    def test_patch_rewrites_both_literals_and_invariant_passes(self):
        self.write(GPS_REL, GPS_RAW)
        counts = common.apply_smali(self.work, [common.gps_interval_patch(expect=1)])
        self.assertEqual(counts, {"gps": 1})
        text = self.read(GPS_REL)
        self.assertIn("const-wide/32 v2, 0xea60", text)
        self.assertIn("const/high16 v4, 0x42c80000", text)
        self.assertNotIn("const-wide/16 v2, 0x1", text)
        self.assertEqual(common.assert_gps_throttled(self.work, GPS_REL, 1), {})

    def test_invariant_flags_unpatched_interval(self):
        self.write(GPS_REL, GPS_RAW)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_gps_throttled(self.work, GPS_REL, 1)
        self.assertEqual(ctx.exception.patch_id, "post:gps")

    def test_invariant_flags_alternative_overload(self):
        self.write(
            GPS_REL,
            "    invoke-virtual {v0, v1, v2, v3, v4}, Landroid/location/"
            "LocationManager;->requestLocationUpdates(Ljava/lang/String;JFLandroid/"
            "location/LocationListener;)V\n",
        )
        with self.assertRaises(common.PatchCountError):
            common.assert_gps_throttled(self.work, GPS_REL, 1)

    def test_register_slot_mismatch_raises(self):
        # minDistance in v3 instead of v4: the wide minTime pair would alias it.
        self.write(GPS_REL, GPS_RAW.replace("const/4 v4, 0x0", "const/4 v3, 0x0"))
        with self.assertRaises(common.PatchCountError) as ctx:
            common.apply_smali(self.work, [common.gps_interval_patch(expect=1)])
        self.assertEqual(ctx.exception.patch_id, "gps:registers")


# --------------------------------------------------------------------------------------
# §A5.14 60 Hz frame-rate vote on WallpaperService.Engine surfaces
# --------------------------------------------------------------------------------------

ENGINE_REL = "smali/com/example/WallpaperEngine.smali"
HELPER_REL = "smali/wallman/compat/WallmanCompat.smali"

ENGINE_SMALI = (
    ".class public Lcom/example/WallpaperEngine;\n"
    ".super Landroid/service/wallpaper/WallpaperService$Engine;\n\n"
    ".method public onSurfaceCreated(Landroid/view/SurfaceHolder;)V\n"
    "    .locals 1\n\n"
    "    .line 20\n"
    "    return-void\n"
    ".end method\n\n"
    ".method public onSurfaceChanged(Landroid/view/SurfaceHolder;III)V\n"
    "    .locals 1\n\n"
    "    .line 24\n"
    "    return-void\n"
    ".end method\n"
)

HELPER_SMALI = (
    ".class public Lwallman/compat/WallmanCompat;\n"
    ".super Ljava/lang/Object;\n\n"
    ".method public static capFrameRate(Landroid/view/SurfaceHolder;)V\n"
    "    .registers 4\n"
    "    const/high16 v1, 0x42700000    # 60.0f\n"
    "    invoke-virtual {v0, v1}, Landroid/view/Surface;->setFrameRate(FI)V\n"
    "    return-void\n"
    ".end method\n"
)


class FrameRateCapTest(WorkdirTest):
    def setUp(self):
        super().setUp()
        self.write(HELPER_REL, HELPER_SMALI)

    def test_patch_calls_helper_first_in_both_callbacks(self):
        self.write(ENGINE_REL, ENGINE_SMALI)
        counts = common.apply_smali(self.work, [common.framerate_patch(2)])
        self.assertEqual(counts, {"framerate": 2})
        text = self.read(ENGINE_REL)
        self.assertEqual(
            text.count("Lwallman/compat/WallmanCompat;->capFrameRate(Landroid/view/SurfaceHolder;)V"),
            2,
        )
        # The call is the first instruction of each method, before `.line 20`.
        created = text.split(".method public onSurfaceCreated")[1].split(".end method")[0]
        self.assertLess(
            created.index("capFrameRate"), created.index("return-void")
        )
        self.assertEqual(common.assert_frame_rate_capped(self.work, 2), {})

    def test_unpatched_callback_fails_invariant(self):
        self.write(ENGINE_REL, ENGINE_SMALI)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_frame_rate_capped(self.work, 2)
        self.assertEqual(ctx.exception.patch_id, "post:framerate")
        self.assertEqual(ctx.exception.expected, 2)
        self.assertEqual(ctx.exception.actual, 0)

    def test_count_mismatch_raises(self):
        self.write(ENGINE_REL, ENGINE_SMALI)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.apply_smali(self.work, [common.framerate_patch(4)])
        self.assertEqual(ctx.exception.patch_id, "framerate")
        self.assertEqual(ctx.exception.actual, 2)

    def test_deeper_subclass_must_call_super(self):
        self.write(ENGINE_REL, ENGINE_SMALI)
        common.apply_smali(self.work, [common.framerate_patch(2)])
        self.write(
            "smali/com/example/SubEngine.smali",
            ".class public Lcom/example/SubEngine;\n"
            ".super Lcom/example/WallpaperEngine;\n\n"
            ".method public onSurfaceCreated(Landroid/view/SurfaceHolder;)V\n"
            "    .locals 1\n"
            "    return-void\n"
            ".end method\n",
        )
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_frame_rate_capped(self.work, 2)
        self.assertIn("smali/com/example/SubEngine.smali", ctx.exception.files)

    def test_helper_must_actually_set_the_frame_rate(self):
        self.write(ENGINE_REL, ENGINE_SMALI)
        common.apply_smali(self.work, [common.framerate_patch(2)])
        self.write(HELPER_REL, HELPER_SMALI.replace("setFrameRate(FI)V", "frameRate(FI)V"))
        with self.assertRaises(common.PatchCountError):
            common.assert_frame_rate_capped(self.work, 2)


# --------------------------------------------------------------------------------------
# §A5.15 libGDX keeps its EGL context on pause (already upstream: assert, not patch)
# --------------------------------------------------------------------------------------

ANDROID_GRAPHICS_REL = (
    "smali_classes2/com/badlogic/gdx/backends/android/AndroidGraphics.smali"
)
GLSV20_REL = (
    "smali_classes2/com/badlogic/gdx/backends/android/surfaceview/GLSurfaceView20.smali"
)
ANDROID_GRAPHICS_SMALI = (
    ".class public Lcom/badlogic/gdx/backends/android/AndroidGraphics;\n"
    ".super Ljava/lang/Object;\n\n"
    ".field protected view:Landroid/view/View;\n\n"
    ".method public constructor <init>(Landroid/content/Context;)V\n"
    "    .locals 2\n\n"
    "    new-instance v0, Landroid/view/SurfaceView;\n\n"
    "    iput-object v0, p0, Lcom/badlogic/gdx/backends/android/AndroidGraphics;"
    "->view:Landroid/view/View;\n\n"
    "    invoke-virtual {p0}, Lcom/badlogic/gdx/backends/android/AndroidGraphics;->j()V\n\n"
    "    return-void\n"
    ".end method\n\n"
    ".method protected j()V\n"
    "    .locals 4\n\n"
    "    .line 302\n"
    '    const-string v0, "setPreserveEGLContextOnPause"\n\n'
    "    const/4 v1, 0x1\n\n"
    "    invoke-static {v1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;\n\n"
    "    move-result-object v2\n\n"
    "    instance-of v3, p0, Lcom/badlogic/gdx/backends/android/surfaceview/"
    "GLSurfaceView20;\n\n"
    "    invoke-virtual {v2}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;)"
    "Ljava/lang/Object;\n\n"
    "    return-void\n"
    ".end method\n"
)
GLSV20_SMALI = (
    ".class public Lcom/badlogic/gdx/backends/android/surfaceview/GLSurfaceView20;\n"
    ".super Landroid/opengl/GLSurfaceView;\n"
)


class EglPreserveTest(WorkdirTest):
    def setUp(self):
        super().setUp()
        self.write(ANDROID_GRAPHICS_REL, ANDROID_GRAPHICS_SMALI)
        self.write(GLSV20_REL, GLSV20_SMALI)

    def test_upstream_shape_passes(self):
        self.assertEqual(common.assert_egl_preserved(self.work), {"egl_preserve": 1})

    def test_direct_second_setter_fails(self):
        self.write(
            "smali_classes3/com/example/Wall.smali",
            ".class public Lcom/example/Wall;\n"
            ".method public a()V\n"
            "    .locals 1\n"
            "    invoke-virtual {v0, v1}, Landroid/opengl/GLSurfaceView;"
            "->setPreserveEGLContextOnPause(Z)V\n"
            "    return-void\n"
            ".end method\n",
        )
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_egl_preserved(self.work)
        self.assertIn("direct setter", str(ctx.exception))

    def test_false_instead_of_true_fails(self):
        self.write(
            ANDROID_GRAPHICS_REL,
            ANDROID_GRAPHICS_SMALI.replace("const/4 v1, 0x1", "const/4 v1, 0x0"),
        )
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_egl_preserved(self.work)
        self.assertIn("true", str(ctx.exception))

    def test_constructor_must_call_it_after_storing_the_view(self):
        self.write(
            ANDROID_GRAPHICS_REL,
            ANDROID_GRAPHICS_SMALI.replace(
                "    iput-object v0, p0, Lcom/badlogic/gdx/backends/android/AndroidGraphics;"
                "->view:Landroid/view/View;\n\n"
                "    invoke-virtual {p0}, Lcom/badlogic/gdx/backends/android/AndroidGraphics;->j()V\n",
                "    invoke-virtual {p0}, Lcom/badlogic/gdx/backends/android/AndroidGraphics;->j()V\n\n"
                "    iput-object v0, p0, Lcom/badlogic/gdx/backends/android/AndroidGraphics;"
                "->view:Landroid/view/View;\n",
            ),
        )
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_egl_preserved(self.work)
        self.assertIn("constructor", str(ctx.exception))


# --------------------------------------------------------------------------------------
# §A5.16 P1/P3 satellite clouds fetch over https
# --------------------------------------------------------------------------------------

CLOUDS_REL = "smali_classes2/com/breel/wallpapers/weather/CloudsProvider$CloudUpdatingTask.smali"
CLOUDS_ROOT = '    const-string v9, "https://mw1.google.com/mw-weather/clouds-cubemap/root.json"\n'

# P1: both operands are written right before the replace call.
CLOUDS_P1 = (
    ".class public Lcom/x/CloudsProvider$CloudUpdatingTask;\n\n"
    ".method public doInBackground()V\n"
    "    .locals 4\n\n"
    + CLOUDS_ROOT
    + "\n"
    '    const-string v0, "http://"\n\n'
    '    const-string v1, "https://"\n\n'
    "    invoke-virtual {v2, v0, v1}, Ljava/lang/String;->replace(Ljava/lang/CharSequence;"
    "Ljava/lang/CharSequence;)Ljava/lang/String;\n\n"
    "    return-void\n"
    ".end method\n"
)

# P3: "http://" is set earlier in the method and the same pair is guarded by startsWith.
CLOUDS_P3 = (
    ".class public Lcom/x/CloudsProvider$CloudUpdatingTask;\n\n"
    ".method public doInBackground()V\n"
    "    .locals 4\n\n"
    '    const-string v0, "http://"\n\n'
    "    :cond_0\n"
    + CLOUDS_ROOT
    + "\n"
    "    invoke-virtual {v10, v0}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z\n\n"
    '    const-string v2, "https://"\n\n'
    "    invoke-virtual {v10, v0, v2}, Ljava/lang/String;->replace(Ljava/lang/CharSequence;"
    "Ljava/lang/CharSequence;)Ljava/lang/String;\n\n"
    "    return-void\n"
    ".end method\n"
)


class CloudsHttpsTest(WorkdirTest):
    def test_p1_form_counts_one_rewrite(self):
        self.write(CLOUDS_REL, CLOUDS_P1)
        self.assertEqual(common.count_https_rewrites(self.read(CLOUDS_REL)), 1)
        self.assertEqual(common.assert_clouds_https(self.work, 1), {"clouds_https": 1})

    def test_p3_form_counts_one_rewrite(self):
        self.write(CLOUDS_REL, CLOUDS_P3)
        self.assertEqual(common.count_https_rewrites(self.read(CLOUDS_REL)), 1)
        self.assertEqual(common.clouds_check(1)(self.work), {"clouds_https": 1})

    def test_plain_http_fetch_counts_zero(self):
        self.write(
            CLOUDS_REL,
            ".class public Lcom/x/CloudsProvider$CloudUpdatingTask;\n\n"
            ".method public doInBackground()V\n"
            "    .locals 2\n\n"
            + CLOUDS_ROOT
            + "\n"
            "    return-void\n"
            ".end method\n",
        )
        self.assertEqual(common.assert_clouds_https(self.work, 0), {"clouds_https": 0})
        with self.assertRaises(common.PatchCountError):
            common.assert_clouds_https(self.work, 1)

    def test_missing_root_json_fails(self):
        self.write(CLOUDS_REL, CLOUDS_P1.replace("root.json", "other.json"))
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_clouds_https(self.work, 1)
        self.assertEqual(ctx.exception.patch_id, "post:clouds_https:root")

    def test_more_than_one_task_fails(self):
        self.write(CLOUDS_REL, CLOUDS_P1)
        self.write("smali_classes3/com/breel/wallpapers18/weather/"
                   "CloudsProvider$CloudUpdatingTask.smali", CLOUDS_P1)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_clouds_https(self.work, 1)
        self.assertEqual(ctx.exception.patch_id, "post:clouds_https")


class OptimizationEdgeTest(WorkdirTest):
    """Edge cases of §A5.12, §A5.14 and §A5.15 beyond the happy paths above."""

    def test_gps_both_providers_patched_and_asserted(self):
        network = GPS_RAW.replace('"gps"', '"network"').replace("v0 .. v5", "v6 .. v11")
        network = network.replace("v2,", "v8,").replace("v4,", "v10,").replace("v1,", "v7,")
        network = network.replace("move-object v5", "move-object v11")
        self.write(GPS_REL, GPS_RAW + "\n" + network)
        self.assertEqual(common.apply_smali(self.work, [common.gps_interval_patch(expect=2)]), {"gps": 2})
        self.assertEqual(common.assert_gps_throttled(self.work, GPS_REL, 2), {})
        with self.assertRaises(common.PatchCountError):
            common.assert_gps_throttled(self.work, GPS_REL, 1)

    def test_gps_slot_overwritten_after_the_patch_fails(self):
        self.write(GPS_REL, GPS_RAW)
        common.apply_smali(self.work, [common.gps_interval_patch(expect=1)])
        text = self.read(GPS_REL).replace("    move-object v5, p0\n", "    move-object v5, p0\n    const/4 v4, 0x0\n")
        self.write(GPS_REL, text)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_gps_throttled(self.work, GPS_REL, 1)
        self.assertEqual(ctx.exception.files, {GPS_REL: 1})

    def test_framerate_patch_ignores_classes_that_are_not_engines(self):
        self.write(HELPER_REL, HELPER_SMALI)
        self.write(ENGINE_REL, ENGINE_SMALI)
        self.write(
            "smali/com/example/Other.smali",
            ENGINE_SMALI.replace("Lcom/example/WallpaperEngine;", "Lcom/example/Other;").replace(
                "Landroid/service/wallpaper/WallpaperService$Engine;", "Ljava/lang/Object;"
            ),
        )
        self.assertEqual(common.apply_smali(self.work, [common.framerate_patch(2)]), {"framerate": 2})
        self.assertNotIn("capFrameRate", self.read("smali/com/example/Other.smali"))
        self.assertEqual(common.assert_frame_rate_capped(self.work, 2), {})

    def test_stray_framerate_call_outside_the_callbacks_fails(self):
        self.write(HELPER_REL, HELPER_SMALI)
        self.write(ENGINE_REL, ENGINE_SMALI)
        common.apply_smali(self.work, [common.framerate_patch(2)])
        self.write(
            "smali/com/example/Stray.smali",
            ".class public Lcom/example/Stray;\n.super Ljava/lang/Object;\n"
            "    " + common.FRAMERATE_CALL + "\n",
        )
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_frame_rate_capped(self.work, 2)
        self.assertEqual(ctx.exception.patch_id, "post:framerate")

    def test_framerate_deeper_subclass_calling_super_passes(self):
        self.write(HELPER_REL, HELPER_SMALI)
        self.write(ENGINE_REL, ENGINE_SMALI)
        common.apply_smali(self.work, [common.framerate_patch(2)])
        self.write(
            "smali/com/example/SubEngine.smali",
            ".class public Lcom/example/SubEngine;\n"
            ".super Lcom/example/WallpaperEngine;\n\n"
            ".method public onSurfaceCreated(Landroid/view/SurfaceHolder;)V\n"
            "    .locals 1\n"
            "    invoke-super {p0, p1}, Lcom/example/WallpaperEngine;->onSurfaceCreated("
            "Landroid/view/SurfaceHolder;)V\n"
            "    return-void\n"
            ".end method\n",
        )
        self.assertEqual(common.assert_frame_rate_capped(self.work, 2), {})

    def test_egl_without_the_reflective_call_fails(self):
        self.write(GLSV20_REL, GLSV20_SMALI)
        self.write(ANDROID_GRAPHICS_REL, ANDROID_GRAPHICS_SMALI.replace("setPreserveEGLContextOnPause", "other"))
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_egl_preserved(self.work)
        self.assertEqual((ctx.exception.patch_id, ctx.exception.actual), ("post:egl_preserve", 0))

    def test_egl_view_not_a_glsurfaceview_fails(self):
        self.write(ANDROID_GRAPHICS_REL, ANDROID_GRAPHICS_SMALI)
        self.write(GLSV20_REL, GLSV20_SMALI.replace("Landroid/opengl/GLSurfaceView;", "Landroid/view/SurfaceView;"))
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_egl_preserved(self.work)
        self.assertIn("GLSurfaceView20 super", str(ctx.exception))


# --------------------------------------------------------------------------------------
# §A5.17 wind and storm feeds from the WallMan live-weather branch
# --------------------------------------------------------------------------------------

WIND_P2 = """.class public Lcom/breel/wallpapers/weather/WindVectorField;
.super Ljava/lang/Object;

.field private static final PROXY_SERVER_URL:Ljava/lang/String; = "https://www.gstatic.com/pixel/livewallpaper/windy/"

.method public static requestGribUpdate(Lx;Ljava/lang/String;Landroid/content/Context;)V
    .locals 21

    .line 87
    const/16 v0, 0xa

    invoke-virtual {v14, v0}, Landroid/icu/util/Calendar;->get(I)I

    move-result v0

    .line 88
    .local v0, "hour":I
    rem-int/lit8 v1, v0, 0x6

    const-string v1, "wind_field_"

    const-string v1, "https://www.gstatic.com/pixel/livewallpaper/windy/"

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    return-void
.end method
"""

# R8 form (P, smali/ccx.smali): `.line` between the const and the call, no named fields.
WIND_P = """.class public final Lccx;
.super Ljava/lang/Object;

.method public static a(Lccx$a;Ljava/lang/String;Landroid/content/Context;)V
    .locals 12

    const/16 v1, 0xa

    .line 87
    invoke-virtual {v0, v1}, Landroid/icu/util/Calendar;->get(I)I

    move-result v1

    .line 88
    rem-int/lit8 v2, v1, 0x6

    const-string v1, "wind_field_"

    const-string v2, "https://www.gstatic.com/pixel/livewallpaper/windy/"

    return-void
.end method
"""

STORMS_TASK = """.class Lcom/breel/wallpapers/weather/StormsProvider$StormsUpdatingTask;
.super Landroid/os/AsyncTask;

.method private downloadFile(Ljava/lang/String;Ljava/lang/String;)Ljava/io/File;
    .locals 12
    const-string v8, "https://www.gstatic.com/pixel/livewallpaper/temp/storm_locations.compressed"

    invoke-virtual {p1, v8}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    return-object v2
.end method

.method protected varargs doInBackground([Ljava/lang/Void;)Ljava/lang/Integer;
    .locals 4
    const-string v0, "https://www.gstatic.com/pixel/livewallpaper/myworld/storm_locations"

    const-string v1, "storms_tmp.pb"
    return-object v1
.end method
"""

STORMS_PROVIDER = """.class public Lcom/breel/wallpapers/weather/StormsProvider;
.super Ljava/lang/Object;

.field private static final STORMS_URL:Ljava/lang/String; = "https://www.gstatic.com/pixel/livewallpaper/myworld/storm_locations"

.field private static final STORMS_URL_COMPRESSED:Ljava/lang/String; = "https://www.gstatic.com/pixel/livewallpaper/temp/storm_locations.compressed"
"""

INTERNET_MANIFEST = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="t">\n'
    '    <uses-permission android:name="android.permission.INTERNET"/>\n'
    '    <application android:label="x">\n    </application>\n'
    "</manifest>\n"
)


class LiveFeedsTest(WorkdirTest):
    WIND = "smali_classes2/com/breel/wallpapers/weather/WindVectorField.smali"
    TASK = "smali_classes2/com/breel/wallpapers/weather/StormsProvider$StormsUpdatingTask.smali"
    PROVIDER = "smali_classes2/com/breel/wallpapers/weather/StormsProvider.smali"

    def setUp(self):
        super().setUp()
        self.write("AndroidManifest.xml", INTERNET_MANIFEST)

    def p2(self):
        self.write(self.WIND, WIND_P2)
        self.write(self.TASK, STORMS_TASK)
        self.write(self.PROVIDER, STORMS_PROVIDER)
        return common.apply_smali(self.work, [
            common.wind_url_patch(1), common.wind_hour_patch(1),
            common.storms_url_patch(1), common.feed_consts_patch(2),
        ])

    def test_base_is_the_https_live_weather_branch(self):
        self.assertEqual(
            common.LIVE_WEATHER_BASE,
            "https://raw.githubusercontent.com/marcoslor/WallManAssets/live-weather/",
        )
        self.assertEqual(common.LIVE_STORMS_URL, common.LIVE_WEATHER_BASE + "storm_locations")

    def test_p2_form_rewrites_wind_base_hour_storms_and_constants(self):
        counts = self.p2()
        self.assertEqual(
            counts, {"wind_url": 1, "wind_hour": 1, "storms_url": 1, "feed_consts": 2}
        )
        wind = self.read(self.WIND)
        self.assertIn('    const-string v1, "%s"\n' % common.LIVE_WEATHER_BASE, wind)
        self.assertIn("    const/16 v0, 0xb    # Calendar.HOUR_OF_DAY (was HOUR)\n", wind)
        self.assertNotIn("0xa\n", wind)
        self.assertIn('PROXY_SERVER_URL:Ljava/lang/String; = "%s"' % common.LIVE_WEATHER_BASE, wind)
        task = self.read(self.TASK)
        self.assertIn('const-string v0, "%s"' % common.LIVE_STORMS_URL, task)
        # The compressed URL is only an equals() check: left exactly as it was.
        self.assertIn('"%s"' % common.GSTATIC_STORMS_COMPRESSED, task)
        provider = self.read(self.PROVIDER)
        self.assertIn('STORMS_URL:Ljava/lang/String; = "%s"' % common.LIVE_STORMS_URL, provider)
        self.assertIn('STORMS_URL_COMPRESSED:Ljava/lang/String; = "%s"'
                      % common.GSTATIC_STORMS_COMPRESSED, provider)
        self.assertEqual(common.assert_live_feeds(self.work, 1, 1), {})

    def test_r8_form_with_parameter_register(self):
        self.write("smali/ccx.smali", WIND_P)
        self.write("smali/ccv$b.smali", STORMS_TASK.replace("const-string v0, \"https://www.gstatic.com/pixel/livewallpaper/myworld",
                                                            "const-string p1, \"https://www.gstatic.com/pixel/livewallpaper/myworld"))
        counts = common.apply_smali(self.work, [
            common.wind_url_patch(1), common.wind_hour_patch(1),
            common.storms_url_patch(1), common.feed_consts_patch(0),
        ])
        self.assertEqual(counts["feed_consts"], 0)
        self.assertIn("const/16 v1, 0xb", self.read("smali/ccx.smali"))
        self.assertIn('const-string p1, "%s"' % common.LIVE_STORMS_URL, self.read("smali/ccv$b.smali"))
        common.assert_live_feeds(self.work, 1, 1)

    def test_count_mismatch_raises(self):
        self.write(self.TASK, STORMS_TASK)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.apply_smali(self.work, [common.storms_url_patch(2)])
        self.assertEqual(ctx.exception.patch_id, "storms_url")
        with self.assertRaises(common.PatchCountError) as ctx:
            common.apply_smali(self.work, [common.wind_url_patch(1)])
        self.assertEqual((ctx.exception.patch_id, ctx.exception.actual), ("wind_url", 0))

    def test_hour_patch_needs_the_cache_slot_shape(self):
        # 0xa feeding something other than the `% 6` slot is not the cache key.
        self.write(self.WIND, WIND_P2.replace("rem-int/lit8 v1, v0, 0x6", "rem-int/lit8 v1, v0, 0x4"))
        with self.assertRaises(common.PatchCountError) as ctx:
            common.apply_smali(self.work, [common.wind_hour_patch(1)])
        self.assertEqual((ctx.exception.patch_id, ctx.exception.actual), ("wind_hour", 0))

    def test_invariant_flags_leftover_gstatic_url(self):
        self.p2()
        self.write("smali/x/Y.smali", '    const-string v0, "%s"\n' % common.GSTATIC_STORMS_URL)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_live_feeds(self.work, 1, 1)
        self.assertEqual(ctx.exception.patch_id, "post:feeds:gstatic")

    def test_invariant_flags_hour_left_on_12_hour_clock(self):
        self.p2()
        text = self.read(self.WIND).replace("0xb    # Calendar.HOUR_OF_DAY (was HOUR)", "0xa")
        self.write(self.WIND, text)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_live_feeds(self.work, 1, 1)
        self.assertEqual(ctx.exception.patch_id, "post:feeds:hour")

    def test_invariant_counts_fetch_sites(self):
        self.p2()
        for wind, storms, failing in ((0, 1, "post:feeds:wind"), (1, 2, "post:feeds:storms")):
            with self.assertRaises(common.PatchCountError) as ctx:
                common.assert_live_feeds(self.work, wind, storms)
            self.assertEqual(ctx.exception.patch_id, failing)

    def test_invariant_needs_internet(self):
        self.p2()
        self.write("AndroidManifest.xml", MINI_MANIFEST)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_live_feeds(self.work, 1, 1)
        self.assertEqual(ctx.exception.patch_id, "post:feeds:internet")


# --------------------------------------------------------------------------------------
# §A5.18 P4 place search: Open-Meteo Geocoding instead of Google Places
# --------------------------------------------------------------------------------------

_PL = "Lcom/google/android/libraries/places/compat/"
PICKER_FIXTURE = {
    "PlacePickerActivity.smali": f""".class public Lcom/breel/wallpapers19/location/PlacePickerActivity;
.super Landroidx/appcompat/app/AppCompatActivity;

.field private mGeoDataClient:{_PL}GeoDataClient;

.method static synthetic access$000(Lcom/breel/wallpapers19/location/PlacePickerActivity;){_PL}GeoDataClient;
    .locals 1
    iget-object v0, p0, Lcom/breel/wallpapers19/location/PlacePickerActivity;->mGeoDataClient:{_PL}GeoDataClient;
    return-object v0
.end method

.method protected onCreate(Landroid/os/Bundle;)V
    .locals 2

    .line 62
    invoke-static {{p0}}, {_PL}Places;->getGeoDataClient(Landroid/app/Activity;){_PL}GeoDataClient;

    move-result-object v0

    iput-object v0, p0, Lcom/breel/wallpapers19/location/PlacePickerActivity;->mGeoDataClient:{_PL}GeoDataClient;

    .line 63
    return-void
.end method
""",
    "PlacePickerActivity$1.smali": f""".class Lcom/breel/wallpapers19/location/PlacePickerActivity$1;
.super Ljava/lang/Object;

.method public afterTextChanged(Landroid/text/Editable;)V
    .locals 5
    invoke-static {{v1}}, Lcom/breel/wallpapers19/location/PlacePickerActivity;->access$000(Lcom/breel/wallpapers19/location/PlacePickerActivity;){_PL}GeoDataClient;
    invoke-virtual {{v1, v2, v3, v4}}, {_PL}GeoDataClient;->getAutocompletePredictions(Ljava/lang/String;Lcom/google/android/gms/maps/model/LatLngBounds;{_PL}AutocompleteFilter;)Lcom/google/android/gms/tasks/Task;
    new-instance v3, Lcom/breel/wallpapers19/location/PlacePickerActivity$1$1;
    return-void
.end method
""",
    "PlacePickerActivity$1$1.smali": ".class Lcom/breel/wallpapers19/location/PlacePickerActivity$1$1;\n",
    "PlacePickerActivity$2.smali": ".class Lcom/breel/wallpapers19/location/PlacePickerActivity$2;\n",
    "PlacePickerActivity$PlaceAdapter.smali": f""".class Lcom/breel/wallpapers19/location/PlacePickerActivity$PlaceAdapter;
.super Landroidx/recyclerview/widget/RecyclerView$Adapter;

.method static synthetic access$300(Lcom/breel/wallpapers19/location/PlacePickerActivity$PlaceAdapter;{_PL}PlaceBufferResponse;)V
    .locals 0
    invoke-direct {{p0, p1}}, Lcom/breel/wallpapers19/location/PlacePickerActivity$PlaceAdapter;->sendLocationPickerResult({_PL}PlaceBufferResponse;)V
    return-void
.end method

.method private sendLocationPickerResult({_PL}PlaceBufferResponse;)V
    .locals 6
    invoke-virtual {{p1}}, {_PL}PlaceBufferResponse;->getCount()I
    return-void
.end method

.method public onBindViewHolder(Landroidx/recyclerview/widget/RecyclerView$ViewHolder;I)V
    .locals 4
    check-cast v2, {_PL}AutocompletePrediction;

    invoke-virtual {{v1, v2}}, Lcom/breel/wallpapers19/location/PlacePickerActivity$PlaceAdapter$PlaceViewHolder;->setPlace({_PL}AutocompletePrediction;)V
    return-void
.end method
""",
    "PlacePickerActivity$PlaceAdapter$PlaceViewHolder.smali": f""".class public Lcom/breel/wallpapers19/location/PlacePickerActivity$PlaceAdapter$PlaceViewHolder;
.super Landroidx/recyclerview/widget/RecyclerView$ViewHolder;

.field mItem:{_PL}AutocompletePrediction;

.method public setPlace({_PL}AutocompletePrediction;)V
    .locals 3
    invoke-interface {{p1, v1}}, {_PL}AutocompletePrediction;->getPrimaryText(Landroid/text/style/CharacterStyle;)Ljava/lang/CharSequence;
    return-void
.end method
""",
    "PlacePickerActivity$PlaceAdapter$PlaceViewHolder$1.smali": f""".class Lcom/breel/wallpapers19/location/PlacePickerActivity$PlaceAdapter$PlaceViewHolder$1;
.super Ljava/lang/Object;

.method public onClick(Landroid/view/View;)V
    .locals 4
    invoke-virtual {{v0, v1}}, {_PL}GeoDataClient;->getPlaceById([Ljava/lang/String;)Lcom/google/android/gms/tasks/Task;
    new-instance v2, Lcom/breel/wallpapers19/location/PlacePickerActivity$PlaceAdapter$PlaceViewHolder$1$1;
    return-void
.end method
""",
    "PlacePickerActivity$PlaceAdapter$PlaceViewHolder$1$1.smali":
        ".class Lcom/breel/wallpapers19/location/PlacePickerActivity$PlaceAdapter$PlaceViewHolder$1$1;\n",
    "PlacePickerNoAnimActivity.smali": ".class public Lcom/breel/wallpapers19/location/PlacePickerNoAnimActivity;\n",
}


class PlaceSearchTest(WorkdirTest):
    def setUp(self):
        super().setUp()
        for name, text in PICKER_FIXTURE.items():
            self.write(common.PICKER_DIR + name, text)
        self.write(
            "smali_classes3/com/breel/wallpapers19/compass/wallpaper/settings/"
            "CompassSettingsProvider.smali",
            ".class public Lcom/breel/wallpapers19/compass/wallpaper/settings/CompassSettingsProvider;\n",
        )
        os.makedirs(os.path.join(self.work, "smali_classes4"))
        self.write("AndroidManifest.xml", INTERNET_MANIFEST)

    def port(self):
        common.delete_paths(self.work, common.PLACES_DEAD_LISTENERS)
        counts = common.apply_smali(self.work, common.place_search_patches())
        common._merge(counts, common.inject_extra_smali(self.work, common.PLACE_SEARCH_SMALI))
        return counts

    def test_patches_have_exact_counts_and_the_invariant_passes(self):
        self.assertEqual(self.port(), {
            "places_init": 1, "places_query": 1, "places_item": 1, "places_row": 1,
            "places_bind": 2, "places_click": 1, "places_access": 1, "places_result": 1,
            "extra_smali": 5,
        })
        self.assertEqual(common.assert_places_offline(self.work), {})
        for rel in common.PLACE_SEARCH_SMALI:
            self.assertTrue(os.path.isfile(os.path.join(self.work, "smali_classes4", rel)), rel)

    def test_sdk_is_never_initialised(self):
        self.port()
        text = self.read(common.PICKER_DIR + "PlacePickerActivity.smali")
        self.assertNotIn("getGeoDataClient", text)
        self.assertNotIn("iput-object v0, p0", text)
        self.assertIn("the Places SDK is never initialised", text)

    def test_selection_sends_the_original_extras_in_order(self):
        self.port()
        text = self.read(common.PICKER_DIR + "PlacePickerActivity$PlaceAdapter.smali")
        lines = text.split("\n")
        _starts, (start, end) = common._method_span(
            lines, "private sendLocationPickerResult(%s)V" % common.WALLMAN_PLACE)
        body = "\n".join(lines[start:end])
        order = [body.index('"%s"' % x) for x in (
            "extra_compass_location_picker_result", "extra_latitude", "extra_longitude", "extra_name")]
        self.assertEqual(order, sorted(order))
        self.assertIn("->latitude:D", body)
        self.assertIn("->longitude:D", body)
        self.assertIn("putExtra(Ljava/lang/String;D)", body)
        self.assertIn("putExtra(Ljava/lang/String;Ljava/lang/CharSequence;)", body)
        self.assertIn("SettingsBroadcastReceiver;->createPendingIntent(", body)
        self.assertIn('"com.breel.wallpapers19.action.LOCATION_PICKED"', body)

    def test_row_shows_name_and_subtitle(self):
        self.port()
        row = self.read(common.PICKER_DIR + "PlacePickerActivity$PlaceAdapter$PlaceViewHolder.smali")
        self.assertIn(".field mItem:%s" % common.WALLMAN_PLACE, row)
        self.assertIn("%s->name:Ljava/lang/String;" % common.WALLMAN_PLACE, row)
        self.assertIn("%s->subtitle:Ljava/lang/String;" % common.WALLMAN_PLACE, row)

    def test_leftover_places_call_fails(self):
        self.port()
        self.write(common.PICKER_DIR + "PlacePickerActivity$2.smali",
                   "    invoke-static {p0}, %sPlaces;->initialize(Landroid/content/Context;)V\n" % _PL)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_places_offline(self.work)
        self.assertEqual(ctx.exception.patch_id, "post:places:sdk")

    def test_leftover_task_type_fails(self):
        self.port()
        self.write(common.PICKER_DIR + "PlacePickerActivity$2.smali",
                   "    check-cast v0, Lcom/google/android/gms/tasks/Task;\n")
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_places_offline(self.work)
        self.assertEqual(ctx.exception.patch_id, "post:places:sdk")

    def test_null_client_getter_must_stay_unused(self):
        self.port()
        self.write(common.PICKER_DIR + "PlacePickerActivity$2.smali",
                   "    invoke-static {v0}, %s->access$000(%s)%sGeoDataClient;\n"
                   % (common.PICKER, common.PICKER, _PL))
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_places_offline(self.work)
        self.assertEqual(ctx.exception.patch_id, "post:places:dead_refs")

    def test_query_must_be_wired_exactly_once(self):
        self.port()
        self.write("smali/x/Other.smali", "    invoke-static {v0, v1}, %s\n" % common.PLACE_SEARCH_QUERY)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_places_offline(self.work)
        self.assertEqual(ctx.exception.patch_id, "post:places:query")

    def test_helper_that_logs_fails(self):
        self.port()
        path = os.path.join(self.work, "smali_classes4", common.PLACE_SEARCH_SMALI[0])
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("    invoke-static {v0, v1}, Landroid/util/Log;->d(Ljava/lang/String;Ljava/lang/String;)I\n")
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_places_offline(self.work)
        self.assertEqual(ctx.exception.patch_id, "post:places:helper:logging")

    def test_missing_internet_permission_fails(self):
        self.port()
        self.write("AndroidManifest.xml", MINI_MANIFEST)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_places_offline(self.work)
        self.assertEqual(ctx.exception.patch_id, "post:places:internet")

    def test_extra_class_collision_fails(self):
        self.write("smali_classes2/" + common.PLACE_SEARCH_SMALI[0], ".class x\n")
        with self.assertRaises(common.PatchCountError) as ctx:
            common.inject_extra_smali(self.work, common.PLACE_SEARCH_SMALI)
        self.assertEqual(ctx.exception.patch_id, "extra_smali:collision")

    def test_missing_extra_source_fails(self):
        with self.assertRaises(common.PatchCountError) as ctx:
            common.inject_extra_smali(self.work, ["com/nowhere/Missing.smali"])
        self.assertEqual(ctx.exception.patch_id, "extra_smali:source")


class PlaceSearchHelperSourceTest(unittest.TestCase):
    """The checked-in helper smali (generated from java/ by build_smali.sh)."""

    @classmethod
    def setUpClass(cls):
        cls.text = {}
        for rel in common.PLACE_SEARCH_SMALI:
            with open(os.path.join(common.SMALI_SRC_DIR, rel), encoding="utf-8") as fh:
                cls.text[os.path.basename(rel)] = fh.read()
        java = os.path.join(common.SCRIPT_DIR, "java", "com", "breel", "wallpapers19", "location")
        with open(os.path.join(java, "WallmanPlaceSearch.java"), encoding="utf-8") as fh:
            cls.java = fh.read()

    def test_every_class_is_present_and_marked_generated(self):
        self.assertEqual(len(self.text), 5)
        for name, text in self.text.items():
            self.assertIn("Generated by scripts/port-apks/java/build_smali.sh", text, name)
            cls = "Lcom/breel/wallpapers19/location/%s;" % name[: -len(".smali")]
            self.assertTrue(text.startswith(".class "), name)
            self.assertIn(cls, text.split("\n")[0], name)

    def test_network_contract(self):
        search = self.text["WallmanPlaceSearch.smali"]
        # javac folds the constants into the URL pieces.
        self.assertIn('const-string v1, "%s?name="' % common.PLACE_SEARCH_ENDPOINT, search)
        self.assertIn('const-string p0, "&count=10&language="', search)
        self.assertIn('const-string p0, "&format=json"', search)
        self.assertIn("Ljava/net/URLEncoder;->encode(", search)
        self.assertIn("Ljava/net/HttpURLConnection;->setConnectTimeout(I)V", search)
        self.assertIn("Ljava/net/HttpURLConnection;->setReadTimeout(I)V", search)
        self.assertIn(".field static final CONNECT_TIMEOUT_MS:I = 0x1f40", search)
        self.assertIn(".field static final READ_TIMEOUT_MS:I = 0x1f40", search)
        self.assertIn(".field static final MIN_QUERY_LENGTH:I = 0x2", search)
        self.assertIn(".field static final DEBOUNCE_MS:J = 0x15eL", search)
        self.assertIn(".field static final MAX_RESULTS:I = 0xa", search)
        self.assertIn("Ljava/util/Locale;->getLanguage()", search)

    def test_threading_and_stale_drop(self):
        all_text = "".join(self.text.values())
        self.assertIn("Landroid/os/Looper;->getMainLooper()", all_text)
        self.assertIn("Landroid/os/Handler;->postDelayed(", all_text)
        self.assertIn("Landroid/os/Handler;->post(", self.text["WallmanPlaceSearch$Fetch.smali"])
        self.assertIn("Ljava/util/concurrent/Executors;->newSingleThreadExecutor()", all_text)
        self.assertIn(".field private static volatile sGeneration:I", self.text["WallmanPlaceSearch.smali"])
        # Each runnable compares its generation with the current one (via the synthetic
        # accessor that reads the volatile field) before doing anything.
        self.assertIn(".method static synthetic access$100()I\n    .locals 1\n\n"
                      "    sget v0, Lcom/breel/wallpapers19/location/WallmanPlaceSearch;->sGeneration:I",
                      self.text["WallmanPlaceSearch.smali"])
        for name in ("WallmanPlaceSearch$Pending.smali", "WallmanPlaceSearch$Fetch.smali",
                     "WallmanPlaceSearch$Deliver.smali"):
            self.assertIn("Lcom/breel/wallpapers19/location/WallmanPlaceSearch;->access$100()I",
                          self.text[name], name)

    def test_never_logs(self):
        for name, text in self.text.items():
            self.assertNotIn("Landroid/util/Log;", text, name)
            self.assertNotIn("printStackTrace", text, name)
        self.assertNotIn("Log.", self.java)

    def test_only_reaches_into_p4_through_the_adapter(self):
        refs = set(re.findall(r"Lcom/breel/wallpapers19/[\w/$]+;->[\w$<>]+", "".join(self.text.values())))
        p4 = sorted(r for r in refs if "/Wallman" not in r)
        self.assertEqual(p4, [
            "Lcom/breel/wallpapers19/location/PlacePickerActivity$PlaceAdapter;->setData",
            "Lcom/breel/wallpapers19/location/PlacePickerActivity;->access$100",
            "Lcom/breel/wallpapers19/location/PlacePickerActivity;->isDestroyed",
            "Lcom/breel/wallpapers19/location/PlacePickerActivity;->isFinishing",
        ])


# --------------------------------------------------------------------------------------
# §A5.13 PFOLD deterministic H.264 re-encode: pure checks (no ffmpeg needed)
# --------------------------------------------------------------------------------------

PFOLD_V = common.VideoReencode("video_porcelain", "assets/unlocked.mp4", 1440, 3216, 60, 180)


def _stream(**over):
    stream = {
        "codec_type": "video",
        "codec_name": "h264",
        "profile": "Main",
        "level": 52,
        "width": 1440,
        "height": 3216,
        "pix_fmt": "yuv420p",
        "r_frame_rate": "60/1",
        "avg_frame_rate": "60/1",
        "nb_frames": "180",
        "nb_read_frames": "180",
    }
    stream.update(over)
    return stream


def _probe(*extra_streams, **over):
    video = _stream(**over)
    return {"streams": [video, *extra_streams], "video": video}


class VideoProblemsTest(unittest.TestCase):
    def test_conforming_output_has_no_problems(self):
        self.assertEqual(common.video_problems(PFOLD_V, _probe(), output=True), [])

    def test_source_may_carry_audio_and_any_profile_or_level(self):
        probe = _probe({"codec_type": "audio"}, profile="High", level=60)
        self.assertEqual(common.video_problems(PFOLD_V, probe, output=False), [])

    def test_output_audio_stream_is_a_problem(self):
        problems = common.video_problems(PFOLD_V, _probe({"codec_type": "audio"}), output=True)
        self.assertEqual(problems, ["2 output streams"])

    def test_each_output_field_is_checked(self):
        cases = {
            "codec_name": ("hevc", "codec hevc"),
            "profile": ("High", "profile High"),
            "level": (51, "level 51"),
            "width": (1080, "size 1080x3216 != 1440x3216"),
            "pix_fmt": ("yuv420p10le", "pix_fmt yuv420p10le"),
            "r_frame_rate": ("120/1", "rate 120/1/60/1 != 60/1"),
            "avg_frame_rate": ("30/1", "rate 60/1/30/1 != 60/1"),
            "nb_frames": ("179", "frames 179/180 != 180"),
            "nb_read_frames": ("179", "frames 180/179 != 180"),
        }
        for key, (value, message) in cases.items():
            with self.subTest(key=key):
                problems = common.video_problems(PFOLD_V, _probe(**{key: value}), output=True)
                self.assertEqual(problems, [message])

    def test_missing_frame_counts_are_problems(self):
        probe = _probe()
        del probe["video"]["nb_read_frames"]
        self.assertEqual(
            common.video_problems(PFOLD_V, probe, output=False), ["frames 180/None != 180"]
        )

    def test_profile_match_is_case_insensitive(self):
        self.assertEqual(common.video_problems(PFOLD_V, _probe(profile="main"), output=True), [])


class H264LevelTest(unittest.TestCase):
    def test_level_idc(self):
        self.assertEqual(common.h264_level_idc("5.2"), 52)
        self.assertEqual(common.h264_level_idc("4"), 40)
        self.assertEqual(common.h264_level_idc("1.3"), 13)

    def test_pfold_needs_exactly_level_5_2(self):
        # 90 x 201 = 18 090 MB/frame (> 8 704 of 4.2); x 60 = 1 085 400 MB/s (> 983 040 of 5.1).
        self.assertEqual(common.min_h264_level(1440, 3216, 60), "5.2")
        self.assertEqual(common.min_h264_level(1440, 3216, 50), "5.1")
        self.assertEqual(common.min_h264_level(1920, 1080, 30), "4")

    def test_wrong_configured_level_is_refused_before_any_tool_runs(self):
        for level in ("5.1", "6"):
            video = common.VideoReencode("v", "a.mp4", 1440, 3216, 60, 180, level=level)
            with self.subTest(level=level), self.assertRaises(ValueError):
                common.reencode_videos("/nonexistent", [video], {}, lambda _m: None)

    def test_duplicate_ids_or_paths_are_refused(self):
        a = common.VideoReencode("v", "a.mp4", 1440, 3216, 60, 180)
        for other in (
            common.VideoReencode("v", "b.mp4", 1440, 3216, 60, 180),
            common.VideoReencode("w", "a.mp4", 1440, 3216, 60, 180),
        ):
            with self.subTest(other=other), self.assertRaises(ValueError):
                common.reencode_videos("/nonexistent", [a, other], {}, lambda _m: None)


def _box(kind, payload=b""):
    return (8 + len(payload)).to_bytes(4, "big") + kind + payload


class Mp4BoxesTest(WorkdirTest):
    def mp4(self, data):
        path = os.path.join(self.work, "x.mp4")
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def test_faststart_order(self):
        path = self.mp4(_box(b"ftyp", b"isom") + _box(b"moov", b"x" * 8) + _box(b"mdat", b"y"))
        self.assertEqual(common.mp4_top_level_boxes(path), ["ftyp", "moov", "mdat"])
        self.assertTrue(common.moov_first(path))

    def test_moov_at_the_end_is_not_faststart(self):
        path = self.mp4(_box(b"ftyp") + _box(b"mdat", b"y" * 4) + _box(b"moov"))
        self.assertFalse(common.moov_first(path))

    def test_largesize_and_to_eof_boxes(self):
        large = (1).to_bytes(4, "big") + b"mdat" + (20).to_bytes(8, "big") + b"z" * 4
        to_eof = (0).to_bytes(4, "big") + b"free" + b"pad"
        path = self.mp4(_box(b"moov") + large + to_eof)
        self.assertEqual(common.mp4_top_level_boxes(path), ["moov", "mdat", "free"])

    def test_malformed_lengths_raise_and_are_not_faststart(self):
        for data in (_box(b"moov")[:6], (4).to_bytes(4, "big") + b"moov", (99).to_bytes(4, "big") + b"moov"):
            path = self.mp4(data)
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    common.mp4_top_level_boxes(path)
                self.assertFalse(common.moov_first(path))


class FfmpegArgvTest(unittest.TestCase):
    def test_exact_command(self):
        self.assertEqual(
            common.ffmpeg_argv("/x/ffmpeg", PFOLD_V, "in.mp4", "in.mp4.reencode.mp4"),
            [
                "/x/ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", "in.mp4",
                "-map", "0:v:0", "-an", "-sn", "-dn", "-map_metadata", "-1",
                "-fflags", "+bitexact", "-flags:v", "+bitexact",
                "-c:v", "libx264", "-preset", "medium", "-threads", "8",
                "-profile:v", "main", "-level:v", "5.2", "-pix_fmt", "yuv420p",
                "-crf", "20", "-maxrate", "12M", "-bufsize", "24M",
                "-movflags", "+faststart", "in.mp4.reencode.mp4",
            ],
        )


# --------------------------------------------------------------------------------------
# §A5.13 re-encode against the real ffmpeg/ffprobe
# --------------------------------------------------------------------------------------

REAL_FFMPEG = common.DEFAULT_FFMPEG if os.path.isfile(common.DEFAULT_FFMPEG) else ""
REAL_FFPROBE = os.path.join(os.path.dirname(common.DEFAULT_FFMPEG), "ffprobe")
if not os.path.isfile(REAL_FFPROBE):
    REAL_FFPROBE = ""


def _encode(path, frames, audio=False, faststart=True, extra=()):
    """A 320x240, 30 fps H.264 clip with exactly `frames` frames."""
    cmd = [
        REAL_FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "testsrc=size=320x240:rate=30",
    ]
    if audio:
        cmd += ["-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100"]
    cmd += [
        "-map", "0:v:0", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12",
        "-pix_fmt", "yuv420p", "-frames:v", str(frames),
    ]
    if audio:
        cmd += ["-map", "1:a:0", "-c:a", "aac", "-shortest"]
    if faststart:
        cmd += ["-movflags", "+faststart"]
    cmd += list(extra) + [path]
    subprocess.run(cmd, check=True, capture_output=True, text=True)


@unittest.skipUnless(REAL_FFMPEG and REAL_FFPROBE, "ffmpeg/ffprobe not installed")
class VideoReencodeTest(WorkdirTest):
    FRAMES = 30
    # 320x240 @ 30 fps = 300 MB/frame, 9 000 MB/s: level 1.3 is the minimum.
    V = common.VideoReencode("video_test", "assets/clip.mp4", 320, 240, 30, FRAMES, level="1.3")
    VALID_OUT = ("-preset", "veryfast", "-profile:v", "main", "-level:v", "1.3")

    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(self.work, "assets"), exist_ok=True)
        self.src = os.path.join(self.work, "assets", "clip.mp4")
        _encode(self.src, self.FRAMES, audio=True)
        self.log = []

    def tools(self, ffmpeg=None):
        return {"ffmpeg": ffmpeg or REAL_FFMPEG, "ffprobe": REAL_FFPROBE}

    def reencode(self, ffmpeg=None, video=None, check_only=False):
        return common.reencode_videos(
            self.work, [video or self.V], self.tools(ffmpeg), self.log.append, check_only
        )

    def source_bytes(self):
        with open(self.src, "rb") as fh:
            return fh.read()

    def fake_ffmpeg(self, source):
        """A stand-in that copies `source` to the output path instead of transcoding."""
        path = os.path.join(self.work, "fake-ffmpeg.sh")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write('#!/bin/sh\nfor a in "$@"; do :; done\ncp "%s" "$a"\n' % source)
        os.chmod(path, 0o755)
        return path

    def assert_rejected(self, fake_output, message):
        original = self.source_bytes()
        with self.assertRaises(common.VerifyError) as ctx:
            self.reencode(self.fake_ffmpeg(fake_output))
        self.assertEqual(ctx.exception.step, "A5.13 reencode")
        # The only problem is the one under test.
        self.assertRegex(str(ctx.exception).split(" failed: ", 1)[1], "^%s$" % message)
        self.assertEqual(self.source_bytes(), original)
        self.assertFalse(os.path.exists(self.src + ".reencode.mp4"))

    def test_probe_decodes_and_counts_every_frame(self):
        info = common.probe_video(REAL_FFPROBE, self.src, self.log.append)
        self.assertEqual(len(info["streams"]), 2)
        self.assertEqual(int(info["video"]["nb_frames"]), self.FRAMES)
        self.assertEqual(int(info["video"]["nb_read_frames"]), self.FRAMES)

    def test_probe_missing_file_raises_verify_error(self):
        with self.assertRaises(common.VerifyError) as ctx:
            common.probe_video(REAL_FFPROBE, self.src + ".nope", self.log.append)
        self.assertEqual(ctx.exception.step, "A5.13 probe")

    def test_check_only_probes_and_counts_without_transcoding(self):
        before = self.source_bytes()
        self.assertEqual(self.reencode(check_only=True), {"video_test": 1})
        self.assertEqual(self.source_bytes(), before)

    def test_reencode_meets_every_output_rule(self):
        before = os.path.getsize(self.src)
        self.assertEqual(self.reencode(), {"video_test": 1})
        after = common.probe_video(REAL_FFPROBE, self.src, self.log.append)
        self.assertEqual(common.video_problems(self.V, after, output=True), [])
        self.assertEqual(len(after["streams"]), 1)
        self.assertEqual(after["video"]["profile"], "Main")
        self.assertEqual(int(after["video"]["level"]), 13)
        self.assertTrue(common.moov_first(self.src))
        self.assertLess(os.path.getsize(self.src), before)
        self.assertFalse(os.path.exists(self.src + ".reencode.mp4"))
        # Logs carry ids, counts, sizes and a digest prefix only.
        self.assertFalse(any(self.work in line for line in self.log))

    def test_reencode_is_byte_identical_across_runs(self):
        original = self.source_bytes()
        self.reencode()
        first = self.source_bytes()
        with open(self.src, "wb") as fh:
            fh.write(original)
        self.reencode()
        self.assertEqual(self.source_bytes(), first)

    def test_source_with_wrong_frame_count_is_refused(self):
        wrong = common.VideoReencode(
            "video_test", "assets/clip.mp4", 320, 240, 30, self.FRAMES + 1, level="1.3"
        )
        with self.assertRaises(common.VerifyError) as ctx:
            self.reencode(video=wrong, check_only=True)
        self.assertIn("source frames", str(ctx.exception))

    def test_source_with_wrong_size_is_refused(self):
        wrong = common.VideoReencode("video_test", "assets/clip.mp4", 320, 256, 30, self.FRAMES, level="1.3")
        with self.assertRaises(common.VerifyError) as ctx:
            self.reencode(video=wrong)
        self.assertIn("source size 320x240", str(ctx.exception))

    def test_fake_valid_output_is_accepted(self):
        # Guards the rejection tests below: the fake path itself works.
        good = os.path.join(self.work, "good.mp4")
        _encode(good, self.FRAMES, extra=self.VALID_OUT)
        self.assertEqual(self.reencode(self.fake_ffmpeg(good)), {"video_test": 1})

    def test_output_with_audio_stream_is_rejected(self):
        bad = os.path.join(self.work, "bad.mp4")
        _encode(bad, self.FRAMES, audio=True, extra=self.VALID_OUT)
        self.assert_rejected(bad, "2 output streams")

    def test_output_with_fewer_frames_is_rejected(self):
        short = os.path.join(self.work, "short.mp4")
        _encode(short, self.FRAMES - 10, extra=self.VALID_OUT)
        self.assert_rejected(short, "frames 20/20 != 30")

    def test_output_with_wrong_level_is_rejected(self):
        bad = os.path.join(self.work, "level.mp4")
        _encode(bad, self.FRAMES, extra=("-preset", "veryfast", "-profile:v", "main", "-level:v", "3"))
        self.assert_rejected(bad, "level 30")

    def test_output_without_faststart_is_rejected(self):
        slow = os.path.join(self.work, "slow.mp4")
        _encode(slow, self.FRAMES, faststart=False, extra=self.VALID_OUT)
        self.assert_rejected(slow, "moov not before mdat")

    def test_output_no_smaller_than_source_is_rejected(self):
        big = os.path.join(self.work, "big.mp4")
        _encode(big, self.FRAMES, extra=self.VALID_OUT)
        # Trailing padding keeps every stream field valid and only the size wrong.
        with open(big, "ab") as fh:
            fh.write(b"\0" * (os.path.getsize(self.src) + 1024))
        self.assert_rejected(big, r"no smaller: \d+ >= \d+")

    def test_failing_ffmpeg_leaves_the_source_untouched(self):
        broken = os.path.join(self.work, "broken.sh")
        with open(broken, "w", encoding="utf-8") as fh:
            fh.write('#!/bin/sh\nfor a in "$@"; do :; done\nprintf x > "$a"\nexit 1\n')
        os.chmod(broken, 0o755)
        original = self.source_bytes()
        with self.assertRaises(common.ToolError):
            self.reencode(broken)
        self.assertEqual(self.source_bytes(), original)
        self.assertFalse(os.path.exists(self.src + ".reencode.mp4"))


class ResolveToolsTest(WorkdirTest):
    def _tool(self, rel):
        path = os.path.join(self.work, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("#!/bin/sh\n")
        os.chmod(path, 0o755)
        return path

    def opts(self, ffmpeg):
        bt = os.path.join(self.work, "build-tools")
        for name in ("zipalign", "apksigner", "aapt2"):
            self._tool(os.path.join(bt, name))
        return common.Options(
            apks_root=self.work, build_tools=bt, apktool=self._tool("apktool"), ffmpeg=ffmpeg
        )

    def test_ffmpeg_and_ffprobe_resolve_from_the_same_directory(self):
        ffmpeg = self._tool("bin/ffmpeg")
        ffprobe = self._tool("bin/ffprobe")
        opts = self.opts(ffmpeg)
        self.assertNotIn("ffmpeg", common.resolve_tools(opts))
        tools = common.resolve_tools(opts, need_ffmpeg=True)
        self.assertEqual((tools["ffmpeg"], tools["ffprobe"]), (ffmpeg, ffprobe))

    def test_ffprobe_from_another_install_is_refused(self):
        ffmpeg = self._tool("bin/ffmpeg")
        other = self._tool("elsewhere/ffprobe")
        with mock.patch.object(common.shutil, "which", return_value=other):
            with self.assertRaises(FileNotFoundError):
                common.resolve_tools(self.opts(ffmpeg), need_ffmpeg=True)

    def test_missing_ffmpeg_raises_only_when_needed(self):
        opts = self.opts(os.path.join(self.work, "nope", "ffmpeg"))
        self.assertIn("apktool", common.resolve_tools(opts))
        with mock.patch.object(common.shutil, "which", return_value=None):
            with self.assertRaises(FileNotFoundError):
                common.resolve_tools(opts, need_ffmpeg=True)


# --------------------------------------------------------------------------------------
# §A2 steps 7 and 9: helper presence matches inject_helper; re-encoded videos stored
# --------------------------------------------------------------------------------------

BADGING_OK = (
    "package: name='test.pkg' versionCode='31' versionName='1.0 wallman.1'\n"
    "minSdkVersion:'28'\n"
    "targetSdkVersion:'36'\n"
)
XMLTREE_OK = (
    "E: manifest\n"
    "  E: application\n"
    '    A: enableOnBackInvokedCallback(0x01010000)=false\n'
)
VIDEO_BYTES = b"video" * 100


class VerifyStepsTest(WorkdirTest):
    CFG = common.PackConfig(
        name="PFOLD",
        base_apk="orig/PFOLD.apk",
        out_name="PFOLD.apk",
        package="test.pkg",
        min_sdk=28,
        version_code=31,
        inject_helper=False,
        videos=[common.VideoReencode("video_test", "assets/clip.mp4", 320, 240, 30, 30, level="1.3")],
    )
    ENTRIES = {"assets/clip.mp4": (len(VIDEO_BYTES), zlib.crc32(VIDEO_BYTES))}

    def apk(self, compress_type=zipfile.ZIP_STORED, video=VIDEO_BYTES, dex=b"dex\n"):
        path = os.path.join(self.work, "out.apk")
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr(zipfile.ZipInfo("AndroidManifest.xml"), b"x")
            zf.writestr(zipfile.ZipInfo("classes.dex"), dex)
            if video is not None:
                entry = zipfile.ZipInfo("assets/clip.mp4")
                entry.compress_type = compress_type
                zf.writestr(entry, video)
        return path

    def fake_run_tool(self, cmd, log, **kwargs):
        what = kwargs.get("what") or ""
        if what == "zipalign -c":
            return "Verification successful\n", ""
        if what == "aapt2 dump badging":
            return BADGING_OK, ""
        if what == "aapt2 dump xmltree":
            return XMLTREE_OK, ""
        return "", ""

    def run_verify(self, apk, cfg=None, entries=ENTRIES):
        with mock.patch.object(common, "run_tool", self.fake_run_tool):
            return common.verify(
                pack="PFOLD",
                apk=apk,
                tools={"zipalign": "zipalign", "apksigner": "apksigner", "aapt2": "aapt2"},
                cfg=cfg or self.CFG,
                expected_min_sdk=28,
                has_native_libs=False,
                removed_permissions=(),
                require_coarse=False,
                log=lambda _m: None,
                ks_env=None,
                signed=False,
                video_entries=entries,
            )

    def assert_step_fails(self, step, apk, message, **kwargs):
        with self.assertRaises(common.VerifyError) as ctx:
            self.run_verify(apk, **kwargs)
        self.assertEqual(ctx.exception.step, step)
        self.assertEqual(ctx.exception.pack, "PFOLD")
        self.assertIn(message, str(ctx.exception))

    def test_stored_reencoded_video_passes(self):
        info = self.run_verify(self.apk())
        self.assertEqual(info["package"], "test.pkg")
        self.assertNotIn("signer_sha256", info)

    def test_deflated_video_fails(self):
        self.assert_step_fails("9 stored video", self.apk(zipfile.ZIP_DEFLATED), "compressed")

    def test_missing_video_fails(self):
        self.assert_step_fails("9 stored video", self.apk(video=None), "missing")

    def test_video_other_than_the_reencode_fails(self):
        self.assert_step_fails("9 stored video", self.apk(video=b"original" * 50), "not the re-encode")

    def test_video_without_a_reference_digest_fails(self):
        self.assert_step_fails("9 stored video", self.apk(), "no reference digest", entries={})

    def test_helper_free_pack_must_not_carry_the_helper(self):
        apk = self.apk(dex=b"dex\n" + common.HELPER_CLASS.encode())
        self.assert_step_fails("7 helper dex", apk, "present")

    def test_helper_pack_must_carry_the_helper(self):
        cfg = common.PackConfig(
            name="PFOLD", base_apk="b", out_name="o", package="test.pkg", min_sdk=28,
            version_code=31, inject_helper=True,
        )
        self.assert_step_fails("7 helper dex", self.apk(video=None), "missing", cfg=cfg)
        apk = self.apk(video=None, dex=b"dex\n" + common.HELPER_CLASS.encode())
        self.assertEqual(self.run_verify(apk, cfg=cfg)["package"], "test.pkg")

    def test_zip_entry_digests_match_zipfile(self):
        self.write("assets/clip.mp4", "")
        with open(os.path.join(self.work, "assets", "clip.mp4"), "wb") as fh:
            fh.write(VIDEO_BYTES)
        self.assertEqual(common.zip_entry_digests(self.work, ["assets/clip.mp4"]), self.ENTRIES)
        with zipfile.ZipFile(self.apk()) as zf:
            info = zf.getinfo("assets/clip.mp4")
        self.assertEqual((info.file_size, info.CRC), self.ENTRIES["assets/clip.mp4"])


class NoHelperRefsTest(WorkdirTest):
    def test_clean_tree_passes(self):
        self.write("smali/a/B.smali", ".class public La/B;\n")
        common.assert_no_helper_refs(self.work)

    def test_any_reference_fails(self):
        self.write("smali/a/B.smali", ".class public La/B;\n")
        self.write(
            "smali/a/C.smali",
            "    invoke-static {p1}, Lwallman/compat/WallmanCompat;->capFrameRate("
            "Landroid/view/SurfaceHolder;)V\n",
        )
        with self.assertRaises(common.PatchCountError) as ctx:
            common.assert_no_helper_refs(self.work)
        self.assertEqual(ctx.exception.patch_id, "post:no_helper")
        self.assertEqual(ctx.exception.files, {"smali/a/C.smali": 1})


# --------------------------------------------------------------------------------------
# §A8.1 staging, publishing, --no-sign isolation and declared metrics
# --------------------------------------------------------------------------------------

MINI_MANIFEST = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
    'package="test.pkg">\n'
    '    <application android:label="x">\n    </application>\n'
    "</manifest>\n"
)
MINI_YML = (
    "sdkInfo:\n  minSdkVersion: 28\n  targetSdkVersion: 30\n"
    "versionInfo:\n  versionCode: 30\n  versionName: 1\n"
)
SIGNER = "ab" * 32


class PipelineTest(WorkdirTest):
    """process_pack/run_cli with every external tool replaced by a fake."""

    def setUp(self):
        super().setUp()
        with open(os.path.join(self.work, "base.apk"), "wb") as fh:
            fh.write(b"base")
        self.ported = os.path.join(self.work, "ported")
        self.unsigned_dir = os.path.join(self.work, "ported-unsigned")
        os.makedirs(self.ported)
        self.signed_apk = os.path.join(self.ported, "PX.apk")
        with open(self.signed_apk, "wb") as fh:
            fh.write(b"previous signed build")
        self.manifest = os.path.join(self.ported, "manifest.json")
        with open(self.manifest, "w", encoding="utf-8") as fh:
            fh.write('{"packs": {}}\n')
        self.fail_verify_for = set()
        self.patches = [
            mock.patch.object(common, "decode", self.fake_decode),
            mock.patch.object(common, "build", self.fake_build),
            mock.patch.object(common, "strip_meta_inf", lambda apk, log: 0),
            mock.patch.object(common, "align", self.fake_align),
            mock.patch.object(common, "sign", self.fake_sign),
            mock.patch.object(common, "verify", self.fake_verify),
            mock.patch.object(common, "resolve_tools", self.fake_resolve),
            mock.patch.object(common, "load_keystore_env", lambda path: {"KEYSTORE_PATH": "k"}),
            mock.patch.object(common, "apktool_version", lambda apktool: "test"),
        ]
        for patch in self.patches:
            patch.start()
        self.need_ffmpeg = None

    def tearDown(self):
        for patch in reversed(self.patches):
            patch.stop()
        super().tearDown()

    def cfg(self, name="PX", **over):
        fields = dict(
            name=name, base_apk="base.apk", out_name=name + ".apk", package="test.pkg",
            min_sdk=None, version_code=31, inject_helper=False,
        )
        fields.update(over)
        return common.PackConfig(**fields)

    def fake_resolve(self, opts, need_ffmpeg=False):
        self.need_ffmpeg = need_ffmpeg
        return {"apktool": "apktool", "zipalign": "zipalign", "apksigner": "apksigner"}

    def fake_decode(self, apktool, base_apk, work, log):
        os.makedirs(os.path.join(work, "smali"), exist_ok=True)
        common.write_text(os.path.join(work, "AndroidManifest.xml"), MINI_MANIFEST)
        common.write_text(os.path.join(work, "apktool.yml"), MINI_YML)

    def fake_build(self, apktool, work, out_apk, log):
        with open(out_apk, "wb") as fh:
            fh.write(b"apk " + os.path.basename(work).encode())

    def fake_align(self, zipalign, unsigned, aligned, log):
        shutil.copyfile(unsigned, aligned)

    def fake_sign(self, apksigner, aligned, out_apk, ks_env, log):
        with open(aligned, "rb") as src, open(out_apk, "wb") as dst:
            dst.write(src.read() + b" signed")

    def fake_verify(self, **kwargs):
        if kwargs["pack"] in self.fail_verify_for:
            raise common.VerifyError("2 apksigner v2", kwargs["pack"])
        info = {"minSdk": 28, "targetSdk": 36, "versionCode": 31}
        if kwargs["signed"]:
            info["signer_sha256"] = SIGNER
        return info

    def run_cli(self, packs, *flags):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return common.run_cli(packs, ["--apks-root", self.work, *flags], "test.py")

    def snapshot(self):
        out = {}
        for root, _dirs, files in os.walk(self.work):
            for name in files:
                path = os.path.join(root, name)
                with open(path, "rb") as fh:
                    out[os.path.relpath(path, self.work)] = fh.read()
        return out

    def ported_files(self):
        return {k: v for k, v in self.snapshot().items() if k.startswith("ported" + os.sep)}

    def test_process_pack_only_stages(self):
        opts = common.Options(apks_root=self.work, no_sign=True, keep_work=True)
        result = common.process_pack(self.cfg(), opts, self.fake_resolve(opts), None)
        self.assertEqual(result["staged"], os.path.join(common.staging_dir(self.work), "PX.apk"))
        self.assertEqual(result["size"], os.path.getsize(result["staged"]))
        self.assertEqual(result["sha256"], common.file_sha256(result["staged"]))
        self.assertFalse(os.path.exists(self.unsigned_dir))
        with open(self.signed_apk, "rb") as fh:
            self.assertEqual(fh.read(), b"previous signed build")

    def test_no_sign_writes_ported_unsigned_and_leaves_ported_alone(self):
        before = self.ported_files()
        self.assertEqual(self.run_cli([self.cfg()], "--no-sign"), 0)
        self.assertEqual(self.ported_files(), before)
        with open(os.path.join(self.unsigned_dir, "PX.apk"), "rb") as fh:
            self.assertEqual(fh.read(), b"apk PX")
        self.assertFalse(os.path.exists(os.path.join(self.unsigned_dir, "manifest.json")))
        self.assertFalse(os.path.exists(os.path.join(self.work, "work")))

    def test_no_sign_never_creates_ported_or_its_manifest(self):
        shutil.rmtree(self.ported)
        self.assertEqual(self.run_cli([self.cfg()], "--no-sign"), 0)
        self.assertFalse(os.path.exists(self.ported))

    def test_signed_run_publishes_and_records_the_manifest(self):
        self.assertEqual(self.run_cli([self.cfg(), self.cfg("PY")]), 0)
        for name in ("PX", "PY"):
            with open(os.path.join(self.ported, name + ".apk"), "rb") as fh:
                self.assertEqual(fh.read(), b"apk %s signed" % name.encode())
        with open(self.manifest, encoding="utf-8") as fh:
            manifest = json.load(fh)
        self.assertEqual(manifest["signer_cert_sha256"], SIGNER)
        for name in ("PX", "PY"):
            path = os.path.join(self.ported, name + ".apk")
            entry = manifest["packs"][name]
            self.assertEqual(entry["size"], os.path.getsize(path))
            self.assertEqual(entry["sha256"], common.file_sha256(path))
        self.assertFalse(os.path.exists(self.unsigned_dir))
        self.assertFalse(os.path.exists(os.path.join(self.work, "work")))

    def test_a_failing_pack_publishes_nothing(self):
        self.fail_verify_for = {"PY"}
        before = self.snapshot()
        self.assertEqual(self.run_cli([self.cfg(), self.cfg("PY")]), 1)
        after = self.snapshot()
        # Only the per-pack logs may differ; ported/ and its manifest are untouched.
        self.assertEqual(
            {k: v for k, v in after.items() if not k.startswith("logs")},
            {k: v for k, v in before.items() if not k.startswith("logs")},
        )

    def test_a_failing_pack_publishes_nothing_under_no_sign(self):
        self.fail_verify_for = {"PY"}
        self.assertEqual(self.run_cli([self.cfg(), self.cfg("PY")], "--no-sign"), 1)
        self.assertFalse(os.path.exists(self.unsigned_dir))

    def test_keep_work_keeps_the_tree_but_not_the_staging_dir(self):
        self.assertEqual(self.run_cli([self.cfg()], "--keep-work"), 0)
        self.assertTrue(os.path.isdir(os.path.join(self.work, "work", "PX")))
        self.assertFalse(os.path.exists(common.staging_dir(self.work)))

    def test_undeclared_metric_fails_the_pack(self):
        cfg = self.cfg(manifest=[common.back_op()])
        self.assertEqual(self.run_cli([cfg], "--check-only"), 1)
        opts = common.Options(apks_root=self.work, check_only=True)
        with self.assertRaises(common.PatchCountError) as ctx:
            common.process_pack(cfg, opts, self.fake_resolve(opts), None)
        self.assertEqual(ctx.exception.patch_id, "expect:undeclared:back")
        declared = self.cfg(manifest=[common.back_op()], expect={"back": 1})
        self.assertEqual(common.process_pack(declared, opts, {"apktool": "a"}, None)["metrics"], {"back": 1})

    def test_helper_free_pack_with_a_helper_call_fails(self):
        def decode_with_call(apktool, base_apk, work, log):
            self.fake_decode(apktool, base_apk, work, log)
            common.write_text(
                os.path.join(work, "smali", "a", "B.smali"),
                "    invoke-static {p1}, Lwallman/compat/WallmanCompat;->capFrameRate("
                "Landroid/view/SurfaceHolder;)V\n",
            )

        opts = common.Options(apks_root=self.work, check_only=True)
        with mock.patch.object(common, "decode", decode_with_call):
            with self.assertRaises(common.PatchCountError) as ctx:
                common.process_pack(self.cfg(), opts, {"apktool": "a"}, None)
        self.assertEqual(ctx.exception.patch_id, "post:no_helper")

    def test_ffmpeg_is_resolved_only_when_a_selected_pack_has_videos(self):
        self.assertEqual(self.run_cli([self.cfg()], "--check-only"), 0)
        self.assertFalse(self.need_ffmpeg)
        with_video = self.cfg(
            videos=[common.VideoReencode("video_test", "assets/clip.mp4", 320, 240, 30, 30, level="1.3")],
            expect={"video_test": 1},
        )
        with mock.patch.object(common, "reencode_videos", lambda *a, **k: {"video_test": 1}):
            self.assertEqual(self.run_cli([with_video], "--check-only"), 0)
        self.assertTrue(self.need_ffmpeg)

    def test_duplicate_pack_selection_is_an_error(self):
        with self.assertRaises(SystemExit):
            self.run_cli([self.cfg()], "--packs", "PX,PX")


# --------------------------------------------------------------------------------------
# Per-pack wiring of §A5.12–A5.16
# --------------------------------------------------------------------------------------


class PackWiringTest(unittest.TestCase):
    """The per-pack configs carry the §A5.12–A5.16 patches and their exact counts."""

    NEW_METRICS = ("gps", "framerate", "egl_preserve", "clouds_https", "video_porcelain", "video_licorice")
    EXPECTED = {
        "P": {"framerate": 2, "egl_preserve": 1},
        "P1": {"framerate": 2, "egl_preserve": 1, "clouds_https": 1},
        "P2": {"framerate": 2, "egl_preserve": 1, "clouds_https": 0},
        "P3": {"framerate": 2, "egl_preserve": 1, "clouds_https": 1},
        "P4": {"gps": 2, "framerate": 2, "egl_preserve": 1},
        "P4a": {"framerate": 2, "egl_preserve": 1},
        "P5": {"framerate": 2, "egl_preserve": 1},
        "P6": {"framerate": 3},
        "P6_EXT": {"framerate": 4},
        "PFOLD": {"video_porcelain": 1, "video_licorice": 1},
    }

    @classmethod
    def setUpClass(cls):
        import port_group1
        import port_group2

        cls.packs = port_group1.PACKS + port_group2.PACKS
        cls.by_name = {cfg.name: cfg for cfg in cls.packs}

    def ids(self, cfg):
        return [getattr(patch, "id", None) for patch in cfg.smali]

    def test_catalogue_order(self):
        self.assertEqual(tuple(cfg.name for cfg in self.packs), common.CATALOGUE_PACKS)

    def test_new_metric_counts_per_pack(self):
        for name, expected in self.EXPECTED.items():
            cfg = self.by_name[name]
            got = {k: v for k, v in cfg.expect.items() if k in self.NEW_METRICS}
            self.assertEqual(got, expected, name)

    def test_framerate_patch_count_matches_expect(self):
        for name, cfg in self.by_name.items():
            patches = [p for p in cfg.smali if getattr(p, "id", None) == "framerate"]
            if name == "PFOLD":
                self.assertEqual(patches, [])
                continue
            self.assertEqual(len(patches), 1, name)
            self.assertEqual(patches[0].expect, cfg.expect["framerate"], name)
            self.assertTrue(cfg.inject_helper, name)

    def test_egl_preserve_asserted_on_exactly_the_libgdx_packs(self):
        self.assertEqual(common.LIBGDX_PACKS, ("P", "P1", "P2", "P3", "P4", "P4a", "P5"))

    def test_gps_patch_and_check_only_in_p4(self):
        for name, cfg in self.by_name.items():
            gps = [p for p in cfg.smali if getattr(p, "id", None) == "gps"]
            if name == "P4":
                self.assertEqual(len(gps), 1)
                self.assertEqual(gps[0].expect, 2)
                self.assertEqual(gps[0].files, common.GPS_FILE)
                self.assertEqual(len(cfg.checks), 2)
            else:
                self.assertEqual(gps, [], name)

    # §A5.17: the packs that ship the Google wind/storm fetchers (grep of all 10 decodes).
    FEEDS = {
        "P": {"wind_url": 1, "wind_hour": 1, "storms_url": 1, "feed_consts": 0},
        "P2": {"wind_url": 1, "wind_hour": 1, "storms_url": 1, "feed_consts": 2},
        "P3": {"storms_url": 1, "feed_consts": 1},
        "P5": {"storms_url": 1, "feed_consts": 1},
    }

    def test_feed_patches_and_counts_per_pack(self):
        keys = ("wind_url", "wind_hour", "storms_url", "feed_consts")
        for name, cfg in self.by_name.items():
            want = self.FEEDS.get(name, {})
            got = {k: v for k, v in cfg.expect.items() if k in keys}
            self.assertEqual(got, want, name)
            patches = {p.id: p.expect for p in cfg.smali if getattr(p, "id", None) in keys}
            self.assertEqual(patches, want, name)

    def test_place_search_only_in_p4(self):
        place_ids = {"places_init", "places_query", "places_item", "places_row", "places_bind",
                     "places_click", "places_access", "places_result"}
        for name, cfg in self.by_name.items():
            ids = [i for i in self.ids(cfg) if i in place_ids]
            if name != "P4":
                self.assertEqual(ids, [], name)
                self.assertEqual(tuple(cfg.extra_smali), (), name)
                continue
            self.assertEqual(set(ids), place_ids)
            self.assertEqual(ids.count("places_bind"), 2)
            self.assertEqual(tuple(cfg.extra_smali), common.PLACE_SEARCH_SMALI)
            self.assertEqual(cfg.expect["extra_smali"], len(common.PLACE_SEARCH_SMALI))
            self.assertEqual(cfg.expect["places_bind"], 2)
            for pid in place_ids - {"places_bind"}:
                self.assertEqual(cfg.expect[pid], 1, pid)
            for rel in common.PLACES_DEAD_LISTENERS:
                self.assertIn(rel, cfg.delete_paths)

    def test_checks_run_where_expected(self):
        counts = {name: len(cfg.checks) for name, cfg in self.by_name.items()}
        self.assertEqual(
            counts,
            {"P": 1, "P1": 1, "P2": 2, "P3": 2, "P4": 2, "P4a": 0, "P5": 1, "P6": 0,
             "P6_EXT": 0, "PFOLD": 0},
        )

    def test_pfold_reencodes_both_unlock_videos_helper_free(self):
        cfg = self.by_name["PFOLD"]
        self.assertFalse(cfg.inject_helper)
        self.assertEqual(
            [(v.id, v.path, v.width, v.height, v.fps, v.frames) for v in cfg.videos],
            [
                ("video_porcelain", "assets/unlocked.mp4", 1440, 3216, 60, 180),
                ("video_licorice", "assets/unlocked2.mp4", 1440, 3216, 60, 180),
            ],
        )
        for video in cfg.videos:
            self.assertEqual(
                (video.profile, video.level, video.crf, video.maxrate, video.bufsize,
                 video.preset, video.threads),
                ("main", "5.2", 20, "12M", "24M", "medium", 8),
            )
            self.assertEqual(video.level, common.min_h264_level(video.width, video.height, video.fps))

    def test_only_pfold_has_videos_and_only_pfold_is_helper_free(self):
        for name, cfg in self.by_name.items():
            self.assertEqual(bool(cfg.videos), name == "PFOLD", name)
            self.assertEqual(cfg.inject_helper, name != "PFOLD", name)


if __name__ == "__main__":
    unittest.main()
