package com.colorata.wallman.core.ui.theme

import androidx.compose.animation.Animatable
import androidx.compose.animation.core.AnimationSpec
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.ColorScheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asAndroidBitmap
import com.colorata.wallman.core.data.bitmapAsset
import com.colorata.wallman.core.ui.util.ProvideWindowSize
import dev.sasikanth.material.color.utilities.hct.Hct
import dev.sasikanth.material.color.utilities.quantize.QuantizerCelebi
import dev.sasikanth.material.color.utilities.scheme.SchemeContent
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.util.concurrent.ConcurrentHashMap

/**
 * Uses Material Color Utilities api to find dominant color.
 * @param chroma chroma of generated color
 */
private fun ImageBitmap.overallDominantColor(chroma: Int = 30): Int {
    val buffer = IntArray(width * height)
    asAndroidBitmap().getPixels(buffer, 0, width, 0, 0, width, height)
    return QuantizerCelebi.quantize(buffer, maxColors = 1).toList()[0].first.let {
        Hct
            .fromInt(it)
            .apply { setChroma(chroma.toDouble()) }
            .toInt()
    }
}

/**
 * Content-based scheme (Material "content" dynamic color) derived from a wallpaper preview, so a
 * screen can be tinted by the wallpaper it shows. All roles, including surface containers, come
 * from the generated scheme.
 */
fun ImageBitmap.extractColorScheme(darkTheme: Boolean): ColorScheme {
    val dominant = overallDominantColor()
    return SchemeContent(Hct.fromInt(dominant), darkTheme, 0.0).toColorScheme()
}

/**
 * Extracted schemes by (asset, dark theme). Concurrent: several cards extract on
 * [Dispatchers.Default] at once. Two threads may race to extract the same asset; both results are
 * identical, so the first one stored wins.
 */
private val extractedColors = ConcurrentHashMap<Pair<String, Boolean>, ColorScheme>()

/** Extracts (or returns the memoized) scheme for [assetName] off the main thread. */
suspend fun wallpaperColorScheme(assetName: String, bitmap: ImageBitmap, darkTheme: Boolean): ColorScheme =
    withContext(Dispatchers.Default) {
        val key = assetName to darkTheme
        extractedColors[key]
            ?: bitmap.extractColorScheme(darkTheme).let { extractedColors.putIfAbsent(key, it) ?: it }
    }

/**
 * Schemes already extracted, read during composition so a screen whose wallpaper was seen before
 * (a category card, then its page) starts in the right colours on its very first frame. Only
 * touched on the main thread.
 */
private val composedSchemes = mutableMapOf<Pair<String, Boolean>, ColorScheme>()

/**
 * The wallpaper's content scheme, or null until it has been extracted. While a new asset is being
 * processed the previous scheme stays, so the UI never flashes back to the app colours.
 */
@Composable
fun rememberWallpaperColorScheme(
    assetName: String?,
    darkTheme: Boolean = isSystemInDarkTheme(),
): ColorScheme? {
    val image = if (assetName != null) bitmapAsset(assetName) else null
    val cached = assetName?.let { composedSchemes[it to darkTheme] }
    var colorScheme by remember { mutableStateOf(cached) }
    LaunchedEffect(assetName, darkTheme) {
        if (assetName != null && image != null) {
            val scheme = wallpaperColorScheme(assetName, image, darkTheme)
            composedSchemes[assetName to darkTheme] = scheme
            colorScheme = scheme
        }
    }
    return cached ?: colorScheme
}

/**
 * Animates every role of a colour scheme towards [target] with an effects spring (colour never
 * overshoots). With [animate] false, the roles jump straight to the target.
 */
@Composable
fun animateColorScheme(
    target: ColorScheme,
    animate: Boolean = true,
    spec: AnimationSpec<Color> = MaterialTheme.motionScheme.slowEffectsSpec(),
): ColorScheme {
    @Composable
    fun Color.animated(): Color {
        val animatable = remember { Animatable(this) }
        // Keyed on the colour only: [animate] is read when a new target arrives, so flipping it
        // later never restarts (and so never turns a snap into a wash).
        LaunchedEffect(this) {
            if (animate) animatable.animateTo(this@animated, spec) else animatable.snapTo(this@animated)
        }
        return animatable.value
    }
    return with(target) {
        ColorScheme(
            primary = primary.animated(),
            onPrimary = onPrimary.animated(),
            primaryContainer = primaryContainer.animated(),
            onPrimaryContainer = onPrimaryContainer.animated(),
            inversePrimary = inversePrimary.animated(),
            secondary = secondary.animated(),
            onSecondary = onSecondary.animated(),
            secondaryContainer = secondaryContainer.animated(),
            onSecondaryContainer = onSecondaryContainer.animated(),
            tertiary = tertiary.animated(),
            onTertiary = onTertiary.animated(),
            tertiaryContainer = tertiaryContainer.animated(),
            onTertiaryContainer = onTertiaryContainer.animated(),
            background = background.animated(),
            onBackground = onBackground.animated(),
            surface = surface.animated(),
            onSurface = onSurface.animated(),
            surfaceVariant = surfaceVariant.animated(),
            onSurfaceVariant = onSurfaceVariant.animated(),
            surfaceTint = surfaceTint.animated(),
            inverseSurface = inverseSurface.animated(),
            inverseOnSurface = inverseOnSurface.animated(),
            error = error,
            onError = onError,
            errorContainer = errorContainer,
            onErrorContainer = onErrorContainer,
            outline = outline.animated(),
            outlineVariant = outlineVariant.animated(),
            scrim = scrim,
            surfaceBright = surfaceBright.animated(),
            surfaceDim = surfaceDim.animated(),
            surfaceContainer = surfaceContainer.animated(),
            surfaceContainerHigh = surfaceContainerHigh.animated(),
            surfaceContainerHighest = surfaceContainerHighest.animated(),
            surfaceContainerLow = surfaceContainerLow.animated(),
            surfaceContainerLowest = surfaceContainerLowest.animated(),
            primaryFixed = primaryFixed.animated(),
            primaryFixedDim = primaryFixedDim.animated(),
            onPrimaryFixed = onPrimaryFixed.animated(),
            onPrimaryFixedVariant = onPrimaryFixedVariant.animated(),
            secondaryFixed = secondaryFixed.animated(),
            secondaryFixedDim = secondaryFixedDim.animated(),
            onSecondaryFixed = onSecondaryFixed.animated(),
            onSecondaryFixedVariant = onSecondaryFixedVariant.animated(),
            tertiaryFixed = tertiaryFixed.animated(),
            tertiaryFixedDim = tertiaryFixedDim.animated(),
            onTertiaryFixed = onTertiaryFixed.animated(),
            onTertiaryFixedVariant = onTertiaryFixedVariant.animated(),
        )
    }
}

private class AppliedScheme(var scheme: ColorScheme? = null)

/**
 * Themes [content] with the colours of the wallpaper [assetName]. Changing the asset (another
 * variant, the next carousel item) washes the whole scheme over on an effects spring so the
 * relationship between image and colour stays visible. The very first scheme is applied without
 * animation: there is nothing to relate it to, and a wash on entry would read as a fade-in.
 * With a null [assetName] the app scheme (dynamic colour or the brand fallback) is used.
 */
@Composable
fun WallManContentTheme(
    assetName: String?,
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit
) {
    val extracted = rememberWallpaperColorScheme(assetName, darkTheme)
    // Whether a wallpaper scheme was already on screen before this composition. Updated after
    // the frame commits (not in a coroutine), so the first scheme always snaps.
    val applied = remember { AppliedScheme() }
    val animate = applied.scheme != null && extracted != null
    SideEffect { if (extracted != null) applied.scheme = extracted }
    val target = extracted ?: wallManColorScheme(darkTheme)
    val colorScheme = animateColorScheme(target, animate = animate)
    CompositionLocalProvider(
        LocalSpacing provides Spacing(),
    ) {
        ProvideWindowSize {
            WallManMaterialTheme(colorScheme) {
                content()
            }
        }
    }
}

/**
 * The wallpaper the app shell is currently dressed in: Explore writes the featured wallpaper in
 * the middle of its hero carousel here, and [ProvideAppWallpaperTheme] themes the navigation bar
 * and every top-level screen with it. Detail screens apply their own wallpaper on top.
 */
val LocalAppWallpaper = staticCompositionLocalOf<MutableState<String?>> { mutableStateOf(null) }

@Composable
fun ProvideAppWallpaperTheme(content: @Composable () -> Unit) {
    val wallpaper = rememberSaveable { mutableStateOf<String?>(null) }
    CompositionLocalProvider(LocalAppWallpaper provides wallpaper) {
        WallManContentTheme(wallpaper.value, content = content)
    }
}
