#!/usr/bin/env python3
"""Pack configurations for group 2 of the live-wallpaper port:
P4, P4a, P5, P6, P6_EXT, PFOLD.

Run alone with::

    python3 -I scripts/port-apks/port_group2.py --packs P6_EXT --check-only

See PORTING_SPEC.md §A3, §A5 and §A8.3.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common  # noqa: E402
from common import (  # noqa: E402
    PLACE_SEARCH_SMALI,
    PLACES_DEAD_LISTENERS,
    ExactLine,
    ManifestOp,
    PackConfig,
    RegexPatch,
    VideoReencode,
    back_op,
    cmq_flag_patch,
    coarse_op,
    exported_op,
    extract_libs_op,
    feed_consts_patch,
    feeds_check,
    framerate_patch,
    gps_check,
    gps_interval_patch,
    kill_patch,
    loc_patch,
    netinfo_patch,
    pedantic_patch,
    pi_patches,
    place_search_patches,
    places_check,
    remove_element,
    remove_meta,
    remove_permission,
    rename_component,
    rr5_patch,
    rr2_site,
    set_attr_on_element,
    storms_url_patch,
    sysprop_patch,
)

# §A5.1 mutable PendingIntent exceptions: slice range/toggle actions.
MUTABLE_P4 = ExactLine(
    "pi_mut",
    "smali_classes3/com/breel/wallpapers19/settings/broadcast/SettingsBroadcastReceiver.smali",
    "invoke-static {p0, p2, p1, v0}, Landroid/app/PendingIntent;->getBroadcast("
    "Landroid/content/Context;ILandroid/content/Intent;I)Landroid/app/PendingIntent;",
    "invoke-static {p0, p2, p1, v0}, Lwallman/compat/WallmanCompat;->getBroadcastMutable("
    "Landroid/content/Context;ILandroid/content/Intent;I)Landroid/app/PendingIntent;",
)

MUTABLE_P4A = ExactLine(
    "pi_mut",
    "smali_classes2/com/breel/wallpapers20a/settings/broadcast/SettingsBroadcastReceiver.smali",
    "invoke-static {p0, p2, p1, v0}, Landroid/app/PendingIntent;->getBroadcast("
    "Landroid/content/Context;ILandroid/content/Intent;I)Landroid/app/PendingIntent;",
    "invoke-static {p0, p2, p1, v0}, Lwallman/compat/WallmanCompat;->getBroadcastMutable("
    "Landroid/content/Context;ILandroid/content/Intent;I)Landroid/app/PendingIntent;",
)

P4 = PackConfig(
    name="P4",
    base_apk="orig/P4.apk",
    out_name="P4.apk",
    package="com.breel.wallpapers19",
    min_sdk=None,
    version_code=31,
    manifest=[
        exported_op(10),
        extract_libs_op(0),  # already present: assert
        ManifestOp("set_gles", "0x30001", 1),
        coarse_op(1),
        back_op(),
    ],
    smali=[
        *pi_patches(18, [MUTABLE_P4]),
        sysprop_patch(1),
        netinfo_patch(1),
        kill_patch(2),
        loc_patch(
            "smali_classes3/com/breel/wallpapers19/permissions/LocationPermissions.smali"
        ),
        *pedantic_patch(),
        gps_interval_patch(),
        framerate_patch(2),
        *place_search_patches(),  # §A5.18
    ],
    delete_paths=list(PLACES_DEAD_LISTENERS),
    inject_helper=True,
    extra_smali=PLACE_SEARCH_SMALI,
    checks=[gps_check(), places_check()],
    expect={
        "exported": 10,
        "extract": 0,
        "coarse_permission": 1,
        "back": 1,
        "gles": 1,
        "pi": 18,
        "pi_mut": 1,
        "sysprop": 1,
        "netinfo": 1,
        "kill": 2,
        "loc": 1,
        "pedantic": 1,
        "gps": 2,
        "framerate": 2,
        "egl_preserve": 1,
        "places_init": 1,
        "places_query": 1,
        "places_item": 1,
        "places_row": 1,
        "places_bind": 2,
        "places_click": 1,
        "places_access": 1,
        "places_result": 1,
        "extra_smali": 5,
    },
)

P4A = PackConfig(
    name="P4a",
    base_apk="orig/P4a.apk",
    out_name="P4a.apk",
    package="com.breel.wallpapers20a",
    min_sdk=None,
    version_code=31,
    manifest=[
        exported_op(1),
        extract_libs_op(0),  # already present: assert
        ManifestOp("add_gles", "0x30001", 1),
        back_op(),
    ],
    smali=[
        *pi_patches(10, [MUTABLE_P4A]),
        sysprop_patch(1),
        netinfo_patch(1),
        kill_patch(2),
        *pedantic_patch(),
        framerate_patch(2),
    ],
    inject_helper=True,
    expect={
        "exported": 1,
        "extract": 0,
        "back": 1,
        "gles": 1,
        "pi": 10,
        "pi_mut": 1,
        "sysprop": 1,
        "netinfo": 1,
        "kill": 2,
        "pedantic": 1,
        "framerate": 2,
        "egl_preserve": 1,
    },
)

P5 = PackConfig(
    name="P5",
    base_apk="orig/P5.apk",
    out_name="P5.apk",
    package="com.breel.wallpapers20",
    min_sdk=None,
    version_code=31,
    manifest=[
        remove_element(
            "com.breel.wallpapers20.settings.broadcast.SettingsBroadcastReceiver"
        ),
        rename_component(
            "com.breel.wallpapers20.permissions.PermissionsActivity",
            "com.google.pixel.livewallpaper.permissions.PermissionsActivity",
        ),
        rename_component(
            "com.breel.wallpapers20.comm.NotificationsReceiver",
            "com.google.pixel.livewallpaper.comm.NotificationsReceiver",
        ),
        set_attr_on_element(
            "com.google.pixel.livewallpaper.comm.NotificationsReceiver",
            "permission",
            "com.breel.wallpapers20.APPLY_SETTINGS",
        ),
        exported_op(3),
        extract_libs_op(0),  # already present: assert
        back_op(),
    ],
    smali=[
        *pi_patches(21),
        rr5_patch(1),
        rr2_site(
            "smali_classes3/com/google/pixel/livewallpaper/view/controller/ViewController.smali",
            "p1, p2, p3",
            "NotExported",
        ),
        sysprop_patch(3),
        netinfo_patch(2),
        kill_patch(2),
        *pedantic_patch(),
        framerate_patch(2),
        # §A5.17: storms only (com/google/pixel/livewallpaper/weather).
        storms_url_patch(1),
        feed_consts_patch(1),  # StormsProvider.STORMS_URL
    ],
    inject_helper=True,
    checks=[feeds_check(wind=0, storms=1)],
    expect={
        "exported": 3,
        "extract": 0,
        "back": 1,
        "manifest_edits": 4,
        "pi": 21,
        "rr5": 1,
        "rr2": 1,
        "sysprop": 3,
        "netinfo": 2,
        "kill": 2,
        "pedantic": 1,
        "framerate": 2,
        "egl_preserve": 1,
        "storms_url": 1,
        "feed_consts": 1,
    },
)

P6 = PackConfig(
    name="P6",
    base_apk="orig/P6.apk",
    out_name="P6.apk",
    package="com.google.pixel6.livewallpaper",
    min_sdk=None,
    version_code=17000921,
    manifest=[
        exported_op(0),  # all already declared
        extract_libs_op(1),
        back_op(),
    ],
    smali=[
        *pi_patches(11),
        rr5_patch(1),
        rr2_site(
            "smali/com/google/android/torus/utils/broadcast/BroadcastEventController.smali",
            "p1, p2, p3",
            "NotExported",
        ),
        rr2_site("smali/cpm.smali", "p1, p2, p3", "NotExported"),
        rr2_site("smali/bps.smali", "v1, v0, v2", "Exported"),
        sysprop_patch(5),
        netinfo_patch(1),
        framerate_patch(3),
    ],
    inject_helper=True,
    expect={
        "exported": 0,
        "extract": 1,
        "back": 1,
        "pi": 11,
        "rr5": 1,
        "rr2": 3,
        "sysprop": 5,
        "netinfo": 1,
        "framerate": 3,
    },
)

P6_EXT = PackConfig(
    name="P6_EXT",
    base_apk="orig/P6_EXT.apk",
    out_name="P6_EXT.apk",
    package="com.google.pixel7.livewallpaper",
    min_sdk=None,
    version_code=20000621,
    manifest=[
        # §A3.5 D9: drop the two wallpapers21 parallaxflower services and their
        # providers, plus the R8-removed GMS/DataTransport components.
        remove_element(
            "com.google.pixel.wallpapers21.parallaxflower.multiflower.brightblooms."
            "BrightBloomsWallpaperService"
        ),
        remove_element(
            "com.google.pixel.wallpapers21.parallaxflower.multiflower.bloomingbotanicals."
            "BloomingBotanicalsWallpaperService"
        ),
        remove_element(
            "com.google.pixel7.livewallpaper.parallaxflower.brightblooms."
            "thumbnail_provider_downloadable"
        ),
        remove_element(
            "com.google.pixel7.livewallpaper.parallaxflower.bloomingbotanicals."
            "thumbnail_provider_downloadable"
        ),
        remove_element(
            "com.google.pixel7.wallpapers21.parallaxflower.brightblooms.slice"
        ),
        remove_element(
            "com.google.pixel7.wallpapers21.parallaxflower.bloomingbotanicals.slice"
        ),
        remove_element("com.google.android.gms.common.api.GoogleApiActivity"),
        remove_element(
            "com.google.android.datatransport.runtime.backends.TransportBackendDiscovery"
        ),
        remove_element(
            "com.google.android.datatransport.runtime.scheduling.jobscheduling."
            "JobInfoSchedulerService"
        ),
        remove_element(
            "com.google.android.datatransport.runtime.scheduling.jobscheduling."
            "AlarmManagerSchedulerBroadcastReceiver"
        ),
        remove_meta("com.android.vending.splits.required"),
        remove_meta("com.android.stamp.source"),
        remove_meta("com.android.stamp.type"),
        remove_meta("com.android.vending.splits"),
        remove_meta("com.android.vending.derived.apk.id"),
        remove_permission(
            "com.google.restricted_assist_gesture.permission."
            "RESTRICTED_ASSIST_GESTURE_PROVIDER"
        ),
        remove_permission("android.permission.READ_WALLPAPER_INTERNAL"),
        remove_permission(
            "android.permission.START_FOREGROUND_SERVICES_FROM_BACKGROUND"
        ),
        exported_op(0),
        ManifestOp("add_gles", "0x30000", 1),
        extract_libs_op(1),
        back_op(),
    ],
    delete_paths=[
        "assets/bright_blooms",
        "assets/blooming_botanicals",
        "lib/arm64-v8a/libgdx.so",
        "lib/arm64-v8a/libwallpapers-breel-2018-jni.so",
    ],
    smali=[
        *pi_patches(16),
        rr5_patch(1),
        rr2_site(
            "smali/com/google/android/torus/utils/broadcast/BroadcastEventController.smali",
            "p1, p2, p3",
            "NotExported",
        ),
        rr2_site("smali/bki.smali", "v1, v0, v2", "Exported"),
        cmq_flag_patch(),
        sysprop_patch(5),
        netinfo_patch(1),
        kill_patch(1),
        framerate_patch(4),
    ],
    inject_helper=True,
    expect={
        "exported": 0,
        "extract": 1,
        "back": 1,
        "gles": 1,
        "manifest_edits": 18,
        "pi": 16,
        "rr5": 1,
        "rr2": 2,
        "rr_flag": 1,
        "sysprop": 5,
        "netinfo": 1,
        "kill": 1,
        "framerate": 4,
    },
)

# --------------------------------------------------------------------------------------
# PFOLD: identical code in com/trzpro/pixelfold and com/trzpro/licorice (§A5.8)
# --------------------------------------------------------------------------------------

PFOLD_PKGS = ("pixelfold", "licorice")

PFOLD_RESET_PATTERN = (
    r"(invoke-virtual \{v0\}, Landroid/view/Surface;->release\(\)V\n"
    r"(?:\s*\n|\s*\.line \d+\n)*\s*const/4 v0, 0x0\n"
    r"(?:\s*\n|\s*\.line \d+\n)*\s*iput-object v0, p0, "
    r"Lcom/trzpro/{pkg}/VideoPlayer;->)mSurfaceTexture:Landroid/graphics/SurfaceTexture;"
)
PFOLD_RESET_REPL = r"\1mSurface:Landroid/view/Surface;"

PFOLD_REWIND_PATTERN = (
    r"(invoke-virtual \{v0\}, Landroid/media/MediaCodec;->flush\(\)V\n"
    r"(?:\s*\n|\s*\.line \d+\n)*)(\s*return-void\n\.end method)"
)
PFOLD_REWIND_REPL = (
    r"\1    const-wide/16 v0, -0x1\n\n"
    r"    iput-wide v0, p0, Lcom/trzpro/{pkg}/VideoStream;->mStartTimeNanos:J\n"
    r"\2"
)

PFOLD_ADVANCE_PATTERN = (
    r"const-wide/16 v20, 0x0\n(?:\s*\n)*\s*move/from16 v0, v18\n"
    r"(?:\s*\n)*\s*move-wide/from16 v1, v20\n(?:\s*\n)*\s*"
    r"invoke-virtual \{v4, v0, v1, v2\}, Landroid/media/MediaCodec;->"
    r"releaseOutputBuffer\(IJ\)V"
)
PFOLD_ADVANCE_REPL = (
    "    move-object/from16 v0, p0\n\n"
    "    iget-wide v0, v0, Lcom/trzpro/{pkg}/VideoStream;->mStartTimeNanos:J\n\n"
    "    move-wide/from16 v20, v0\n\n"
    "    add-long v20, v20, v16\n\n"
    "    move/from16 v0, v18\n\n"
    "    move-wide/from16 v1, v20\n\n"
    "    invoke-virtual {v4, v0, v1, v2}, Landroid/media/MediaCodec;->"
    "releaseOutputBuffer(IJ)V"
)


def _pfold_smali_patches():
    patches = []
    for pkg in PFOLD_PKGS:
        patches.append(
            RegexPatch(
                "reset",
                "smali/com/trzpro/%s/VideoPlayer.smali" % pkg,
                PFOLD_RESET_PATTERN.replace("{pkg}", pkg),
                PFOLD_RESET_REPL,
                expect=1,
            )
        )
        patches.append(
            RegexPatch(
                "rewind",
                "smali/com/trzpro/%s/VideoStream.smali" % pkg,
                PFOLD_REWIND_PATTERN,
                PFOLD_REWIND_REPL.replace("{pkg}", pkg),
                expect=1,
            )
        )
        patches.append(
            RegexPatch(
                "advance",
                "smali/com/trzpro/%s/VideoStream.smali" % pkg,
                PFOLD_ADVANCE_PATTERN,
                PFOLD_ADVANCE_REPL.replace("{pkg}", pkg),
                expect=1,
            )
        )
    return patches


PFOLD_STRINGS_PATCH = RegexPatch(
    "strings",
    "res/values/strings.xml",
    r"</resources>",
    '    <string name="wallpaper_author">trzpro</string>\n'
    '    <string name="wallpaper_description">Porcelain unlock animation</string>\n'
    '    <string name="wallpaper_description2">Licorice unlock animation</string>\n'
    "</resources>",
    expect=1,
)

PFOLD_WALLPAPER_XML = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<wallpaper xmlns:android="http://schemas.android.com/apk/res/android"\n'
    '    android:thumbnail="@drawable/preview"\n'
    '    android:author="@string/wallpaper_author"\n'
    '    android:description="@string/wallpaper_description"\n'
    '    android:showMetadataInPreview="true" />\n'
)

PFOLD_WALLPAPER2_XML = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<wallpaper xmlns:android="http://schemas.android.com/apk/res/android"\n'
    '    android:thumbnail="@drawable/preview2"\n'
    '    android:author="@string/wallpaper_author"\n'
    '    android:description="@string/wallpaper_description2"\n'
    '    android:showMetadataInPreview="true" />\n'
)

PFOLD = PackConfig(
    name="PFOLD",
    base_apk="orig/PFOLD.apk",
    out_name="PFOLD.apk",
    package="com.trzpro.pixelfold",
    min_sdk=28,
    version_code=2098181,
    manifest=[
        exported_op(2),
        back_op(),
    ],
    smali=_pfold_smali_patches(),
    res=[PFOLD_STRINGS_PATCH],
    res_write={
        "res/xml/wallpaper.xml": PFOLD_WALLPAPER_XML,
        "res/xml/wallpaper2.xml": PFOLD_WALLPAPER2_XML,
    },
    inject_helper=False,  # §A4: every pack except PFOLD
    # §A5.13: 1440x3216 @ 60 fps, 180 frames; Main@L5.2, audio dropped.
    videos=[
        VideoReencode("video_porcelain", "assets/unlocked.mp4", 1440, 3216, 60, 180),
        VideoReencode("video_licorice", "assets/unlocked2.mp4", 1440, 3216, 60, 180),
    ],
    expect={
        "exported": 2,
        "back": 1,
        "strings": 1,
        "reset": 2,
        "rewind": 2,
        "advance": 2,
        "video_porcelain": 1,
        "video_licorice": 1,
    },
)

PACKS = [P4, P4A, P5, P6, P6_EXT, PFOLD]

if __name__ == "__main__":
    raise SystemExit(common.run_cli(PACKS, sys.argv[1:], "port_group2.py"))
