package com.colorata.wallman.core.ui.theme

import androidx.compose.material3.ColorScheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.ui.graphics.Color
import dev.sasikanth.material.color.utilities.hct.Hct
import dev.sasikanth.material.color.utilities.palettes.TonalPalette
import dev.sasikanth.material.color.utilities.scheme.DynamicScheme
import dev.sasikanth.material.color.utilities.scheme.SchemeTonalSpot

/**
 * Brand seed used when the platform can't supply dynamic color (Android 11 and lower).
 * A deep violet-blue that keeps the wallpaper imagery as the most colorful element on screen.
 */
const val WallManSeedColor: Int = 0xFF4A5BD8.toInt()

/**
 * Converts a Material Color Utilities [DynamicScheme] into a Compose [ColorScheme] by sampling its
 * tonal palettes with the Material 3 tone mapping. Every role is filled, including the
 * surface-container tones and fixed accent roles the Expressive components rely on.
 *
 * The palettes (hue/chroma per scheme variant) are what make Content / TonalSpot schemes
 * different; sampling them directly avoids the per-role contrast solver of the alpha
 * color-utilities port, which returned black for some container roles.
 */
fun DynamicScheme.toColorScheme(): ColorScheme {
    val p = primaryPalette
    val s = secondaryPalette
    val t = tertiaryPalette
    val n = neutralPalette
    val nv = neutralVariantPalette
    val e = errorPalette
    fun TonalPalette.c(tone: Int) = Color(this.tone(tone))
    val fixed = { palette: TonalPalette -> listOf(palette.c(90), palette.c(80), palette.c(10), palette.c(30)) }
    val (pf, pfd, opf, opfv) = fixed(p)
    val (sf, sfd, osf, osfv) = fixed(s)
    val (tf, tfd, otf, otfv) = fixed(t)
    return if (!isDark) lightColorScheme(
        primary = p.c(40), onPrimary = p.c(100),
        primaryContainer = p.c(90), onPrimaryContainer = p.c(30),
        inversePrimary = p.c(80),
        secondary = s.c(40), onSecondary = s.c(100),
        secondaryContainer = s.c(90), onSecondaryContainer = s.c(30),
        tertiary = t.c(40), onTertiary = t.c(100),
        tertiaryContainer = t.c(90), onTertiaryContainer = t.c(30),
        background = n.c(98), onBackground = n.c(10),
        surface = n.c(98), onSurface = n.c(10),
        surfaceVariant = nv.c(90), onSurfaceVariant = nv.c(30),
        surfaceTint = p.c(40),
        inverseSurface = n.c(20), inverseOnSurface = n.c(95),
        error = e.c(40), onError = e.c(100),
        errorContainer = e.c(90), onErrorContainer = e.c(30),
        outline = nv.c(50), outlineVariant = nv.c(80),
        scrim = Color.Black,
        surfaceBright = n.c(98), surfaceDim = n.c(87),
        surfaceContainerLowest = n.c(100), surfaceContainerLow = n.c(96),
        surfaceContainer = n.c(94), surfaceContainerHigh = n.c(92),
        surfaceContainerHighest = n.c(90),
        primaryFixed = pf, primaryFixedDim = pfd, onPrimaryFixed = opf, onPrimaryFixedVariant = opfv,
        secondaryFixed = sf, secondaryFixedDim = sfd, onSecondaryFixed = osf, onSecondaryFixedVariant = osfv,
        tertiaryFixed = tf, tertiaryFixedDim = tfd, onTertiaryFixed = otf, onTertiaryFixedVariant = otfv,
    ) else darkColorScheme(
        primary = p.c(80), onPrimary = p.c(20),
        primaryContainer = p.c(30), onPrimaryContainer = p.c(90),
        inversePrimary = p.c(40),
        secondary = s.c(80), onSecondary = s.c(20),
        secondaryContainer = s.c(30), onSecondaryContainer = s.c(90),
        tertiary = t.c(80), onTertiary = t.c(20),
        tertiaryContainer = t.c(30), onTertiaryContainer = t.c(90),
        background = n.c(6), onBackground = n.c(90),
        surface = n.c(6), onSurface = n.c(90),
        surfaceVariant = nv.c(30), onSurfaceVariant = nv.c(80),
        surfaceTint = p.c(80),
        inverseSurface = n.c(90), inverseOnSurface = n.c(20),
        error = e.c(80), onError = e.c(20),
        errorContainer = e.c(30), onErrorContainer = e.c(90),
        outline = nv.c(60), outlineVariant = nv.c(30),
        scrim = Color.Black,
        surfaceBright = n.c(24), surfaceDim = n.c(6),
        surfaceContainerLowest = n.c(4), surfaceContainerLow = n.c(10),
        surfaceContainer = n.c(12), surfaceContainerHigh = n.c(17),
        surfaceContainerHighest = n.c(22),
        primaryFixed = pf, primaryFixedDim = pfd, onPrimaryFixed = opf, onPrimaryFixedVariant = opfv,
        secondaryFixed = sf, secondaryFixedDim = sfd, onSecondaryFixed = osf, onSecondaryFixedVariant = osfv,
        tertiaryFixed = tf, tertiaryFixedDim = tfd, onTertiaryFixed = otf, onTertiaryFixedVariant = otfv,
    )
}

/** Fallback scheme (no dynamic color): tonal-spot palette from [WallManSeedColor]. */
fun fallbackColorScheme(darkTheme: Boolean): ColorScheme =
    SchemeTonalSpot(Hct.fromInt(WallManSeedColor), darkTheme, 0.0).toColorScheme()

internal val LightColorScheme: ColorScheme by lazy { fallbackColorScheme(false) }
internal val DarkColorScheme: ColorScheme by lazy { fallbackColorScheme(true) }
