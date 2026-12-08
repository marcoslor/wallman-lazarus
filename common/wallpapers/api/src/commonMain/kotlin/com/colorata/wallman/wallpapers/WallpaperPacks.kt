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
        sha256 = "f08fdf959017c1220331352265a38746c710572c049ebfc8434fdc145efc3e0c",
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
        sha256 = "5f9c56e04d25e14fd2ba6e6dd7ba39df5b4d14d828d9d4587ea3fd76e14e34fa",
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
        sha256 = "309c2664c30efc8b6fea6eeb9ffb753289b7722d64a01f41e3ae2a5a2d203c51",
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
        sha256 = "3f9af274cf6fa3c368db08b8974d1f1876b58c54a71d7c8674319b31015b828a",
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
        checksum = 53452499,
        sha256 = "094b88020b381fdc44ce3c03c6e50cd52bf57a8112f1164b951ef72187dc6728",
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
        sha256 = "2bb54d41ceaed7f3276aad04650f138f1399df8e26258c3acd252abcc24ce3c0",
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
        sha256 = "cda9c5678fc65cced8037f41f526f730cab4c9240a3d117a020922950a856d6d",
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
        sha256 = "29ea2de48912d27452f894aba63c1d26a97fc742ead69d9f3bb3ce0a44176008",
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
        sha256 = "435b809a8fd0c0d8f4f516c12def7051c1463ff5a5774e7af357e2ce88287021",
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
        sha256 = "95204679e0f2e91d51e13b989b37524fcf98edeb9efbe03e18ae379ca10f2ced",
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