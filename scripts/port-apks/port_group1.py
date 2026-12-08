#!/usr/bin/env python3
"""Pack configurations for group 1 of the live-wallpaper port: P, P1, P2, P3.

Run alone with::

    python3 -I scripts/port-apks/port_group1.py --packs P1 --check-only

See PORTING_SPEC.md §A3, §A5 and §A8.3.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common  # noqa: E402
from common import (  # noqa: E402
    MethodReplace,
    PackConfig,
    back_op,
    clouds_check,
    coarse_op,
    exported_op,
    extract_libs_op,
    feed_consts_patch,
    feeds_check,
    framerate_patch,
    kill_patch,
    loc_patch,
    netinfo_patch,
    pedantic_patch,
    pi_patches,
    redraw_patch,
    rr5_patch,
    rr2_site,
    storms_url_patch,
    sysprop_patch,
    wind_hour_patch,
    wind_url_patch,
)

P = PackConfig(
    name="P",
    base_apk="orig/P.apk",
    out_name="P.apk",
    package="com.google.pixel.livewallpaper.pulley",
    min_sdk=None,
    version_code=14000421,
    manifest=[
        exported_op(1),
        extract_libs_op(1),
        coarse_op(0),  # already declares FINE + COARSE: assert, insert nothing
        back_op(),
    ],
    smali=[
        *pi_patches(7),
        rr5_patch(2),
        rr2_site("smali/ccf.smali", "p1, p2, p3", "NotExported"),
        rr2_site("smali/bms.smali", "v0, v1, v2", "Exported"),
        sysprop_patch(2),
        netinfo_patch(3),
        kill_patch(1),
        loc_patch("smali/byi.smali"),
        *pedantic_patch(clinit=0, field_init=1),  # R8: smali/vy.smali `a:Z = true`
        framerate_patch(2),
        # §A5.17: R8 copies of WindVectorField (smali/ccx.smali) and the storms task
        # (smali/ccv$b.smali); no named URL constants survive R8.
        wind_url_patch(1),
        wind_hour_patch(1),
        storms_url_patch(1),
        feed_consts_patch(0),
    ],
    inject_helper=True,
    checks=[feeds_check(wind=1, storms=1)],
    expect={
        "exported": 1,
        "extract": 1,
        "coarse_permission": 0,
        "back": 1,
        "pi": 7,
        "rr5": 2,
        "rr2": 2,
        "sysprop": 2,
        "netinfo": 3,
        "kill": 1,
        "loc": 1,
        "pedantic": 1,
        "framerate": 2,
        "egl_preserve": 1,
        "wind_url": 1,
        "wind_hour": 1,
        "storms_url": 1,
        "feed_consts": 0,
    },
)

P1 = PackConfig(
    name="P1",
    # PORTING_SPEC.md D1: the S25 backup build is the P1 base, never orig/P1.apk.
    base_apk="s25-backup/com.breel.geswallpapers.apk",
    out_name="P1.apk",
    package="com.breel.geswallpapers",
    min_sdk=None,
    version_code=30,
    manifest=[
        exported_op(8),
        extract_libs_op(1),
        coarse_op(0),
        back_op(),
    ],
    smali=[
        *pi_patches(5),
        netinfo_patch(1),
        kill_patch(2),
        loc_patch("smali/com/breel/geswallpapers/LocationPermissionActivity.smali"),
        redraw_patch(
            "smali/com/breel/geswallpapers/wallpapers/base/UserAwareWallpaperService$2.smali",
            "com/breel/geswallpapers/wallpapers/base/UserAwareWallpaperService",
        ),
        *pedantic_patch(),
        framerate_patch(2),
    ],
    inject_helper=True,
    checks=[clouds_check(1)],
    expect={
        "exported": 8,
        "extract": 1,
        "coarse_permission": 0,
        "back": 1,
        "pi": 5,
        "netinfo": 1,
        "kill": 2,
        "loc": 1,
        "redraw": 1,
        "pedantic": 1,
        "framerate": 2,
        "egl_preserve": 1,
        "clouds_https": 1,
    },
)

P2 = PackConfig(
    name="P2",
    base_apk="orig/P2.apk",
    out_name="P2.apk",
    package="com.breel.wallpapers",
    min_sdk=None,
    version_code=31,
    manifest=[
        exported_op(27),
        extract_libs_op(1),
        coarse_op(1),
        back_op(),
    ],
    delete_paths=["lib/arm64-v8a/libwallpapers-breel-jni.so"],
    smali=[
        *pi_patches(5),
        rr5_patch(1),
        netinfo_patch(3),
        kill_patch(2),
        loc_patch(
            "smali_classes2/com/breel/wallpapers/location/LocationPermissionActivity.smali"
        ),
        redraw_patch(
            "smali_classes2/com/breel/wallpapers/UserAwareWallpaperService$2.smali",
            "com/breel/wallpapers/UserAwareWallpaperService",
        ),
        MethodReplace(
            "clouds_clinit",
            "smali_classes2/com/breel/jni/CloudsStitching.smali",
            "static constructor <clinit>()V",
            ".method static constructor <clinit>()V\n"
            "    .locals 0\n"
            "    return-void\n"
            ".end method",
        ),
        MethodReplace(
            "clouds_stitch",
            "smali_classes2/com/breel/jni/CloudsStitching.smali",
            "public static native stitchCubeFace([Ljava/lang/String;Ljava/lang/String;)Z",
            ".method public static stitchCubeFace([Ljava/lang/String;Ljava/lang/String;)Z\n"
            "    .locals 1\n"
            "    const/4 v0, 0x0\n"
            "    return v0\n"
            ".end method",
        ),
        *pedantic_patch(),
        framerate_patch(2),
        # §A5.17
        wind_url_patch(1),
        wind_hour_patch(1),
        storms_url_patch(1),
        feed_consts_patch(2),  # WindVectorField.PROXY_SERVER_URL, StormsProvider.STORMS_URL
    ],
    inject_helper=True,
    checks=[clouds_check(0), feeds_check(wind=1, storms=1)],
    expect={
        "exported": 27,
        "extract": 1,
        "coarse_permission": 1,
        "back": 1,
        "pi": 5,
        "rr5": 1,
        "netinfo": 3,
        "kill": 2,
        "loc": 1,
        "redraw": 1,
        "clouds_clinit": 1,
        "clouds_stitch": 1,
        "pedantic": 1,
        "framerate": 2,
        "egl_preserve": 1,
        "clouds_https": 0,
        "wind_url": 1,
        "wind_hour": 1,
        "storms_url": 1,
        "feed_consts": 2,
    },
)

P3 = PackConfig(
    name="P3",
    base_apk="orig/P3.apk",
    out_name="P3.apk",
    package="com.breel.wallpapers18",
    min_sdk=None,
    version_code=31,
    manifest=[
        exported_op(27),
        extract_libs_op(1),
        coarse_op(1),
        back_op(),
    ],
    smali=[
        *pi_patches(9),
        netinfo_patch(2),
        kill_patch(2),
        loc_patch(
            "smali_classes2/com/breel/wallpapers18/permissions/LocationPermissions.smali"
        ),
        *pedantic_patch(),
        framerate_patch(2),
        # §A5.17: storms only; P3 has no wind field.
        storms_url_patch(1),
        feed_consts_patch(1),  # StormsProvider.STORMS_URL
    ],
    inject_helper=True,
    checks=[clouds_check(1), feeds_check(wind=0, storms=1)],
    expect={
        "exported": 27,
        "extract": 1,
        "coarse_permission": 1,
        "back": 1,
        "pi": 9,
        "netinfo": 2,
        "kill": 2,
        "loc": 1,
        "pedantic": 1,
        "framerate": 2,
        "egl_preserve": 1,
        "clouds_https": 1,
        "storms_url": 1,
        "feed_consts": 1,
    },
)

PACKS = [P, P1, P2, P3]

if __name__ == "__main__":
    raise SystemExit(common.run_cli(PACKS, sys.argv[1:], "port_group1.py"))
