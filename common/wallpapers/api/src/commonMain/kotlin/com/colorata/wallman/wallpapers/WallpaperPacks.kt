package com.colorata.wallman.wallpapers

import com.colorata.wallman.core.data.Polyglot
import com.colorata.wallman.core.data.Strings

enum class WallpaperPacks(
    val urlPart: String,
    val previewName: Polyglot,
    val description: Polyglot = previewName,
    val url: String,
    val packageName: String,
    val packageServiceName: String = packageName,
    val id: Int,
    val checksum: Long,
    // Full SHA-256 of the pack APK. Written by scripts/update-catalog.py from ported/manifest.json;
    // empty for static-only packs, which are never downloaded.
    val sha256: String = "",
    val includesDynamic: Boolean = true,
    val previewRes: String,
    val minSdk: Int = 0,
    // Packs that read the device location in their live wallpaper. Android 10+ blocks the
    // permission dialog from a background WallpaperService, so the app offers a shortcut to
    // the pack's App Settings page where Location can be granted manually.
    val usesLocation: Boolean = false
) {
    P(
        urlPart = "P",
        previewName = Strings.p,
        url = "P.apk",
        packageName = "com.google.pixel.livewallpaper.pulley",
        id = 0,
        checksum = 7274382,
        sha256 = "ac270cd589a10638884537d95c1f251084f10f07affd0418f733ea0efec16e50",
        previewRes = "p_pulley_preview",
        minSdk = 28,
        usesLocation = true
    ),
    P1(
        urlPart = "P1",
        previewName = Strings.p1,
        url = "P1.apk",
        packageName = "com.breel.geswallpapers",
        id = 1,
        checksum = 84888052,
        sha256 = "9a14bbd074bb062e021d11c722f5049b8b7c0e3efcce21c09e8e1118869ea913",
        previewRes = "p1_moab_preview",
        minSdk = 29,
        usesLocation = true
    ),
    P2(
        urlPart = "P2",
        previewName = Strings.p2,
        url = "P2.apk",
        packageName = "com.breel.wallpapers",
        id = 2,
        checksum = 169453106,
        sha256 = "a141af9eac790c94dbbfc7f2eac4824003270946e7a0cc034ea289a2ab22e097",
        previewRes = "p2_honolulu_preview",
        minSdk = 30,
        usesLocation = true
    ),
    P3(
        urlPart = "P3",
        previewName = Strings.p3,
        url = "P3.apk",
        packageName = "com.breel.wallpapers18",
        id = 3,
        checksum = 171504158,
        sha256 = "cf2e314207c07f40fc2c31cdb00bee55917227751aac03307403732889fbaeb7",
        previewRes = "p3_fiji_preview",
        minSdk = 30,
        usesLocation = true
    ),
    P4(
        urlPart = "P4",
        previewName = Strings.p4,
        url = "P4.apk",
        packageName = "com.breel.wallpapers19",
        id = 4,
        checksum = 53456595,
        sha256 = "dd04f4c9f2a4f9fbd256ceff88bad202e6a95f36ad543d358546357de72212f2",
        previewRes = "p4_arabia_preview",
        minSdk = 30,
        usesLocation = true
    ),
    P4A(
        urlPart = "P4A",
        previewName = Strings.p4a,
        url = "P4a.apk",
        packageName = "com.breel.wallpapers20a",
        id = 5,
        checksum = 11569068,
        sha256 = "93285b6f57ae0e4c851583eb3b5743b209536f3a55c52e90fd599e69416b94c3",
        previewRes = "p4a_gradient_preview",
        minSdk = 30
    ),
    P5(
        urlPart = "P5",
        previewName = Strings.p5,
        url = "P5.apk",
        packageName = "com.breel.wallpapers20",
        id = 6,
        checksum = 55675896,
        sha256 = "679560196ed714d1b711135d759e95aa7882bd47e0f44a493a45f2a8d27f05c9",
        previewRes = "p5_stack_preview",
        minSdk = 30
    ),
    P6(
        urlPart = "P6",
        previewName = Strings.p6,
        url = "P6.apk",
        packageName = "com.google.pixel6.livewallpaper",
        packageServiceName = "com.google.pixel.wallpapers21",
        id = 7,
        checksum = 162908389,
        sha256 = "089751befdf40bf6269b5ff55603fb26a836a61f3a951159e3f47b27abc0cf18",
        previewRes = "p6_blooming_botanicals_v1_preview",
        minSdk = 28
    ),
    P6_EXT(
        urlPart = "P6_EXT",
        previewName = Strings.p6_ext,
        url = "P6_EXT.apk",
        packageName = "com.google.pixel7.livewallpaper",
        packageServiceName = "com.google.pixel.wallpapers22.lightfieldflower",
        id = 8,
        checksum = 140638544,
        sha256 = "732935dae115717db83a73e64e671e4b98e6f876cef19503cc0d7b0d237ded16",
        previewRes = "p6_ext_boat_orchid",
        minSdk = 31
    ),
    P6A(
        urlPart = "P6A",
        previewName = Strings.p6a,
        url = "P6a.apk",
        packageName = "static.p6a",
        id = 9,
        checksum = 0,
        previewRes = "p6a_landscapes_v1_dark_preview",
        includesDynamic = false
    ),
    P7(
        urlPart = "P7",
        previewName = Strings.p7,
        url = "P7.apk",
        packageName = "static.p7",
        id = 10,
        checksum = 0,
        previewRes = "p7_pro_lemongrass_light_preview",
        includesDynamic = false
    ),
    P7A(
        urlPart = "P7A",
        previewName = Strings.p7a,
        url = "P7A.apk",
        packageName = "static.p7a",
        id = 11,
        checksum = 0,
        previewRes = "p7_pro_lemongrass_light_preview",
        includesDynamic = false
    ),
    PFOLD(
        urlPart = "PFOLD",
        previewName = Strings.pfold,
        url = "PFOLD.apk",
        packageName = "com.trzpro.pixelfold",
        packageServiceName = "com.trzpro",
        id = 12,
        checksum = 17061568,
        sha256 = "5131d6bda04cc0b2cb9bef242ce33a0fb6f91e1b64886f2a790e7dd8c8cdb824",
        previewRes = "pfold_licorice_preview",
        minSdk = 28
    ),
    P8(
        urlPart = "P8",
        previewName = Strings.p8,
        url = "P8.apk",
        packageName = "static.p8",
        id = 13,
        checksum = 0,
        previewRes = "p8_haze_dark",
        includesDynamic = false
    ),
    P8A(
        urlPart = "P8A",
        previewName = Strings.p8a,
        url = "P8A.apk",
        packageName = "static.p8a",
        id = 14,
        checksum = 0,
        previewRes = "p8a_emerald_dark",
        includesDynamic = false
    ),
}

fun WallpaperPacks.sizeInMb() = checksum / 1024 / 1024